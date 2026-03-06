"""
API router for Module 2 — AI B2B Proposal Generator.

Thin controller: validate → delegate to service → return JSON.
"""

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Proposal
from modules.proposal_generator.schemas import (
    ProposalInput,
    ProposalResponse,
    ProposalSummary,
)
from modules.proposal_generator.service import ProposalGeneratorService

router = APIRouter(
    prefix="/api/v1/proposal",
    tags=["Module 2 – B2B Proposal Generator"],
)


@router.post(
    "/generate",
    response_model=ProposalResponse,
    summary="Generate a B2B sustainable-commerce proposal",
    description=(
        "Accepts a client brief (name, industry, budget, requirements), "
        "generates a sustainable product mix with cost breakdown, "
        "validates against business rules, and returns structured JSON."
    ),
)
def generate_proposal(
    payload: ProposalInput,
    db: Session = Depends(get_db),
) -> ProposalResponse:
    """
    **Flow**
    1. Validate input (Pydantic)
    2. Build prompt → call AI
    3. Validate budget cap, recalculate totals, compute ROI
    4. Persist to `proposals` + `proposal_items`
    5. Log prompt + response to `ai_logs`
    6. Return `ProposalResponse`
    """
    try:
        service = ProposalGeneratorService(db)
        result = service.generate(payload)
        return ProposalResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI processing error: {exc}") from exc


@router.get(
    "/proposals",
    response_model=list[ProposalSummary],
    summary="List all generated proposals",
    description="Returns a paginated list of previously generated B2B proposals.",
)
def list_proposals(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
) -> list[ProposalSummary]:
    proposals = (
        db.query(Proposal)
        .order_by(Proposal.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    summaries = []
    for p in proposals:
        cb = json.loads(p.cost_breakdown) if p.cost_breakdown else {}
        grand_total = float(cb.get("grand_total", 0))
        util_pct = round(grand_total / p.budget_limit * 100, 1) if p.budget_limit else 0.0
        summaries.append(
            ProposalSummary(
                proposal_id=p.id,
                client_name=p.client_name,
                client_industry=p.client_industry,
                budget_limit=p.budget_limit,
                grand_total=grand_total,
                budget_utilization_pct=util_pct,
                created_at=p.created_at.isoformat() if p.created_at else "",
            )
        )
    return summaries


@router.get(
    "/{proposal_id}",
    response_model=ProposalResponse,
    summary="Retrieve a stored proposal by ID",
    description="Fetch the full structured proposal previously generated and stored.",
)
def get_proposal(
    proposal_id: str,
    db: Session = Depends(get_db),
) -> ProposalResponse:
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail=f"Proposal '{proposal_id}' not found")

    cb_raw = json.loads(proposal.cost_breakdown) if proposal.cost_breakdown else {}
    grand_total = float(cb_raw.get("grand_total", 0))
    util_pct = round(grand_total / proposal.budget_limit * 100, 1) if proposal.budget_limit else 0.0

    from modules.proposal_generator.schemas import (
        CostBreakdown, ProductMixItem, ProposalResult,
    )

    product_mix = [
        ProductMixItem(**item)
        for item in (json.loads(proposal.product_mix) if proposal.product_mix else [])
    ]
    cost_breakdown = CostBreakdown(**cb_raw) if cb_raw else CostBreakdown(
        subtotal=0, estimated_tax_pct=0, estimated_tax=0, grand_total=0
    )
    budget_alloc = json.loads(proposal.budget_allocation) if proposal.budget_allocation else {}

    ai_result = ProposalResult(
        product_mix=product_mix,
        budget_allocation=budget_alloc,
        cost_breakdown=cost_breakdown,
        impact_summary=proposal.impact_summary or "",
        budget_utilization_pct=util_pct,
    )

    return ProposalResponse(
        proposal_id=proposal.id,
        client_name=proposal.client_name,
        budget_limit=proposal.budget_limit,
        ai_result=ai_result,
        model_used="stored",
        latency_ms=0,
    )
