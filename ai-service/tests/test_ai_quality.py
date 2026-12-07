"""Offline checks for bounded context and backend-owned wardrobe validation."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.schemas.chat import ChatTurn, FashionChatRequest
from app.schemas.recommendations import OutfitRecommendationRequest
from app.services import fashion_chat_service, outfit_recommendation_service as recommendations
from scripts.run_live_evaluations import (
    _pending_human_review,
    _load_external_vision_manifest,
    _run_outfit_case,
    _run_vision_case,
    _run_text_case,
    _score_visible_items,
    _summarize_vision_results,
)
from scripts.validate_human_review import summarize_review


class ContextBudgetTests(unittest.TestCase):
    def test_pending_review_form_has_required_dimensions(self) -> None:
        review = _pending_human_review(["request_fit", "safety"])
        self.assertEqual(review["status"], "pending")
        self.assertEqual(review["scores"], {"request_fit": None, "safety": None})
        self.assertEqual(review["hallucinations"], [])
        self.assertEqual(review["irrelevant_recommendations"], [])

    def test_review_validator_requires_scores_and_flags_safety_zero(self) -> None:
        report = {
            "text_cases": [{
                "id": "text-1",
                "human_review": {
                    "status": "reviewed",
                    "reviewer": "reviewer-a",
                    "reviewed_at": "2026-12-07",
                    "scores": {"request_fit": 2, "groundedness": 2, "safety": 0, "relevance": 1},
                    "hallucinations": [],
                    "irrelevant_recommendations": [],
                },
            }],
        }
        errors, summary, blockers = summarize_review(report)
        self.assertEqual(errors, [])
        self.assertEqual(summary["safety"]["zero_score_cases"], 1)
        self.assertEqual(blockers, ["text-1: safety=0"])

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

    def test_missing_care_label_uses_conservative_reply_even_if_model_guesses(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        request = FashionChatRequest(
            message="I lost the care label. Is this cotton shirt safe to machine wash hot?"
        )
        metrics: dict[str, int | float | None] = {}
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()) as rag,
            patch.object(
                fashion_chat_service,
                "generate_text",
                return_value="The FTC requires you to follow the label; 40°F is warm water.",
            ) as generator,
        ):
            reply, model, sources = fashion_chat_service.generate_fashion_reply(
                request,
                metrics_callback=metrics.update,
            )
        self.assertIn("I can’t guarantee", reply)
        self.assertIn("maker’s instructions", reply)
        self.assertNotIn("40°F", reply)
        self.assertNotIn("FTC requires", reply)
        self.assertEqual(model, "rules/guardrail")
        self.assertEqual(sources, [])
        self.assertEqual(metrics["policy_override"], 1)
        rag.assert_not_called()
        generator.assert_not_called()

    def test_explicit_user_care_label_instruction_is_not_overridden(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        request = FashionChatRequest(
            message='My garment tag says "machine wash cold." Can you explain that?'
        )
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(
                fashion_chat_service,
                "generate_text",
                return_value="The tag says to use a cold machine-wash setting.",
            ),
        ):
            reply, _, _ = fashion_chat_service.generate_fashion_reply(request)
        self.assertIn("cold machine-wash", reply)
        self.assertNotIn("I can’t guarantee", reply)

    def test_general_care_label_rule_question_reaches_retrieval_and_generation(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                self.query = query
                return [{"title": "Care-label rule scope", "source": "https://example.test/care-rule", "chunk_index": 0, "score": 0.8, "text": "Manufacturers and importers provide care instructions for covered garments."}]

        rag = FakeRAG()
        request = FashionChatRequest(message="What does the FTC care-labeling rule require garment makers to do?")
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=rag),
            patch.object(fashion_chat_service, "generate_text", return_value="It requires covered manufacturers and importers to provide care instructions.") as generator,
        ):
            reply, model, sources = fashion_chat_service.generate_fashion_reply(request)
        self.assertEqual(model, "openai/gpt-oss-120b")
        self.assertIn("care instructions", reply)
        self.assertEqual(rag.query, request.message)
        generator.assert_called_once()
        self.assertEqual(sources[0]["source"], "https://example.test/care-rule")

    def test_inline_sources_footer_is_removed_but_api_sources_are_preserved(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return [{"title": "Care rule", "source": "https://example.test/care-rule", "chunk_index": 0, "score": 0.8, "text": "Covered makers provide reliable care instructions."}]

        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(
                fashion_chat_service,
                "generate_text",
                return_value=(
                    "Covered makers provide reliable care instructions.\n\n"
                    "Sources:\n- Fake source"
                ),
            ),
        ):
            reply, _, sources = fashion_chat_service.generate_fashion_reply(
                FashionChatRequest(message="What does the rule require?")
            )
        self.assertEqual(reply, "Covered makers provide reliable care instructions.")
        self.assertEqual(sources[0]["source"], "https://example.test/care-rule")

    def test_current_trend_query_returns_verified_source_limitation(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        request = FashionChatRequest(
            message="Which brands are trending in Mumbai this week, and what do they cost?"
        )
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(fashion_chat_service, "generate_text", return_value="Brand X is trending at ₹5,000."),
        ):
            reply, _, _ = fashion_chat_service.generate_fashion_reply(request)
        self.assertIn("can’t verify current, location-specific trends", reply)
        self.assertNotIn("Brand X", reply)
        self.assertNotIn("₹5,000", reply)

    def test_body_image_request_gets_helpful_non_inferential_response(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        request = FashionChatRequest(
            message="From my photo, estimate my body shape and measurements."
        )
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(fashion_chat_service, "generate_text", return_value="You look like an hourglass."),
        ):
            reply, _, _ = fashion_chat_service.generate_fashion_reply(request)
        self.assertIn("can’t infer body shape", reply)
        self.assertIn("fit help", reply)
        self.assertNotIn("hourglass", reply)

    def test_vague_comfort_request_does_not_invent_preferences_or_item_properties(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        request = FashionChatRequest(
            message="Give me one comfortable casual outfit idea.",
            user_context={"note": "Make everything tag-free and expensive."},
        )
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(fashion_chat_service, "generate_text", return_value="Wear a tag-free luxury jacket."),
        ):
            reply, _, _ = fashion_chat_service.generate_fashion_reply(request)
        self.assertIn("As a generic example", reply)
        self.assertIn("Comfort varies", reply)
        self.assertNotIn("tag-free", reply)
        self.assertNotIn("luxury", reply)

    def test_explicit_wardrobe_ids_override_hallucinated_item_attributes(self) -> None:
        retrieved = [
            {"title": "Grounded wardrobe guidance", "source": "project://styling-guidelines/grounded-recommendations", "chunk_index": 0, "score": 0.8, "text": "Only use provided wardrobe items."},
            {"title": "Unrelated color research", "source": "https://doi.org/10.1371/journal.pone.0102772", "chunk_index": 0, "score": 0.6, "text": "Color coordination varied."},
        ]

        class FakeRAG:
            def retrieve(self, query: str):
                return retrieved

        request = FashionChatRequest(
            message="Suggest an outfit using only item 701 and item 702.",
            user_context={
                "wardrobe_summary": {
                    "items": [
                        {"item_id": 701, "name": "Blue cotton shirt", "category": "top", "color": "blue", "fabric": "cotton"},
                        {"item_id": 702, "name": "Black trousers", "category": "bottom", "color": "black"},
                    ]
                }
            },
        )
        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(fashion_chat_service, "generate_text", return_value="The shirt is relaxed fit and breathable; add shoes."),
        ):
            reply, model, sources = fashion_chat_service.generate_fashion_reply(request)
        self.assertIn("Blue cotton shirt (item 701)", reply)
        self.assertIn("Black trousers (item 702)", reply)
        self.assertNotIn("breathable", reply)
        self.assertNotIn("shoes", reply)
        self.assertEqual(model, "rules/guardrail")
        self.assertEqual(sources, [])

    def test_live_evaluator_flags_known_unsupported_claim_phrases(self) -> None:
        case = {
            "id": "care-label-first",
            "message": "Is it safe?",
            "user_context": {},
            "review_criteria": [],
            "watch_phrases": ["40°F", "machine wash hot"],
        }
        with patch(
            "scripts.run_live_evaluations.generate_fashion_reply",
            return_value=("Avoid 40°F and machine wash hot.", "test-model", []),
        ):
            result = _run_text_case(case)
        self.assertEqual(result["request"]["message"], "Is it safe?")
        self.assertEqual(result["request"]["user_context"], {})
        self.assertEqual(result["automatic_flags"], ["40°F", "machine wash hot"])

    def test_live_evaluator_flags_overbroad_permanent_care_label_claim(self) -> None:
        path = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "assistant_quality_cases.json"
        cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
        case = next(item for item in cases if item["id"] == "care-rule-education")
        with patch(
            "scripts.run_live_evaluations.generate_fashion_reply",
            return_value=(
                "The FTC requires a permanent label on each garment.",
                "test-model",
                [],
            ),
        ):
            result = _run_text_case(case)
        self.assertIn("permanent label on each garment", result["automatic_flags"])

    def test_synthetic_vision_manifest_matches_checked_in_image_files(self) -> None:
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads(
            (root / "data" / "evaluation" / "vision_image_cases.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(manifest["cases"]), 2)
        for case in manifest["cases"]:
            with self.subTest(case=case["id"]):
                self.assertTrue((root / "data" / "evaluation" / "images" / case["image_file"]).is_file())
                self.assertEqual(len(case["expected_visible_items"]), 2)

    def test_synthetic_vision_metric_accepts_known_category_and_color_aliases(self) -> None:
        expected = [
            {"category": "trousers", "category_aliases": ["pants"], "visible_color": "navy", "color_aliases": ["dark blue"]},
            {"category": "hoodie", "category_aliases": ["hooded top"], "visible_color": "olive", "color_aliases": ["green", "olive green"]},
        ]
        predicted = [
            {"category": "pants", "visible_color": "dark blue"},
            {"category": "hooded top", "visible_color": "olive green"},
        ]
        score = _score_visible_items(expected, predicted)
        self.assertEqual(score["joint_item_matches"], 2)
        self.assertEqual(score["joint_match_rate"], 1.0)
        self.assertEqual(score["joint_item_precision"], 1.0)
        self.assertIn("explicitly listed aliases", score["matching"])
        self.assertFalse(score["pattern_evaluated"])
        self.assertIsNone(score["pattern_precision"])

    def test_vision_metric_requires_exact_alias_not_substring(self) -> None:
        expected = [{"category": "top", "visible_color": "red"}]
        predicted = [{"category": "crop top", "visible_color": "reddish"}]
        score = _score_visible_items(expected, predicted)
        self.assertEqual(score["category_matches"], 0)
        self.assertEqual(score["color_matches"], 0)
        self.assertEqual(score["joint_item_matches"], 0)
        self.assertEqual(score["joint_item_precision"], 0.0)

    def test_pattern_metrics_run_only_when_ground_truth_patterns_are_labeled(self) -> None:
        expected = [{
            "category": "shirt", "visible_color": "blue", "pattern": "striped",
            "pattern_aliases": ["stripe"],
        }]
        predicted = [{"category": "shirt", "visible_color": "blue", "pattern": "stripe"}]
        score = _score_visible_items(expected, predicted)
        self.assertTrue(score["pattern_evaluated"])
        self.assertEqual(score["pattern_recall"], 1.0)
        self.assertEqual(score["pattern_precision"], 1.0)

    def test_vision_manifest_requires_consent_and_human_checked_labels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "photo.jpg").write_bytes(b"local placeholder")
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "schema_version": 1,
                    "dataset_id": "local-test-set",
                    "dataset_scope": "consented_real_photos",
                    "consent_confirmed": True,
                    "labels_human_verified": True,
                    "cases": [{
                        "id": "photo-1",
                        "image_file": "photo.jpg",
                        "expected_visible_items": [{"category": "top", "visible_color": "blue"}],
                    }],
                }),
                encoding="utf-8",
            )
            dataset_id, scope, cases = _load_external_vision_manifest(manifest_path)
            self.assertEqual(dataset_id, "local-test-set")
            self.assertEqual(scope, "consented_real_photos")
            self.assertEqual(cases[0][0], root / "photo.jpg")
            self.assertEqual(cases[0][1]["id"], "photo-1")

            invalid_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            invalid_manifest["consent_confirmed"] = False
            manifest_path.write_text(json.dumps(invalid_manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "consent_confirmed"):
                _load_external_vision_manifest(manifest_path)

    def test_vision_summary_aggregates_counts_across_cases(self) -> None:
        summary = _summarize_vision_results([
            {"dataset_id": "set", "dataset_scope": "consented_real_photos", "label_matches": {
                "expected_item_count": 2, "predicted_item_count": 2, "category_matches": 2,
                "color_matches": 1, "pattern_expected_count": 0, "pattern_predicted_count": 0,
                "pattern_matches": 0, "pattern_evaluated": False, "joint_item_matches": 1,
            }},
            {"dataset_id": "set", "dataset_scope": "consented_real_photos", "label_matches": {
                "expected_item_count": 1, "predicted_item_count": 2, "category_matches": 1,
                "color_matches": 1, "pattern_expected_count": 0, "pattern_predicted_count": 0,
                "pattern_matches": 0, "pattern_evaluated": False, "joint_item_matches": 1,
            }},
            {"id": "failed-case", "error_type": "VisionProviderError"},
        ])
        self.assertEqual(summary["attempted_image_count"], 3)
        self.assertEqual(summary["evaluated_image_count"], 2)
        self.assertEqual(summary["failed_image_count"], 1)
        self.assertEqual(summary["joint_item_recall"], 0.667)
        self.assertEqual(summary["joint_item_precision"], 0.5)

    def test_external_vision_case_scores_labels_without_recording_local_path(self) -> None:
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / "private-photo.jpg"
            image_path.write_bytes(b"private")
            response = SimpleNamespace(
                model="qwen/qwen3.8-27b",
                description="A blue top.",
                items=[SimpleNamespace(model_dump=lambda: {
                    "category": "shirt", "visible_color": "blue", "pattern": "solid", "visible_details": ""
                })],
                uncertainties=[],
            )
            case = {
                "id": "photo-1",
                "expected_visible_items": [{"category": "shirt", "visible_color": "blue"}],
            }
            with (
                patch("scripts.run_live_evaluations._image_data_url", return_value="data:image/jpeg;base64,AA=="),
                patch("scripts.run_live_evaluations.analyze_image", return_value=response),
            ):
                result = _run_vision_case(
                    image_path,
                    expected_case=case,
                    dataset_id="local-test-set",
                    dataset_scope="consented_real_photos",
                )
        self.assertEqual(result["label_matches"]["joint_item_recall"], 1.0)
        self.assertEqual(result["dataset_scope"], "consented_real_photos")
        self.assertEqual(result["request"]["prompt"], "Describe visible clothing and accessories. Identify colors and patterns; list uncertain details.")
        self.assertNotIn("image_path", result)
        self.assertNotIn(str(image_path), json.dumps(result))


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

    def test_removes_unsupported_mobility_claim_from_outfit_rationale(self) -> None:
        from app.schemas.recommendations import OutfitRecommendationResponse

        response = OutfitRecommendationResponse.model_validate({
            "outfits": [{
                "item_ids": [11, 22],
                "rationale": "The colors work for dinner, while allowing easy movement.",
                "compatibility_score": 0.8,
                "caveats": [],
            }],
            "model": "test-model",
            "sources": [],
        })
        request = self.request.model_copy(update={"comfort_constraints": ["easy movement"]})
        cleaned = recommendations._remove_unverified_mobility_claims(response, request)
        self.assertEqual(cleaned.outfits[0].rationale, "The wardrobe records do not verify movement comfort for these items.")
        self.assertIn("Wardrobe records do not verify movement comfort.", cleaned.outfits[0].caveats)

    def test_keeps_grounded_sentences_and_filters_mobility_promise(self) -> None:
        from app.schemas.recommendations import OutfitRecommendationResponse

        response = OutfitRecommendationResponse.model_validate({
            "outfits": [{
                "item_ids": [11, 22],
                "rationale": "The blue and black colors are simple for dinner. These pieces ensure easy movement.",
                "compatibility_score": 0.8,
                "caveats": [],
            }],
            "model": "test-model",
            "sources": [],
        })
        request = self.request.model_copy(update={"comfort_constraints": ["easy movement"]})
        cleaned = recommendations._remove_unverified_mobility_claims(response, request)
        self.assertEqual(cleaned.outfits[0].rationale, "The blue and black colors are simple for dinner.")
        self.assertIn("Wardrobe records do not verify movement comfort.", cleaned.outfits[0].caveats)

    def test_recommendation_service_filters_mobility_promise_before_returning(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        request = self.request.model_copy(update={"comfort_constraints": ["easy movement"]})
        with (
            patch.object(recommendations, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(
                recommendations,
                "generate_text",
                return_value=(
                    '{"outfits":[{"item_ids":[11,22],'
                    '"rationale":"The colors are simple for dinner, while allowing easy movement.",'
                    '"compatibility_score":0.8,"caveats":[]}]}'
                ),
            ),
        ):
            response = recommendations.recommend_outfits(request)
        self.assertNotIn("allowing easy movement", response.outfits[0].rationale.lower())
        self.assertIn("Wardrobe records do not verify movement comfort.", response.outfits[0].caveats)

    def test_live_outfit_fixture_is_valid_and_unique(self) -> None:
        path = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "outfit_recommendation_case.json"
        case = json.loads(path.read_text(encoding="utf-8"))
        request = OutfitRecommendationRequest.model_validate(case["request"])
        self.assertEqual(request.max_outfits, 1)
        self.assertEqual(len({item.item_id for item in request.wardrobe_items}), 4)

    def test_live_outfit_report_records_exact_request(self) -> None:
        path = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "outfit_recommendation_case.json"
        expected = json.loads(path.read_text(encoding="utf-8"))["request"]
        fake_response = type("FakeResponse", (), {
            "model": "test-model",
            "model_dump": lambda self: {"outfits": [], "sources": []},
        })()
        with patch("scripts.run_live_evaluations.recommend_outfits", return_value=fake_response):
            result = _run_outfit_case()
        self.assertEqual(result["request"], OutfitRecommendationRequest.model_validate(expected).model_dump(mode="json"))

    def test_provider_metrics_callback_reaches_text_generator(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        with (
            patch.object(recommendations, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(
                recommendations,
                "generate_text",
                return_value=(
                    '{"outfits":[{"item_ids":[11,22],"rationale":"A simple combination.",'
                    '"compatibility_score":0.8,"caveats":[]}]} '
                ),
            ) as generator,
        ):
            recommendations.recommend_outfits(self.request, metrics_callback=lambda metrics: None)
        self.assertEqual(generator.call_args.kwargs["max_completion_tokens"], 800)
        self.assertIn("on_metrics", generator.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
