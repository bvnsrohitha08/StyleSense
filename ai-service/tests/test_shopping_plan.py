"""Unit tests for Phase 19.3 AI shopping planner endpoint and FAISS/Groq grounding."""

from __future__ import annotations

import json
import os
import sys
import types
import unittest
from unittest.mock import patch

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
from app.schemas.shopping import ShoppingPlanRequest
from app.services import shopping_service
from app.services.shopping_service import ShoppingRecommendationError


def _sample_plan_request(*, mode: str = "comprehensive") -> ShoppingPlanRequest:
    return ShoppingPlanRequest(
        mode=mode,  # type: ignore[arg-type]
        occasion="Smart Casual",
        wardrobe_items=[
            {"item_id": 11, "name": "White Cotton Shirt", "category": "top", "color": "White", "fabric": "cotton", "tags": []},
            {"item_id": 12, "name": "Dark Navy Chinos", "category": "bottom", "color": "Navy", "fabric": "cotton", "tags": []},
        ],
        anchor_items=[
            {"item_id": 11, "name": "White Cotton Shirt", "category": "top", "color": "White", "fabric": "cotton", "tags": []},
        ]
        if mode == "shop_the_outfit"
        else [],
        style_preferences=["Minimalist"],
        preferred_colors=["Olive", "Navy"],
        preferred_fabrics=["cotton"],
        comfort_constraints=["preferred fit: regular"],
        budget_total=500000,
        budget_currency="INR",
        verified_context={"gaps": [{"category": "outerwear", "priority": "high"}]},
        max_concepts=4,
    )


class ShoppingPlanUnitTests(unittest.TestCase):
    def test_plan_shopping_validates_owned_ids_and_returns_faiss_sources(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                self.last_query = query
                return [
                    {
                        "title": "Minimalist Capsule Rules",
                        "text": "Olive overshirts layer naturally across white shirts and navy trousers.",
                        "source": "capsule.md",
                        "chunk_index": 1,
                        "score": 0.93,
                    }
                ]

        fake_rag = FakeRAG()
        model_payload = {
            "summary": "Add one breathable outerwear layer to multiply outfit options.",
            "concepts": [
                {
                    "title": "Olive Cotton Overshirt",
                    "category": "outerwear",
                    "suggested_colors": ["Olive"],
                    "priority": "high",
                    "occasions": ["Smart Casual", "Weekend"],
                    "styling_rationale": "Pairs cleanly with your white cotton shirt and dark chinos.",
                    "versatility_note": "Adds layering structure across neutral tops and bottoms.",
                    "compatible_item_ids": [11, 12, 999999],
                    "search_keywords": "olive cotton casual overshirt",
                }
            ],
        }
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=fake_rag),
            patch.object(shopping_service, "generate_text", return_value=json.dumps(model_payload)),
        ):
            res = shopping_service.plan_shopping_concepts(_sample_plan_request())

        self.assertEqual(len(res.concepts), 1)
        self.assertEqual(res.concepts[0].compatible_item_ids, [11, 12])
        self.assertEqual(len(res.sources), 1)
        self.assertEqual(res.sources[0]["title"], "Minimalist Capsule Rules")

    def test_plan_shopping_rejects_urls_and_external_domains(self) -> None:
        class FakeRAG:
            def retrieve(self, _query: str):
                return []

        bad_payload = {
            "summary": "Check amazon.in for deals.",
            "concepts": [
                {
                    "title": "Buy at https://amazon.in/shirt",
                    "category": "outerwear",
                    "suggested_colors": ["Olive"],
                    "priority": "high",
                    "occasions": ["Casual"],
                    "styling_rationale": "Visit www.myntra.com for pricing.",
                    "versatility_note": "Good fit.",
                    "compatible_item_ids": [11],
                    "search_keywords": "olive cotton overshirt",
                }
            ],
        }
        with (
            patch.object(shopping_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(shopping_service, "generate_text", return_value=json.dumps(bad_payload)),
        ):
            with self.assertRaises(ShoppingRecommendationError):
                shopping_service.plan_shopping_concepts(_sample_plan_request())

    def test_plan_endpoint_requires_service_secret_and_handles_missing_key(self) -> None:
        app = FastAPI()
        app.state.record_provider_metrics = lambda *args, **kwargs: None
        app.include_router(shopping_router)
        client = TestClient(app)

        req_body = _sample_plan_request(mode="shop_the_outfit").model_dump()
        with patch("app.security.service_auth.AI_SERVICE_SECRET", "unit-test-ai-secret"):
            unauth = client.post("/shopping/plan", json=req_body)
            self.assertEqual(unauth.status_code, 401)

            with patch(
                "app.api.shopping_recommendation.plan_shopping_concepts",
                side_effect=AIConfigurationError("missing groq"),
            ):
                missing_cfg = client.post(
                    "/shopping/plan",
                    headers={"X-AI-Service-Secret": "unit-test-ai-secret"},
                    json=req_body,
                )
            self.assertEqual(missing_cfg.status_code, 503)


if __name__ == "__main__":
    unittest.main()
