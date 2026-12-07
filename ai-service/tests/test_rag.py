"""Regression checks for chunking, persistence, retrieval, and RAG chat wiring."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from app.api import fashion_assistant, knowledge_ingestion
from app.rag.context_builder import build_retrieved_context
from app.rag.document_loader import SourceDocument, load_documents
from app.rag.ingestion_pipeline import IngestionResult
from app.schemas.chat import FashionChatRequest
from app.schemas.knowledge import KnowledgeIngestionRequest
from app.rag.text_splitter import split_text
from app.rag.vector_store import FaissVectorStore


class TextSplitterTests(unittest.TestCase):
    def test_splits_long_text_with_overlap_and_keeps_all_content(self) -> None:
        text = " ".join(f"word{i}" for i in range(400))
        chunks = split_text(text, chunk_size=220, overlap=45)
        self.assertGreater(len(chunks), 2)
        overlap = set(chunks[0].split()[-10:]) & set(chunks[1].split()[:10])
        self.assertTrue(overlap)
        self.assertIn("word399", chunks[-1])

    def test_rejects_invalid_overlap(self) -> None:
        with self.assertRaises(ValueError):
            split_text("knowledge", chunk_size=100, overlap=100)


class RetrievedContextTests(unittest.TestCase):
    def test_prompt_keeps_source_attribution_without_license_boilerplate(self) -> None:
        context = build_retrieved_context([{
            "title": "Care guidance",
            "source": "https://example.test/care",
            "chunk_index": 0,
            "text": "Follow the garment's care label.",
            "source_title": "Care Labeling Rule",
            "source_license": "U.S. government work; public domain subject to exceptions",
            "source_metadata": {"publisher": "Federal Trade Commission"},
        }])
        self.assertIn("Care Labeling Rule", context)
        self.assertIn("Federal Trade Commission", context)
        self.assertIn("https://example.test/care", context)
        self.assertIn("Follow the garment's care label.", context)
        self.assertNotIn("public domain subject to exceptions", context)


class FaissVectorStoreTests(unittest.TestCase):
    def test_search_and_reload_preserve_chunk_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir)
            store = FaissVectorStore(path)
            chunks = [
                {
                    "vector_id": 10,
                    "document_id": "linen-guide",
                    "chunk_index": 0,
                    "title": "Linen Care",
                    "source": "linen.md",
                    "text": "Wash linen gently.",
                },
                {
                    "vector_id": 11,
                    "document_id": "denim-guide",
                    "chunk_index": 0,
                    "title": "Denim Care",
                    "source": "denim.md",
                    "text": "Wash denim inside out.",
                },
            ]
            vectors = np.zeros((2, 384), dtype=np.float32)
            vectors[0, 0] = 1.0
            vectors[1, 1] = 1.0
            store.replace_all(chunks, vectors, "BAAI/bge-small-en-v1.5")

            results = store.search(vectors[0], limit=2)
            self.assertEqual(results[0]["title"], "Linen Care")
            self.assertAlmostEqual(results[0]["score"], 1.0)

            reloaded = FaissVectorStore(path)
            restored = reloaded.search(vectors[1], limit=1)
            self.assertEqual(restored[0]["text"], "Wash denim inside out.")

            with patch.object(store, "_persist_pair", side_effect=OSError("simulated write failure")):
                with self.assertRaises(OSError):
                    store.replace_all([chunks[1]], vectors[1:2], "BAAI/bge-small-en-v1.5")
            after_failure = FaissVectorStore(path).search(vectors[0], limit=1)
            self.assertEqual(after_failure[0]["title"], "Linen Care")


class RAGEndpointTests(unittest.TestCase):
    def test_internal_ingestion_and_chat_return_retrieved_sources(self) -> None:
        retrieved = [{
            "title": "Linen Care",
            "source": "fashion-guides/linen-care",
            "chunk_index": 0,
            "score": 0.82,
            "source_title": "Official Linen Care Guide",
            "publisher": "Textile Research Office",
            "source_license": "CC BY 4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "text": "Linen is breathable and useful in warm weather.",
        }]

        class FakeStore:
            def count(self) -> int:
                return 1

        class FakePipeline:
            store = FakeStore()

            def ensure_index(self) -> None:
                pass

            def ingest(self, documents):
                self.received_documents = list(documents)
                return IngestionResult(1, 1, "BAAI/bge-small-en-v1.5")

            def retrieve(self, query: str):
                self.received_query = query
                return retrieved

        pipeline = FakePipeline()
        generated_messages: list[dict[str, str]] = []

        def fake_generate(messages: list[dict[str, str]], **kwargs) -> str:
            generated_messages.extend(messages)
            return "Linen is a breathable option for warm weather."

        with (
            patch.object(knowledge_ingestion, "get_rag_pipeline", return_value=pipeline),
            patch("app.services.fashion_chat_service.get_rag_pipeline", return_value=pipeline),
            patch("app.services.fashion_chat_service.generate_text", side_effect=fake_generate),
        ):
            indexed = knowledge_ingestion.ingest_knowledge(KnowledgeIngestionRequest.model_validate({"documents": [{
                    "title": "Linen Care",
                    "source": "fashion-guides/linen-care",
                    "content": "Linen is breathable and useful in warm weather.",
                }]}))
            self.assertEqual(indexed.chunk_count, 1)

            response = fashion_assistant.chat(FashionChatRequest(message="What fabric works well in hot weather?"))
            self.assertEqual(response.sources[0].source, "fashion-guides/linen-care")
            self.assertEqual(response.sources[0].source_license, "CC BY 4.0")
            self.assertEqual(
                response.sources[0].license_url,
                "https://creativecommons.org/licenses/by/4.0/",
            )
            self.assertTrue(any("Linen is breathable and useful" in item["content"] for item in generated_messages))

    def test_manifest_loader_preserves_source_license_and_attribution(self) -> None:
        documents = load_documents()
        self.assertEqual(len(documents), 20)
        researched = next(item for item in documents if item.source.startswith("https://doi.org/"))
        self.assertTrue(researched.source_title)
        self.assertTrue(researched.publisher)
        self.assertIn("CC BY", researched.source_license)
        self.assertTrue(researched.license_url.startswith("https://creativecommons.org/"))
        ftc_guidance = next(
            item
            for item in documents
            if item.source.endswith("/clothes-captioning-complying-care-labeling-rule")
        )
        self.assertIn("reliable evidence", ftc_guidance.content)
        self.assertEqual(ftc_guidance.publisher, "Federal Trade Commission")
        self.assertIn("public domain", ftc_guidance.source_license)


if __name__ == "__main__":
    unittest.main()
