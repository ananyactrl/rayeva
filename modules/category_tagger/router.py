"""
API router for Module 1 — AI Auto-Category & Tag Generator.

Keeps the router layer thin:
  • Parse & validate input  (Pydantic does the work)
  • Hand off to the service  (business + AI logic lives there)
  • Return structured JSON   (Pydantic serialises the response)
"""

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Product
from modules.category_tagger.schemas import (
    BatchClassifyRequest,
    BatchClassifyResponse,
    CategoryResponse,
    ProductInput,
    ProductSummary,
)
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


@router.post(
    "/classify-batch",
    response_model=BatchClassifyResponse,
    summary="Classify up to 20 products in one request",
    description=(
        "Accepts a list of 1–20 products, classifies each sequentially "
        "via the AI model, and returns all results together."
    ),
)
def classify_batch(
    payload: BatchClassifyRequest,
    db: Session = Depends(get_db),
) -> BatchClassifyResponse:
    """Sequential batch — each product goes through the full classify pipeline."""
    service = CategoryTaggerService(db)
    results: list[CategoryResponse] = []
    errors: list[str] = []

    for product in payload.products:
        try:
            result = service.classify(product)
            results.append(CategoryResponse(**result))
        except Exception as exc:
            errors.append(f"{product.name}: {exc}")

    if errors and not results:
        raise HTTPException(status_code=500, detail="; ".join(errors))

    return BatchClassifyResponse(total=len(results), results=results)


@router.get(
    "/products",
    response_model=list[ProductSummary],
    summary="List all classified products",
    description="Returns a paginated list of previously classified products.",
)
def list_products(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
) -> list[ProductSummary]:
    products = (
        db.query(Product)
        .order_by(Product.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        ProductSummary(
            product_id=p.id,
            product_name=p.name,
            primary_category=p.primary_category or "",
            sub_category=p.sub_category or "",
            sustainability_score=int(p.sustainability_score or 50),
            sustainability_filters=json.loads(p.sustainability_filters) if p.sustainability_filters else [],
            created_at=p.created_at.isoformat() if p.created_at else "",
        )
        for p in products
    ]
