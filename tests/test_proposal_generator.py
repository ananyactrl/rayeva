"""
Tests for Module 2 — AI B2B Proposal Generator.

Uses unittest.mock to patch the AI call so tests run
without an API key and are deterministic.
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# ── Mock AI response ───────────────────────────────────────────────

MOCK_PROPOSAL_DATA = {
    "product_mix": [
        {
            "product_name": "Compostable Cutlery Set (100 pcs)",
            "category": "Kitchen & Dining",
            "unit_price": 12.50,
            "quantity": 20,
            "total_price": 250.00,
            "sustainability_note": "Made from cornstarch, fully compostable within 90 days.",
            "conventional_alternative_price": 9.00,
        },
        {
            "product_name": "Biodegradable Garbage Bags (50 pcs)",
            "category": "Cleaning & Laundry",
            "unit_price": 8.00,
            "quantity": 30,
            "total_price": 240.00,
            "sustainability_note": "Plant-based, breaks down in 6 months.",
            "conventional_alternative_price": 5.50,
        },
        {
            "product_name": "Recycled Paper Napkins (200 pcs)",
            "category": "Kitchen & Dining",
            "unit_price": 5.00,
            "quantity": 40,
            "total_price": 200.00,
            "sustainability_note": "100% post-consumer recycled paper, unbleached.",
            "conventional_alternative_price": 3.80,
        },
    ],
    "budget_allocation": {
        "Kitchen & Dining": 55,
        "Cleaning & Laundry": 30,
        "Packaging": 15,
    },
    "cost_breakdown": {
        "subtotal": 690.00,
        "estimated_tax_pct": 10,
        "estimated_tax": 69.00,
        "grand_total": 759.00,
    },
    "impact_summary": (
        "This proposal replaces single-use plastics with compostable and recycled "
        "alternatives, potentially diverting 15 kg of plastic from landfills monthly. "
        "Partnering with Rayeva positions GreenGrocer Co. as an environmentally "
        "responsible leader in the hospitality industry."
    ),
    "roi_estimate": {
        "conventional_total_cost": 582.00,
        "sustainable_total_cost": 759.00,
        "savings": -177.00,
        "payback_months": 3,
    },
    "carbon_savings_kg": 42.5,
    "market_positioning": "Ideal for hospitality chains pursuing sustainability certifications such as Green Key or LEED.",
    "ai_reasoning": "The product mix targets the highest-volume consumable categories for a hospitality client. Compostable cutlery and biodegradable bags address the most visible waste streams, while recycled napkins complete a zero-waste table setting.",
}

MOCK_PROPOSAL_RESPONSE = {
    "data": MOCK_PROPOSAL_DATA,
    "raw": json.dumps(MOCK_PROPOSAL_DATA),
    "prompt": "Client: GreenGrocer Co.\nIndustry: Hospitality\nBudget Limit: 5000.0",
    "model": "gpt-4o-mini",
    "tokens": 350,
    "latency_ms": 1200,
}


# ── Tests ──────────────────────────────────────────────────────────

class TestProposalEndpoint:
    """Tests for POST /api/v1/proposal/generate"""

    @patch("modules.proposal_generator.service.AIClient")
    def test_generate_success(self, MockAIClient):
        """Valid brief → 200 with structured proposal."""
        mock_instance = MagicMock()
        mock_instance.generate_json.return_value = MOCK_PROPOSAL_RESPONSE
        MockAIClient.return_value = mock_instance

        response = client.post(
            "/api/v1/proposal/generate",
            json={
                "client_name": "GreenGrocer Co.",
                "client_industry": "Hospitality",
                "budget_limit": 5000.0,
                "requirements": "Must include compostable cutlery.",
            },
        )

        assert response.status_code == 200
        body = response.json()

        assert "proposal_id" in body
        assert body["client_name"] == "GreenGrocer Co."
        assert body["budget_limit"] == 5000.0
        assert isinstance(body["ai_result"]["product_mix"], list)
        assert len(body["ai_result"]["product_mix"]) == 3
        assert "budget_allocation" in body["ai_result"]
        assert "cost_breakdown" in body["ai_result"]
        assert body["ai_result"]["cost_breakdown"]["grand_total"] <= 5000.0
        assert len(body["ai_result"]["impact_summary"]) > 0

        # Enriched AI output checks
        assert "roi_estimate" in body["ai_result"]
        assert body["ai_result"]["carbon_savings_kg"] >= 0.0
        assert isinstance(body["ai_result"]["market_positioning"], str)
        assert isinstance(body["ai_result"]["ai_reasoning"], str)
        assert 0.0 <= body["ai_result"]["budget_utilization_pct"] <= 100.0

    def test_generate_missing_client_name(self):
        """Missing required field → 422."""
        response = client.post(
            "/api/v1/proposal/generate",
            json={
                "client_industry": "Hospitality",
                "budget_limit": 5000.0,
            },
        )
        assert response.status_code == 422

    def test_generate_zero_budget(self):
        """Budget ≤ 0 → 422."""
        response = client.post(
            "/api/v1/proposal/generate",
            json={
                "client_name": "Test Corp",
                "client_industry": "Retail",
                "budget_limit": 0,
            },
        )
        assert response.status_code == 422

    @patch("modules.proposal_generator.service.AIClient")
    def test_generate_budget_cap_enforcement(self, MockAIClient):
        """AI exceeds budget → service scales down to fit."""
        # Create a response where grand_total ($759) exceeds a $500 budget
        mock_instance = MagicMock()
        mock_instance.generate_json.return_value = MOCK_PROPOSAL_RESPONSE
        MockAIClient.return_value = mock_instance

        response = client.post(
            "/api/v1/proposal/generate",
            json={
                "client_name": "BudgetTest Inc.",
                "client_industry": "Retail",
                "budget_limit": 500.0,  # lower than the mock's $759 grand total
            },
        )

        assert response.status_code == 200
        grand_total = response.json()["ai_result"]["cost_breakdown"]["grand_total"]
        assert grand_total <= 500.0

    @patch("modules.proposal_generator.service.AIClient")
    def test_line_item_totals_recalculated(self, MockAIClient):
        """Service recalculates total_price = qty × unit_price."""
        mock_instance = MagicMock()
        mock_instance.generate_json.return_value = MOCK_PROPOSAL_RESPONSE
        MockAIClient.return_value = mock_instance

        response = client.post(
            "/api/v1/proposal/generate",
            json={
                "client_name": "MathCheck Ltd.",
                "client_industry": "Education",
                "budget_limit": 10000.0,
            },
        )

        assert response.status_code == 200
        for item in response.json()["ai_result"]["product_mix"]:
            expected = round(item["unit_price"] * item["quantity"], 2)
            assert item["total_price"] == expected
