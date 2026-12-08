"""Phase B verification tests for real embeddings, isolated FAISS RAG, image checks, and internal auth."""

from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import numpy as np

from app.config import AI_EMBEDDING_DIMENSION, RAG_INDEX_DIR
from app.embeddings.embedding_manager import get_embedding_manager
from app.llm.groq_client import AIConfigurationError
from app.main import app
from app.rag import ingestion_pipeline
from app.rag.document_loader import SourceDocument, load_documents
from app.utils.image_input import validate_image_reference


def _png_data_url(payload: bytes = b"\x89PNG\r\n\x1a\npayload") -> str:
    return "data:image/png;base64," + base64.b64encode(payload).decode("ascii")


def _jpeg_data_url(payload: bytes = b"\xff\xd8\xff\xe0jpeg") -> str:
    return "data:image/jpeg;base64," + base64.b64encode(payload).decode("ascii")


def _webp_data_url(payload: bytes = b"RIFF\x00\x00\x00\x00WEBPdata") -> str:
    return "data:image/webp;base64," + base64.b64encode(payload).decode("ascii")


class RealIsolatedRAGTests(unittest.TestCase):
    def test_synthetic_corpus_real_embeddings_persistence_and_reload(self) -> None:
        shared_dir_exists_before = (RAG_INDEX_DIR / "manifest.json").exists()

        with tempfile.TemporaryDirectory() as tmp_root:
            root = Path(tmp_root)
            docs_dir = root / "knowledge"
            index_dir = root / "vector_store"
            docs_dir.mkdir(parents=True, exist_ok=True)

            (docs_dir / "linen_summer_guide.md").write_text(
                "Breathable linen shirts and wide-leg trousers keep air circulating in hot humid summers.",
                encoding="utf-8",
            )
            (docs_dir / "formal_tailoring.txt").write_text(
                "Charcoal worsted wool blazers and crisp white oxford shirts suit formal boardroom interviews.",
                encoding="utf-8",
            )
            (docs_dir / "denim_care.json").write_text(
                '{"topic": "denim", "care": "Wash raw indigo selvedge denim cold inside out and line dry."}',
                encoding="utf-8",
            )

            loaded = load_documents(docs_dir)
            self.assertEqual(len(loaded), 3)

            manager = get_embedding_manager()
            query_vec = manager.embed_query("warm summer linen fabric")
            self.assertEqual(query_vec.shape, (1, AI_EMBEDDING_DIMENSION))
            self.assertEqual(query_vec.dtype, np.float32)
            self.assertAlmostEqual(float(np.linalg.norm(query_vec)), 1.0, places=4)

            with (
                patch.object(ingestion_pipeline, "RAG_INDEX_DIR", index_dir),
                patch.object(ingestion_pipeline, "load_documents", return_value=loaded),
            ):
                pipeline = ingestion_pipeline.RAGPipeline()
                result = pipeline.ingest(loaded)
                self.assertEqual(result.document_count, 3)
                self.assertGreaterEqual(result.chunk_count, 3)
                self.assertTrue((index_dir / "manifest.json").is_file())

                summer_hits = pipeline.retrieve("What breathable shirt keeps cool in humid summer weather?", limit=3)
                self.assertTrue(summer_hits)
                self.assertEqual(summer_hits[0]["source"], "linen_summer_guide.md")

                formal_hits = pipeline.retrieve("What blazer fits a formal boardroom interview?", limit=3)
                self.assertTrue(formal_hits)
                self.assertEqual(formal_hits[0]["source"], "formal_tailoring.txt")

                denim_hits = pipeline.retrieve("How do I wash raw indigo selvedge denim?", limit=3)
                self.assertTrue(denim_hits)
                self.assertEqual(denim_hits[0]["source"], "denim_care.json")

                reloaded_pipeline = ingestion_pipeline.RAGPipeline()
                reloaded_hits = reloaded_pipeline.retrieve("humid summer breathable linen", limit=2)
                self.assertEqual(reloaded_hits[0]["source"], "linen_summer_guide.md")

                # Atomic replacement removes removed topics cleanly
                replacement = [
                    SourceDocument(
                        title="Silk Care",
                        source="silk_care.md",
                        content="Hand wash mulberry silk in cool water with neutral detergent.",
                    )
                ]
                replaced = reloaded_pipeline.ingest(replacement)
                self.assertEqual(replaced.document_count, 1)
                self.assertEqual(reloaded_pipeline.store.count(), replaced.chunk_count)
                self.assertEqual(
                    reloaded_pipeline.retrieve("hand wash mulberry silk", limit=1)[0]["source"],
                    "silk_care.md",
                )

        self.assertEqual((RAG_INDEX_DIR / "manifest.json").exists(), shared_dir_exists_before)


class ImageValidationEdgeCaseTests(unittest.TestCase):
    def test_accepts_valid_jpeg_png_webp_and_cloudinary(self) -> None:
        self.assertTrue(validate_image_reference(_jpeg_data_url()).startswith("data:image/jpeg;base64,"))
        self.assertTrue(validate_image_reference(_png_data_url()).startswith("data:image/png;base64,"))
        self.assertTrue(validate_image_reference(_webp_data_url()).startswith("data:image/webp;base64,"))
        self.assertEqual(
            validate_image_reference("https://res.cloudinary.com/demo/image/upload/v1/coat.webp"),
            "https://res.cloudinary.com/demo/image/upload/v1/coat.webp",
        )

    def test_rejects_malformed_urls_schemes_hosts_signatures_and_size(self) -> None:
        invalid_cases = [
            "data:text/plain;base64,aGVsbG8=",
            "data:image/png;base64,not-base64!!!",
            "data:image/png;base64,",
            "data:image/jpeg;base64," + base64.b64encode(b"NOT_JPEG").decode("ascii"),
            "data:image/webp;base64," + base64.b64encode(b"RIFF1234BAD!").decode("ascii"),
            "private://closet/42/shirt.jpg",
            "javascript:alert(1)",
            "http://res.cloudinary.com/demo/shirt.png",
            "https://user:pass@res.cloudinary.com/demo/shirt.png",
            "https://res.cloudinary.com:8443/demo/shirt.png",
            "https://res.cloudinary.com/demo/shirt.png#fragment",
            "https://untrusted.example.com/shirt.png",
            "https://[invalid-host/shirt.png",
        ]
        for candidate in invalid_cases:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                validate_image_reference(candidate)

        with patch("app.utils.image_input.VISION_MAX_IMAGE_BYTES", 32):
            oversized = _png_data_url(b"\x89PNG\r\n\x1a\n" + (b"x" * 64))
            with self.assertRaises(ValueError):
                validate_image_reference(oversized)


class InternalServiceAuthAndErrorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_is_public(self) -> None:
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_protected_endpoints_reject_missing_wrong_or_unconfigured_secret(self) -> None:
        valid_chat = {"message": "Suggest an outfit for office."}
        valid_vision = {"prompt": "Describe garment", "image_url": _png_data_url()}
        valid_ingest = {
            "documents": [{"title": "Guide", "source": "guides/one", "content": "Cotton is breathable."}]
        }

        with patch("app.security.service_auth.AI_SERVICE_SECRET", ""):
            self.assertEqual(self.client.post("/assistant/chat", json=valid_chat).status_code, 503)
            self.assertEqual(self.client.get("/knowledge/status").status_code, 503)

        with patch("app.security.service_auth.AI_SERVICE_SECRET", "test-internal-secret"):
            for method, path, body in [
                ("POST", "/assistant/chat", valid_chat),
                ("POST", "/vision/analyze", valid_vision),
                ("GET", "/knowledge/status", None),
                ("POST", "/knowledge/ingest", valid_ingest),
            ]:
                self.assertEqual(self.client.request(method, path, json=body).status_code, 401)
                self.assertEqual(
                    self.client.request(
                        method,
                        path,
                        json=body,
                        headers={"X-AI-Service-Secret": "wrong-secret"},
                    ).status_code,
                    401,
                )

    def test_chat_and_vision_validation_and_provider_failures(self) -> None:
        headers = {"X-AI-Service-Secret": "test-internal-secret"}
        with patch("app.security.service_auth.AI_SERVICE_SECRET", "test-internal-secret"):
            self.assertEqual(
                self.client.post("/assistant/chat", json={"message": "   "}, headers=headers).status_code,
                422,
            )
            self.assertEqual(
                self.client.post(
                    "/vision/analyze",
                    json={"prompt": "Describe", "image_url": "private://item/1.jpg"},
                    headers=headers,
                ).status_code,
                422,
            )

            class EmptyRAG:
                def retrieve(self, _query: str):
                    return []

            with (
                patch("app.services.fashion_chat_service.get_rag_pipeline", return_value=EmptyRAG()),
                patch(
                    "app.services.fashion_chat_service.generate_text",
                    side_effect=AIConfigurationError("missing key"),
                ),
            ):
                res_503 = self.client.post("/assistant/chat", json={"message": "Outfit ideas"}, headers=headers)
                self.assertEqual(res_503.status_code, 503)

            with (
                patch("app.services.fashion_chat_service.get_rag_pipeline", return_value=EmptyRAG()),
                patch("app.services.fashion_chat_service.generate_text", side_effect=RuntimeError("boom")),
            ):
                res_502 = self.client.post("/assistant/chat", json={"message": "Outfit ideas"}, headers=headers)
                self.assertEqual(res_502.status_code, 502)

            with patch("app.services.vision_service.generate_vision_text", side_effect=RuntimeError("boom")):
                vis_502 = self.client.post(
                    "/vision/analyze",
                    json={"prompt": "Describe shirt", "image_url": _png_data_url()},
                    headers=headers,
                )
                self.assertEqual(vis_502.status_code, 502)


if __name__ == "__main__":
    unittest.main()
