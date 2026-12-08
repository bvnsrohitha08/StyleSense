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
