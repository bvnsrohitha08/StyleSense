"""Validated request/response contracts for shared knowledge ingestion."""

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class KnowledgeDocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=250)
    source: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=100_000)

    @field_validator("source")
    @classmethod
    def validate_source(cls, value: str) -> str:
        if ".." in value or "\\" in value or value.startswith("/"):
            raise ValueError("source must be a logical identifier, not a filesystem path")
        return value


class KnowledgeIngestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documents: list[KnowledgeDocumentInput] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def bound_total_content(self) -> "KnowledgeIngestionRequest":
        if sum(len(item.content) for item in self.documents) > 500_000:
            raise ValueError("Combined knowledge content cannot exceed 500000 characters")
        identities = [(item.source, item.title) for item in self.documents]
        if len(identities) != len(set(identities)):
            raise ValueError("Document title/source pairs must be unique")
        return self


class KnowledgeIngestionResponse(BaseModel):
    document_count: int
    chunk_count: int
    embedding_model: str


class KnowledgeIndexStatus(BaseModel):
    indexed_chunks: int
    embedding_model: str
