"""
API router for Module 2 — AI B2B Proposal Generator.

Thin controller: validate → delegate to service → return JSON.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.connection import get_db
from modules.proposal_generator.schemas import ProposalInput, ProposalResponse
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
    3. Validate budget cap, recalculate totals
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
