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


class CategoryResponse(BaseModel):
    """Top-level API response wrapping the AI result + metadata."""

    product_id: str
    product_name: str
    ai_result: CategoryResult
    model_used: str
    latency_ms: int
