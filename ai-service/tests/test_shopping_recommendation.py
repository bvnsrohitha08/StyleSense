"""Unit tests for stateless AI shopping recommendations without native FAISS execution."""

from __future__ import annotations

import json
import os
import sys
import types
import unittest
from unittest.mock import patch

# Prevent loading native _swigfaiss.pyd under Windows Application Control during offline unit tests.
if "faiss" not in sys.modules:
    sys.modules["faiss"] = types.ModuleType("faiss")
if "app.rag.ingestion_pipeline" not in sys.modules:
    _stub_rag_mod = types.ModuleType("app.rag.ingestion_pipeline")
    _stub_rag_mod.get_rag_pipeline = lambda: None  # type: ignore[attr-defined]
    sys.modules["app.rag.ingestion_pipeline"] = _stub_rag_mod

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.shopping_recommendation import router as shopping_router
from app.llm.groq_client import AIConfigurationError
from app.schemas.shopping import (
    ShoppingCandidateInput,
    ShoppingDiscoveryRequest,
    ShoppingRecommendationRequest,
)
from app.services import shopping_service
from app.services.shopping_service import ShoppingRecommendationError


def _sample_request(*, max_recommendations: int = 3) -> ShoppingRecommendationRequest:
    return ShoppingRecommendationRequest(
        occasion="smart casual",
        wardrobe_items=[
            {"item_id": 10, "name": "White Cotton Shirt", "category": "top", "color": "white", "fabric": "cotton", "tags": []},
        ],
        candidate_products=[
            ShoppingCandidateInput(
                product_id=101,
                name="511 Navy Slim Fit Chinos",
                brand_name="Levi's",
                category="bottom",
                color="Navy",
                aesthetic_tags=["Minimalist", "Smart Casual"],
                price=299900,
                currency="INR",
                description="Navy cotton slim chinos.",
            ),
            ShoppingCandidateInput(
                product_id=102,
                name="Brown Leather Loafer",
                brand_name="Fabindia",
                category="footwear",
                color="Brown",
                aesthetic_tags=["Old Money", "Classic"],
                price=289900,
                currency="INR",
                description="Brown leather loafers.",
            ),
        ],
        style_preferences=["Minimalist"],
        preferred_brands=["Levi's"],
        preferred_colors=["Navy", "White"],
        preferred_fabrics=["cotton"],
        comfort_constraints=["preferred fit: regular"],
        budget_min=100000,
        budget_max=400000,
        budget_currency="INR",
        max_recommendations=max_recommendations,
    )


class ShoppingRecommendationUnitTests(unittest.TestCase):
    def test_schema_rejects_duplicate_candidate_ids_and_over_six_limit(self) -> None:
        base = _sample_request().model_dump()
        base["candidate_products"].append(dict(base["candidate_products"][0]))
        with self.assertRaises(ValueError):
            ShoppingRecommendationRequest.model_validate(base)

        with self.assertRaises(ValueError):
            ShoppingRecommendationRequest.model_validate(
                {**_sample_request().model_dump(), "max_recommendations": 7}
            )

    def test_recommend_shopping_accepts_grounded_candidates(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return [
                    {
                        "title": "Capsule Wardrobe",
                        "text": "Pair crisp white shirts with navy tailored chinos to anchor a minimalist capsule.",
                        "source": "guide.md",
                        "chunk_index": 0,
                        "score": 0.91,
                    }
                ]

        model_payload = {
            "recommendations": [
                {
                    "product_id": 101,
                    "rationale": "Navy chinos pair with your white cotton shirt and fill a bottomwear gap.",
                    "match_reasons": ["Fills bottom gap", "Matches Navy palette"],
                    "compatibility_score": 0.91,
                }
            ]
        }
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value=json.dumps(model_payload)),
        ):
            res = shopping_service.recommend_shopping(_sample_request())

        self.assertEqual(len(res.recommendations), 1)
        self.assertEqual(res.recommendations[0].product_id, 101)
        self.assertEqual(len(res.sources), 1)

    def test_recommend_shopping_rejects_unknown_and_duplicate_ids(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        bad_unknown = json.dumps({
            "recommendations": [
                {
                    "product_id": 999,
                    "rationale": "Invented item",
                    "match_reasons": [],
                    "compatibility_score": 0.8,
                }
            ]
        })
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value=bad_unknown),
        ):
            with self.assertRaises(ShoppingRecommendationError):
                shopping_service.recommend_shopping(_sample_request())

        bad_duplicate = json.dumps({
            "recommendations": [
                {"product_id": 101, "rationale": "First", "match_reasons": [], "compatibility_score": 0.8},
                {"product_id": 101, "rationale": "Duplicate", "match_reasons": [], "compatibility_score": 0.7},
            ]
        })
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value=bad_duplicate),
        ):
            with self.assertRaises(ShoppingRecommendationError):
                shopping_service.recommend_shopping(_sample_request())

    def test_recommend_shopping_rejects_malformed_json_and_propagates_config_error(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value="not valid json"),
        ):
            with self.assertRaises(ShoppingRecommendationError):
                shopping_service.recommend_shopping(_sample_request())

        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", side_effect=AIConfigurationError("Missing key")),
        ):
            with self.assertRaises(AIConfigurationError):
                shopping_service.recommend_shopping(_sample_request())

    def test_shopping_endpoint_requires_secret_and_handles_http(self) -> None:
        test_app = FastAPI()
        test_app.state.record_provider_metrics = lambda *args, **kwargs: None
        test_app.include_router(shopping_router)
        client = TestClient(test_app)
        payload = _sample_request().model_dump()

        with patch("app.security.service_auth.AI_SERVICE_SECRET", "test-ai-secret-value"):
            unauth = client.post("/shopping/recommend", json=payload)
            self.assertEqual(unauth.status_code, 401)

            class FakeRAG:
                def retrieve(self, query: str):
                    return []

            valid_out = json.dumps({
                "recommendations": [
                    {
                        "product_id": 102,
                        "rationale": "Brown leather loafer adds footwear coverage.",
                        "match_reasons": ["Fills footwear gap"],
                        "compatibility_score": 0.84,
                    }
                ]
            })
            with (
                patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
                patch.object(shopping_service, "generate_text", return_value=valid_out),
            ):
                ok = client.post(
                    "/shopping/recommend",
                    headers={"X-AI-Service-Secret": "test-ai-secret-value"},
                    json=payload,
                )
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.json()["recommendations"][0]["product_id"], 102)


class ShoppingDiscoveryUnitTests(unittest.TestCase):
    def _sample_discovery_request(self, *, budget_min=None, budget_max=None) -> ShoppingDiscoveryRequest:
        return ShoppingDiscoveryRequest(
            category="bottom",
            occasion="Work",
            color="Navy",
            aesthetic="Minimalist",
            search_description="breathable cotton trousers",
            platform="all",
            wardrobe_items=[
                {"item_id": 10, "name": "White Linen Shirt", "category": "top", "color": "white", "fabric": "linen", "tags": []},
            ],
            style_preferences=["Minimalist"],
            preferred_brands=["Levi's"],
            preferred_colors=["Navy"],
            preferred_fabrics=["cotton"],
            comfort_constraints=["preferred fit: regular"],
            budget_min=budget_min,
            budget_max=budget_max,
            budget_currency="INR",
            max_suggestions=4,
        )

    def test_discovery_rejects_url_or_domain_in_ai_output(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        bad_url_payload = json.dumps({
            "suggestions": [
                {
                    "title": "Navy Chinos",
                    "category": "bottom",
                    "recommended_colors": ["Navy"],
                    "aesthetics": ["Minimalist"],
                    "occasions": ["Work"],
                    "styling_explanation": "Sharp workwear bottoms.",
                    "wardrobe_gap_explanation": "Fills bottom gap.",
                    "suggested_budget_min": None,
                    "suggested_budget_max": None,
                    "suggested_currency": "INR",
                    "search_keywords": "https://www.amazon.in/dp/B0123456",
                }
            ]
        })
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value=bad_url_payload),
        ):
            with self.assertRaises(ShoppingRecommendationError):
                shopping_service.discover_shopping_concepts(self._sample_discovery_request())

    def test_discovery_strips_unrequested_budget_and_serves_http_endpoint(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return [{"title": "Smart Casual", "text": "Pair navy trousers with white shirts.", "source": "kb", "chunk_index": 0, "score": 0.9}]

        model_out = json.dumps({
            "suggestions": [
                {
                    "title": "Navy Tailored Cotton Chinos",
                    "category": "bottom",
                    "recommended_colors": ["Navy"],
                    "aesthetics": ["Minimalist"],
                    "occasions": ["Work"],
                    "styling_explanation": "Balances your white linen shirt for work.",
                    "wardrobe_gap_explanation": "Adds tailored bottomwear.",
                    "suggested_budget_min": 200000,
                    "suggested_budget_max": 450000,
                    "suggested_currency": "INR",
                    "search_keywords": "navy tailored cotton chinos",
                },
                {
                    "title": "Beige Linen Drawstring Trousers",
                    "category": "bottom",
                    "recommended_colors": ["Beige"],
                    "aesthetics": ["Minimalist"],
                    "occasions": ["Weekend"],
                    "styling_explanation": "Breathable summer alternative.",
                    "wardrobe_gap_explanation": None,
                    "suggested_budget_min": 180000,
                    "suggested_budget_max": 350000,
                    "suggested_currency": "INR",
                    "search_keywords": "beige linen trousers",
                },
            ]
        })
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value=model_out),
        ):
            res = shopping_service.discover_shopping_concepts(
                self._sample_discovery_request(budget_min=None, budget_max=None)
            )
        self.assertEqual(len(res.suggestions), 2)
        self.assertIsNone(res.suggestions[0].suggested_budget_min)
        self.assertIsNone(res.suggestions[0].suggested_budget_max)

        test_app = FastAPI()
        test_app.state.record_provider_metrics = lambda *args, **kwargs: None
        test_app.include_router(shopping_router)
        client = TestClient(test_app)
        req_payload = self._sample_discovery_request(budget_min=150000, budget_max=400000).model_dump()

        with patch("app.security.service_auth.AI_SERVICE_SECRET", "test-ai-secret-value"):
            unauth = client.post("/shopping/discover", json=req_payload)
            self.assertEqual(unauth.status_code, 401)
            with (
                patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
                patch.object(shopping_service, "generate_text", return_value=model_out),
            ):
                ok = client.post(
                    "/shopping/discover",
                    headers={"X-AI-Service-Secret": "test-ai-secret-value"},
                    json=req_payload,
                )
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.json()["suggestions"][0]["suggested_budget_min"], 200000)
