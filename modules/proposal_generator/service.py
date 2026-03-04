"""
Business-logic service for Module 2 — AI B2B Proposal Generator.

Responsibilities
────────────────
1. Build the proposal prompt from the client brief.
2. Call the AI and parse the structured response.
3. Validate business rules (budget cap, realistic prices).
4. Persist proposal + line items + log.
"""

import json
from sqlalchemy.orm import Session

from ai.client import AIClient
from ai.logger import log_ai_call
from ai.prompts.proposal_prompts import (
    PROPOSAL_SYSTEM_PROMPT,
    build_proposal_user_prompt,
)
from database.models import Proposal, ProposalItem
from modules.proposal_generator.schemas import (
    CostBreakdown,
    ProductMixItem,
    ProposalInput,
    ProposalResult,
)


class ProposalGeneratorService:
    """Generates, validates, and stores B2B proposals."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._ai = AIClient()

    # ── public entrypoint ───────────────────────────────────────────

    def generate(self, brief: ProposalInput) -> dict:
        """
        Full pipeline:
        prompt → AI → validate → persist proposal + items → log → return.
        """
        # 1. Build prompts
        user_prompt = build_proposal_user_prompt(
            client_name=brief.client_name,
            client_industry=brief.client_industry,
            budget_limit=brief.budget_limit,
            requirements=brief.requirements,
        )

        # 2. Call AI
        result = self._ai.generate_json(
            system_prompt=PROPOSAL_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
        ai_data = result["data"]

        # 3. Validate & structure
        validated = self._validate_proposal(ai_data, brief.budget_limit)

        # 4. Persist
        proposal = self._save_proposal(brief, validated)

        # 5. Log AI call
        log_ai_call(self._db, module="proposal_generator", result=result)
        self._db.commit()

        # 6. Return
        return {
            "proposal_id": proposal.id,
            "client_name": proposal.client_name,
            "budget_limit": proposal.budget_limit,
            "ai_result": validated,
            "model_used": result["model"],
            "latency_ms": result["latency_ms"],
        }

    # ── validation ──────────────────────────────────────────────────

    def _validate_proposal(self, data: dict, budget_limit: float) -> ProposalResult:
        """
        Business-rule enforcement:
        • grand_total ≤ budget_limit
        • budget_allocation percentages sum to ~100
        • each line-item total = qty × unit_price
        """
        # Product mix
        raw_mix = data.get("product_mix", [])
        product_mix = []
        for item in raw_mix:
            qty = int(item.get("quantity", 1))
            unit = float(item.get("unit_price", 0))
            total = round(qty * unit, 2)
            product_mix.append(
                ProductMixItem(
                    product_name=item.get("product_name", "Unknown"),
                    category=item.get("category", "General"),
                    unit_price=unit,
                    quantity=qty,
                    total_price=total,
                    sustainability_note=item.get("sustainability_note", ""),
                )
            )

        # Cost breakdown — recalculate from validated line items
        subtotal = round(sum(p.total_price for p in product_mix), 2)
        raw_cb = data.get("cost_breakdown", {})
        tax_pct = float(raw_cb.get("estimated_tax_pct", 10))
        estimated_tax = round(subtotal * tax_pct / 100, 2)
        grand_total = round(subtotal + estimated_tax, 2)

        # Enforce budget cap — scale down proportionally if needed
        if grand_total > budget_limit:
            scale = budget_limit / grand_total
            product_mix, subtotal, estimated_tax, grand_total = self._scale_down(
                product_mix, scale, tax_pct
            )

        cost_breakdown = CostBreakdown(
            subtotal=subtotal,
            estimated_tax_pct=tax_pct,
            estimated_tax=estimated_tax,
            grand_total=grand_total,
        )

        # Budget allocation — normalise to 100%
        raw_alloc = data.get("budget_allocation", {})
        total_pct = sum(raw_alloc.values()) or 1
        budget_allocation = {
            k: round(v / total_pct * 100, 1) for k, v in raw_alloc.items()
        }

        return ProposalResult(
            product_mix=product_mix,
            budget_allocation=budget_allocation,
            cost_breakdown=cost_breakdown,
            impact_summary=data.get("impact_summary", ""),
        )

    @staticmethod
    def _scale_down(
        mix: list[ProductMixItem],
        scale: float,
        tax_pct: float,
    ) -> tuple:
        """Proportionally reduce quantities / prices to fit the budget."""
        new_mix = []
        for p in mix:
            new_total = round(p.total_price * scale, 2)
            new_unit = round(new_total / max(p.quantity, 1), 2)
            new_mix.append(p.model_copy(update={"unit_price": new_unit, "total_price": new_total}))
        subtotal = round(sum(p.total_price for p in new_mix), 2)
        tax = round(subtotal * tax_pct / 100, 2)
        return new_mix, subtotal, tax, round(subtotal + tax, 2)

    # ── persistence ─────────────────────────────────────────────────

    def _save_proposal(self, brief: ProposalInput, result: ProposalResult) -> Proposal:
        """Save the proposal header + individual line items."""
        proposal = Proposal(
            client_name=brief.client_name,
            client_industry=brief.client_industry,
            budget_limit=brief.budget_limit,
            requirements=brief.requirements,
            product_mix=json.dumps([p.model_dump() for p in result.product_mix]),
            budget_allocation=json.dumps(result.budget_allocation),
            cost_breakdown=json.dumps(result.cost_breakdown.model_dump()),
            impact_summary=result.impact_summary,
        )
        self._db.add(proposal)
        self._db.flush()

        for p in result.product_mix:
            item = ProposalItem(
                proposal_id=proposal.id,
                product_name=p.product_name,
                category=p.category,
                quantity=p.quantity,
                unit_price=p.unit_price,
                total_price=p.total_price,
                sustainability_note=p.sustainability_note,
            )
            self._db.add(item)

        self._db.flush()
        return proposal
