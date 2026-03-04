"""
Pydantic schemas for Module 2 — B2B Proposal Generator.

Strict typing for request validation and response serialisation.
"""

from pydantic import BaseModel, Field


# ── Request ─────────────────────────────────────────────────────────

class ProposalInput(BaseModel):
    """Client brief submitted by the sales team."""

    client_name: str = Field(
        ...,
        min_length=2,
        max_length=256,
        examples=["GreenGrocer Co."],
        description="Name of the B2B client / company",
    )
    client_industry: str = Field(
        ...,
        min_length=2,
        max_length=128,
        examples=["Hospitality"],
        description="Industry vertical of the client",
    )
    budget_limit: float = Field(
        ...,
        gt=0,
        examples=[5000.0],
        description="Maximum budget in the working currency",
    )
    requirements: str | None = Field(
        default=None,
        max_length=2000,
        examples=["Must include compostable cutlery and biodegradable bags."],
        description="Free-text special requirements or preferences",
    )


# ── Nested response objects ─────────────────────────────────────────

class ProductMixItem(BaseModel):
    product_name: str
    category: str
    unit_price: float
    quantity: int
    total_price: float
    sustainability_note: str


class CostBreakdown(BaseModel):
    subtotal: float
    estimated_tax_pct: float
    estimated_tax: float
    grand_total: float


# ── Top-level response ──────────────────────────────────────────────

class ProposalResult(BaseModel):
    """Structured AI output — the core proposal data."""

    product_mix: list[ProductMixItem]
    budget_allocation: dict[str, float]
    cost_breakdown: CostBreakdown
    impact_summary: str


class ProposalResponse(BaseModel):
    """API response wrapping the proposal + metadata."""

    proposal_id: str
    client_name: str
    budget_limit: float
    ai_result: ProposalResult
    model_used: str
    latency_ms: int
