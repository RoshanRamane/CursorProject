from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Question about your documents")
    top_k: int | None = Field(None, ge=1, le=20, description="Number of chunks to retrieve")


class SourceCitation(BaseModel):
    document_id: str
    filename: str
    page: int | None
    chunk_index: int
    score: float
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceCitation]


class IngestResponse(BaseModel):
    document_id: str
    filename: str
    chunks_indexed: int
    message: str


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    chunk_count: int


class HealthResponse(BaseModel):
    status: str
    ollama_reachable: bool
    chat_model: str
    embed_model: str
    documents_in_index: int
