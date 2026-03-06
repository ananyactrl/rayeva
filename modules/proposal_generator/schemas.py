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
    # Estimated price of a non-sustainable equivalent per unit (for ROI calc)
    conventional_alternative_price: float | None = None


class CostBreakdown(BaseModel):
    subtotal: float
    estimated_tax_pct: float
    estimated_tax: float
    grand_total: float


class ROIEstimate(BaseModel):
    """Comparing sustainable spend vs. conventional-product spend."""

    conventional_total_cost: float = Field(
        description="Total cost if client bought conventional equivalents"
    )
    sustainable_total_cost: float = Field(
        description="Actual grand_total of this proposal"
    )
    savings: float = Field(
        description="conventional_total_cost − sustainable_total_cost (negative = premium paid)"
    )
    payback_months: int = Field(
        default=0,
        description="Months until lifecycle savings offset any upfront premium",
    )


# ── Top-level response ──────────────────────────────────────────────

class ProposalResult(BaseModel):
    """Structured AI output — the core proposal data."""

    product_mix: list[ProductMixItem]
    budget_allocation: dict[str, float]
    cost_breakdown: CostBreakdown
    impact_summary: str

    # Enriched outputs — safe defaults for backward compatibility
    roi_estimate: ROIEstimate | None = Field(
        default=None,
        description="ROI comparison: sustainable vs conventional spend",
    )
    carbon_savings_kg: float = Field(
        default=0.0,
        ge=0.0,
        description="Estimated CO₂ saved (kg) vs conventional alternatives in year 1",
    )
    market_positioning: str = Field(
        default="",
        description="One-sentence industry-specific selling point",
    )
    ai_reasoning: str = Field(
        default="",
        description="AI's explanation of the strategic product and allocation choices",
    )
    budget_utilization_pct: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Percentage of budget_limit consumed by grand_total",
    )


class ProposalResponse(BaseModel):
    """API response wrapping the proposal + metadata."""

    proposal_id: str
    client_name: str
    budget_limit: float
    ai_result: ProposalResult
    model_used: str
    latency_ms: int


# ── History list ─────────────────────────────────────────────────────

class ProposalSummary(BaseModel):
    """Lightweight row for the proposals history list."""

    proposal_id: str
    client_name: str
    client_industry: str
    budget_limit: float
    grand_total: float
    budget_utilization_pct: float
    created_at: str
