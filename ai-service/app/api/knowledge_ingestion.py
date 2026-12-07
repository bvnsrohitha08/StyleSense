"""Internal endpoints to build and inspect the shared fashion RAG index."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import AI_EMBEDDING_MODEL
from app.rag.document_loader import SourceDocument
from app.rag.ingestion_pipeline import get_rag_pipeline
from app.schemas.knowledge import (
    KnowledgeIngestionRequest,
    KnowledgeIngestionResponse,
    KnowledgeIndexStatus,
)
from app.security.service_auth import require_ai_service_secret

router = APIRouter(prefix="/knowledge", tags=["Knowledge base"])


@router.get(
    "/status",
    response_model=KnowledgeIndexStatus,
    dependencies=[Depends(require_ai_service_secret)],
)
def index_status() -> KnowledgeIndexStatus:
    try:
        pipeline = get_rag_pipeline()
        pipeline.ensure_index()
        return KnowledgeIndexStatus(indexed_chunks=pipeline.store.count(), embedding_model=AI_EMBEDDING_MODEL)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge index is unavailable",
        ) from exc


@router.post(
    "/ingest",
    response_model=KnowledgeIngestionResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def ingest_knowledge(request: KnowledgeIngestionRequest) -> KnowledgeIngestionResponse:
    documents = [
        SourceDocument(
            title=item.title,
            content=item.content,
            source=item.source,
            source_title=item.source_title,
            publisher=item.publisher,
            source_license=item.source_license,
            license_url=item.license_url,
            accessed_at=item.accessed_at,
            provenance_type=item.provenance_type,
            source_metadata=item.source_metadata,
        )
        for item in request.documents
    ]
    try:
        result = get_rag_pipeline().ingest(documents)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge indexing failed; existing index was preserved",
        ) from exc
    return KnowledgeIngestionResponse(
        document_count=result.document_count,
        chunk_count=result.chunk_count,
        embedding_model=result.embedding_model,
    )
