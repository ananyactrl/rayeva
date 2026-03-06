"""
Pydantic schemas for Module 1 — request validation & response serialisation.

Using Pydantic v2 for strict typing and automatic OpenAPI doc generation.
"""

from pydantic import BaseModel, Field


# ── Request ─────────────────────────────────────────────────────────

class ProductInput(BaseModel):
    """Payload the client sends to classify a product."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=256,
        examples=["Bamboo Toothbrush"],
        description="Product display name",
    )
    description: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        examples=["A biodegradable bamboo toothbrush with charcoal-infused bristles."],
        description="Full product description",
    )
    material: str | None = Field(
        default=None,
        max_length=256,
        examples=["Moso bamboo, nylon-4 bristles"],
        description="Optional material / composition info",
    )


# ── Response ────────────────────────────────────────────────────────

class CategoryResult(BaseModel):
    """Structured AI output returned to the client (and stored in DB)."""

    primary_category: str
    sub_category: str
    seo_tags: list[str]
    sustainability_filters: list[str]

    # Enriched AI outputs — safe defaults for backward compatibility
    confidence_score: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="AI self-rated confidence in the primary_category (0–1)",
    )
    sustainability_score: int = Field(
        default=50,
        ge=0,
        le=100,
        description="Overall sustainability rating 0–100 (materials, lifecycle, supply chain)",
    )
    reasoning: str = Field(
        default="",
        description="One-sentence explanation of category and score choices",
    )


class CategoryResponse(BaseModel):
    """Top-level API response wrapping the AI result + metadata."""

    product_id: str
    product_name: str
    ai_result: CategoryResult
    model_used: str
    latency_ms: int


# ── Batch classify ────────────────────────────────────────────
class BatchClassifyRequest(BaseModel):
    """Payload for batch product classification."""

    products: list[ProductInput] = Field(
        ...,
        min_length=1,
        max_length=20,
        description="1–20 products to classify in one request",
    )


class BatchClassifyResponse(BaseModel):
    """Results for all products in a batch request."""

    total: int
    results: list[CategoryResponse]


# ── History list ────────────────────────────────────────────
class ProductSummary(BaseModel):
    """Lightweight summary row for the product history list."""

    product_id: str
    product_name: str
    primary_category: str
    sub_category: str
    sustainability_score: int
    sustainability_filters: list[str]
    created_at: str
