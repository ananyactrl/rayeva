"""
API router for Module 1 — AI Auto-Category & Tag Generator.

Keeps the router layer thin:
  • Parse & validate input  (Pydantic does the work)
  • Hand off to the service  (business + AI logic lives there)
  • Return structured JSON   (Pydantic serialises the response)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.connection import get_db
from modules.category_tagger.schemas import CategoryResponse, ProductInput
from modules.category_tagger.service import CategoryTaggerService

router = APIRouter(
    prefix="/api/v1/category",
    tags=["Module 1 – Category & Tag Generator"],
)


@router.post(
    "/classify",
    response_model=CategoryResponse,
    summary="Classify a product and generate SEO tags",
    description=(
        "Accepts a product name + description, calls the AI model, "
        "validates outputs against business rules, stores the result, "
        "and returns structured JSON."
    ),
)
def classify_product(
    payload: ProductInput,
    db: Session = Depends(get_db),
) -> CategoryResponse:
    """
    **Flow**
    1. Validate input (Pydantic)
    2. Build prompt → call AI
    3. Post-validate AI output against predefined categories & filters
    4. Persist to `products` table
    5. Log prompt + response to `ai_logs`
    6. Return `CategoryResponse`
    """
    try:
        service = CategoryTaggerService(db)
        result = service.classify(payload)
        return CategoryResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI processing error: {exc}") from exc
