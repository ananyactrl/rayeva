"""
Business-logic service for Module 1 — AI Auto-Category & Tag Generator.

Responsibilities
────────────────
1. Validate that AI-suggested values conform to business rules.
2. Orchestrate: build prompt → call AI → validate → persist → log.
3. Keep the router layer thin (no AI or DB logic there).
"""

import json
from sqlalchemy.orm import Session

from ai.client import AIClient
from ai.logger import log_ai_call
from ai.prompts.category_prompts import (
    CATEGORY_SYSTEM_PROMPT,
    build_category_user_prompt,
)
from database.models import Product
from modules.category_tagger.constants import PREDEFINED_CATEGORIES, SUSTAINABILITY_FILTERS
from modules.category_tagger.schemas import CategoryResult, ProductInput


class CategoryTaggerService:
    """Stateless service — instantiate per request or share freely."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._ai = AIClient()

    # ── public entrypoint ───────────────────────────────────────────

    def classify(self, product_input: ProductInput) -> dict:
        """
        Full pipeline: prompt → AI → validate → store → log → return.

        Returns a dict ready to be wrapped in a CategoryResponse.
        """
        # 1. Build prompts
        user_prompt = build_category_user_prompt(
            name=product_input.name,
            description=product_input.description,
            material=product_input.material,
        )

        # 2. Call AI
        result = self._ai.generate_json(
            system_prompt=CATEGORY_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
        ai_data = result["data"]

        # 3. Post-process / validate against business rules
        validated = self._validate_ai_output(ai_data)

        # 4. Persist product + AI fields to database
        product = self._save_product(product_input, validated)

        # 5. Log the AI call
        log_ai_call(self._db, module="category_tagger", result=result)
        self._db.commit()

        # 6. Build response payload
        return {
            "product_id": product.id,
            "product_name": product.name,
            "ai_result": validated,
            "model_used": result["model"],
            "latency_ms": result["latency_ms"],
        }

    # ── internal helpers ────────────────────────────────────────────

    def _validate_ai_output(self, data: dict) -> CategoryResult:
        """
        Enforce business constraints on the raw AI JSON:
        • primary_category must be in the predefined list
        • sustainability_filters must only contain approved values
        • seo_tags capped at 10
        • sustainability_score blends AI rating with a deterministic filter-based score
        """
        # Clamp primary category
        primary = data.get("primary_category", "")
        if primary not in PREDEFINED_CATEGORIES:
            # Fall back to closest match or first category
            primary = self._fuzzy_match_category(primary)

        # Filter sustainability labels
        raw_filters = data.get("sustainability_filters", [])
        clean_filters = [f for f in raw_filters if f in SUSTAINABILITY_FILTERS]

        # Cap tags and normalise to lowercase-hyphenated
        seo_tags = [t.lower().replace(" ", "-") for t in data.get("seo_tags", [])[:10]]
        # Remove duplicates while preserving order
        seen: set[str] = set()
        seo_tags = [t for t in seo_tags if not (t in seen or seen.add(t))]  # type: ignore[func-returns-value]

        # ── Hybrid sustainability score ─────────────────────────────
        # AI provides a 0-100 score; we blend it with a deterministic
        # label-based score so business rules always have influence.
        HIGH_IMPACT_FILTERS = {
            "compostable", "biodegradable", "carbon-neutral",
            "zero-waste", "recycled", "organic",
        }
        ai_score = max(0, min(100, int(data.get("sustainability_score", 50))))
        label_score = min(100, len(clean_filters) * 8 + sum(
            6 for f in clean_filters if f in HIGH_IMPACT_FILTERS
        ))
        sustainability_score = round(ai_score * 0.65 + label_score * 0.35)

        return CategoryResult(
            primary_category=primary,
            sub_category=data.get("sub_category", "General"),
            seo_tags=seo_tags,
            sustainability_filters=clean_filters,
            confidence_score=max(0.0, min(1.0, float(data.get("confidence_score", 0.85)))),
            sustainability_score=sustainability_score,
            reasoning=data.get("reasoning", ""),
        )

    @staticmethod
    def _fuzzy_match_category(candidate: str) -> str:
        """Simple fuzzy match: pick the category whose name shares the most words."""
        candidate_words = set(candidate.lower().split())
        best, best_score = PREDEFINED_CATEGORIES[0], 0
        for cat in PREDEFINED_CATEGORIES:
            score = len(candidate_words & set(cat.lower().replace("&", "").split()))
            if score > best_score:
                best, best_score = cat, score
        return best

    def _save_product(self, inp: ProductInput, result: CategoryResult) -> Product:
        """Create a Product row with AI-enriched fields."""
        product = Product(
            name=inp.name,
            description=inp.description,
            material=inp.material,
            primary_category=result.primary_category,
            sub_category=result.sub_category,
            seo_tags=json.dumps(result.seo_tags),
            sustainability_filters=json.dumps(result.sustainability_filters),
            sustainability_score=result.sustainability_score,
            confidence_score=result.confidence_score,
            reasoning=result.reasoning,
        )
        self._db.add(product)
        self._db.flush()  # assigns product.id
        return product
