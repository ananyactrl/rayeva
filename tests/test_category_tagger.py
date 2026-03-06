"""
Tests for Module 1 — AI Auto-Category & Tag Generator.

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

MOCK_CATEGORY_RESPONSE = {
    "data": {
        "primary_category": "Personal Care",
        "sub_category": "Oral Care",
        "seo_tags": [
            "bamboo-toothbrush",
            "eco-toothbrush",
            "sustainable-oral-care",
            "plastic-free-toothbrush",
            "charcoal-bristles",
            "biodegradable",
            "zero-waste-bathroom",
        ],
        "sustainability_filters": [
            "plastic-free",
            "biodegradable",
            "vegan",
            "compostable",
        ],
        "confidence_score": 0.97,
        "sustainability_score": 88,
        "reasoning": "Bamboo is a rapidly renewable resource and the product is fully compostable, placing it firmly in Personal Care with a high sustainability score.",
    },
    "raw": '{"primary_category":"Personal Care","sub_category":"Oral Care"}',
    "prompt": "Product Name: Bamboo Toothbrush\nDescription: A bamboo toothbrush.",
    "model": "gpt-4o-mini",
    "tokens": 150,
    "latency_ms": 420,
}


# ── Tests ──────────────────────────────────────────────────────────

class TestCategoryEndpoint:
    """Tests for POST /api/v1/category/classify"""

    @patch("modules.category_tagger.service.AIClient")
    def test_classify_success(self, MockAIClient):
        """Valid product → 200 with structured AI result."""
        mock_instance = MagicMock()
        mock_instance.generate_json.return_value = MOCK_CATEGORY_RESPONSE
        MockAIClient.return_value = mock_instance

        response = client.post(
            "/api/v1/category/classify",
            json={
                "name": "Bamboo Toothbrush",
                "description": "A biodegradable bamboo toothbrush with charcoal-infused bristles.",
                "material": "Moso bamboo, nylon-4 bristles",
            },
        )

        assert response.status_code == 200
        body = response.json()

        # Structure checks
        assert "product_id" in body
        assert body["product_name"] == "Bamboo Toothbrush"
        assert body["ai_result"]["primary_category"] == "Personal Care"
        assert body["ai_result"]["sub_category"] == "Oral Care"
        assert isinstance(body["ai_result"]["seo_tags"], list)
        assert isinstance(body["ai_result"]["sustainability_filters"], list)
        assert body["model_used"] == "gpt-4o-mini"
        assert body["latency_ms"] > 0

        # Enriched AI output checks
        assert 0.0 <= body["ai_result"]["confidence_score"] <= 1.0
        assert 0 <= body["ai_result"]["sustainability_score"] <= 100
        assert isinstance(body["ai_result"]["reasoning"], str)

    def test_classify_missing_name(self):
        """Missing required field → 422."""
        response = client.post(
            "/api/v1/category/classify",
            json={"description": "Some description without a name field"},
        )
        assert response.status_code == 422

    def test_classify_short_description(self):
        """Description too short → 422."""
        response = client.post(
            "/api/v1/category/classify",
            json={"name": "Test", "description": "Short"},
        )
        assert response.status_code == 422

    @patch("modules.category_tagger.service.AIClient")
    def test_classify_invalid_category_gets_corrected(self, MockAIClient):
        """AI returns a non-approved category → service fuzzy-matches it."""
        bad_response = {
            **MOCK_CATEGORY_RESPONSE,
            "data": {
                **MOCK_CATEGORY_RESPONSE["data"],
                "primary_category": "Dental Products",  # not in approved list
            },
        }
        mock_instance = MagicMock()
        mock_instance.generate_json.return_value = bad_response
        MockAIClient.return_value = mock_instance

        response = client.post(
            "/api/v1/category/classify",
            json={
                "name": "Bamboo Toothbrush",
                "description": "A biodegradable bamboo toothbrush with charcoal bristles.",
            },
        )

        assert response.status_code == 200
        body = response.json()
        # Should be corrected to an approved category (fuzzy match)
        from modules.category_tagger.constants import PREDEFINED_CATEGORIES
        assert body["ai_result"]["primary_category"] in PREDEFINED_CATEGORIES

    @patch("modules.category_tagger.service.AIClient")
    def test_classify_filters_unapproved_sustainability(self, MockAIClient):
        """AI returns unapproved sustainability filters → they get stripped."""
        bad_response = {
            **MOCK_CATEGORY_RESPONSE,
            "data": {
                **MOCK_CATEGORY_RESPONSE["data"],
                "sustainability_filters": ["plastic-free", "FAKE-FILTER", "unicorn-powered"],
            },
        }
        mock_instance = MagicMock()
        mock_instance.generate_json.return_value = bad_response
        MockAIClient.return_value = mock_instance

        response = client.post(
            "/api/v1/category/classify",
            json={
                "name": "Bamboo Toothbrush",
                "description": "A biodegradable bamboo toothbrush with charcoal bristles.",
            },
        )

        assert response.status_code == 200
        filters = response.json()["ai_result"]["sustainability_filters"]
        assert "plastic-free" in filters
        assert "FAKE-FILTER" not in filters
        assert "unicorn-powered" not in filters


class TestHealthEndpoint:
    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
