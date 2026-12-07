"""Offline checks for bounded context and backend-owned wardrobe validation."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from app.schemas.chat import ChatTurn, FashionChatRequest
from app.schemas.recommendations import OutfitRecommendationRequest
from app.services import outfit_recommendation_service as recommendations


class ContextBudgetTests(unittest.TestCase):
    def test_rejects_oversized_combined_history(self) -> None:
        turns = [ChatTurn(role="user", content="x" * 4000) for _ in range(4)]
        with self.assertRaises(ValueError):
            FashionChatRequest(message="Help", history=turns)

    def test_rejects_oversized_combined_knowledge_context(self) -> None:
        with self.assertRaises(ValueError):
            FashionChatRequest(message="Help", knowledge_context=["x" * 4000, "y" * 4001])

    def test_live_evaluation_cases_are_valid_bounded_chat_requests(self) -> None:
        path = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "assistant_quality_cases.json"
        cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
        self.assertGreaterEqual(len(cases), 5)
        for case in cases:
            with self.subTest(case=case["id"]):
                request = FashionChatRequest(
                    message=case["message"],
                    user_context=case["user_context"],
                )
                self.assertTrue(request.message)


class OutfitRecommendationSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.request = OutfitRecommendationRequest(
            message="Suggest something comfortable for dinner.",
            occasion="dinner",
            wardrobe_items=[
                {"item_id": 11, "name": "Blue shirt", "category": "top", "color": "blue"},
                {"item_id": 22, "name": "Black trousers", "category": "bottom", "color": "black"},
            ],
        )

    def test_rejects_model_ids_not_in_backend_supplied_wardrobe(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        with (
            patch.object(recommendations, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(
                recommendations,
                "generate_text",
                return_value=(
                    '{"outfits":[{"item_ids":[11,999],"rationale":"Matches the request.",'
                    '"compatibility_score":0.8,"caveats":[]}]}'
                ),
            ),
            self.assertRaises(recommendations.OutfitRecommendationError),
        ):
            recommendations.recommend_outfits(self.request)

    def test_accepts_only_validated_backend_supplied_ids(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        with (
            patch.object(recommendations, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(
                recommendations,
                "generate_text",
                return_value=(
                    '{"outfits":[{"item_ids":[11,22],"rationale":"Comfortable separates.",'
                    '"compatibility_score":0.8,"caveats":[]}]}'
                ),
            ),
        ):
            response = recommendations.recommend_outfits(self.request)
        self.assertEqual(response.outfits[0].item_ids, [11, 22])
        self.assertEqual(response.model, "openai/gpt-oss-120b")


if __name__ == "__main__":
    unittest.main()
