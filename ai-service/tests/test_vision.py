"""Regression checks for image validation and text/vision model routing."""

from __future__ import annotations

import base64
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.llm import vision_model
from app.llm import text_model
from app.schemas.chat import FashionChatRequest
from app.schemas.vision import VisionAnalyzeRequest
from app.services import fashion_chat_service, vision_service
from app.utils.image_input import validate_image_reference


def _png_data_url() -> str:
    signature = b"\x89PNG\r\n\x1a\n"
    return "data:image/png;base64," + base64.b64encode(signature).decode("ascii")


class ImageReferenceTests(unittest.TestCase):
    def test_accepts_bounded_data_url_and_configured_cloudinary_url(self) -> None:
        self.assertEqual(validate_image_reference(_png_data_url()), _png_data_url())
        self.assertEqual(
            validate_image_reference("https://res.cloudinary.com/stylesense/image/upload/item.png"),
            "https://res.cloudinary.com/stylesense/image/upload/item.png",
        )

    def test_rejects_local_or_unapproved_image_urls(self) -> None:
        for value in (
            "file:///C:/private/item.png",
            "http://res.cloudinary.com/item.png",
            "https://example.com/item.png",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_image_reference(value)

    def test_rejects_image_signature_mismatch(self) -> None:
        fake_png = "data:image/png;base64," + base64.b64encode(b"not a png").decode("ascii")
        with self.assertRaises(ValueError):
            VisionAnalyzeRequest(image_url=fake_png)


class VisionModelRoutingTests(unittest.TestCase):
    def test_vision_wrapper_uses_configured_model_through_shared_text_client(self) -> None:
        messages = [{"role": "user", "content": "Read this label."}]
        with patch("app.llm.vision_model.generate_text", return_value="Cotton") as generate:
            result = vision_model.generate_vision_text(messages)

        self.assertEqual(result, "Cotton")
        generate.assert_called_once_with(
            messages,
            model="qwen/qwen3.8-27b",
            max_completion_tokens=1200,
            temperature=0.7,
            reasoning_effort="none",
            response_format=None,
        )

    def test_vision_wrapper_forwards_metrics_callback_only_when_requested(self) -> None:
        callback = lambda metrics: None
        messages = [{"role": "user", "content": "Describe this."}]
        with patch("app.llm.vision_model.generate_text", return_value="{}") as generate:
            vision_model.generate_vision_text(messages, json_mode=True, on_metrics=callback)
        self.assertIs(generate.call_args.kwargs["on_metrics"], callback)

    def test_text_model_reports_provider_usage_without_exposing_key(self) -> None:
        usage = SimpleNamespace(prompt_tokens=31, completion_tokens=12, total_tokens=43)
        completion = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="A concise reply."))],
            usage=usage,
        )
        client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: completion))
        )
        measured: dict[str, int | float | None] = {}
        with patch.object(text_model, "get_groq_client", return_value=client):
            response = text_model.generate_text(
                [{"role": "user", "content": "Hello"}],
                on_metrics=measured.update,
            )
        self.assertEqual(response, "A concise reply.")
        self.assertEqual(measured["prompt_tokens"], 31)
        self.assertEqual(measured["completion_tokens"], 12)
        self.assertEqual(measured["total_tokens"], 43)
        self.assertEqual(measured["response_characters"], len(response))

    def test_vision_wrapper_can_request_json_mode(self) -> None:
        messages = [{"role": "user", "content": "Describe this clothing."}]
        with patch("app.llm.vision_model.generate_text", return_value="{}") as generate:
            vision_model.generate_vision_text(messages, json_mode=True)
        self.assertEqual(generate.call_args.kwargs["response_format"], {"type": "json_object"})

    def test_vision_endpoint_builds_multimodal_input_and_returns_vision_model(self) -> None:
        captured: list[dict[str, object]] = []

        def fake_generate(messages, **kwargs):
            captured.extend(messages)
            return '{"description":"A navy jacket with a checked shirt.","items":[{"category":"jacket","visible_color":"navy","pattern":"","visible_details":"outer layer"}],"uncertainties":[]}'

        request = VisionAnalyzeRequest(
            prompt="Describe the jacket.",
            image_url=_png_data_url(),
        )
        with patch.object(vision_service, "generate_vision_text", side_effect=fake_generate):
            response = vision_service.analyze_image(request.prompt, request.image_url)

        self.assertEqual(response.model, "qwen/qwen3.8-27b")
        self.assertEqual(response.items[0].category, "jacket")
        self.assertIn("two visibly separate leg tubes", captured[0]["content"])
        self.assertIn("Do not transfer details or categories", captured[0]["content"])
        self.assertIn("between neighboring garments", captured[0]["content"])
        user_content = captured[-1]["content"]
        self.assertIsInstance(user_content, list)
        self.assertEqual(user_content[1]["image_url"]["url"], request.image_url)

    def test_vision_rejects_malformed_or_extra_model_output(self) -> None:
        request = VisionAnalyzeRequest(prompt="Describe the item.", image_url=_png_data_url())
        for answer in (
            "not json",
            '{"description":"jacket","unknown":"fabric"}',
            '{"description":"","items":[],"uncertainties":[]}',
        ):
            with self.subTest(answer=answer):
                with patch.object(vision_service, "generate_vision_text", return_value=answer):
                    with self.assertRaises(vision_service.VisionProviderError):
                        vision_service.analyze_image(request.prompt, request.image_url)

    def test_assistant_selects_qwen_for_images_and_gpt_oss_for_text(self) -> None:
        class FakeRAG:
            def retrieve(self, query: str):
                return []

        captured_vision: list[dict[str, object]] = []

        def fake_vision(messages):
            captured_vision.extend(messages)
            return "A blue denim jacket."

        with (
            patch.object(fashion_chat_service, "get_rag_pipeline", return_value=FakeRAG()),
            patch.object(fashion_chat_service, "generate_vision_text", side_effect=fake_vision),
            patch.object(fashion_chat_service, "generate_text", return_value="Text-only answer."),
        ):
            image_reply = fashion_chat_service.generate_fashion_reply(
                FashionChatRequest(message="What garment is shown?", image_url=_png_data_url())
            )
            text_reply = fashion_chat_service.generate_fashion_reply(
                FashionChatRequest(message="What is a good casual fabric?")
            )

        self.assertEqual(image_reply[1], "qwen/qwen3.8-27b")
        self.assertEqual(text_reply[1], "openai/gpt-oss-120b")
        self.assertIsInstance(captured_vision[-1]["content"], list)


if __name__ == "__main__":
    unittest.main()
