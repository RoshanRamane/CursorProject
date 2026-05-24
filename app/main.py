from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.ollama_client import ollama_client
from app.retrieval.vector_store import vector_store
from app.routes import chat, ingest
from app.schemas import HealthResponse


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.upload_dir_resolved.mkdir(parents=True, exist_ok=True)
    settings.chroma_path_resolved.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="CursorProject RAG API",
    description="Local vector RAG over PDF/DOCX using Ollama + ChromaDB",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(chat.router)

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    reachable = await ollama_client.health_check()
    return HealthResponse(
        status="ok" if reachable else "degraded",
        ollama_reachable=reachable,
        chat_model=settings.ollama_chat_model,
        embed_model=settings.ollama_embed_model,
        documents_in_index=vector_store.document_count(),
    )


@app.get("/")
async def ui() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api")
async def api_info() -> dict:
    return {
        "message": "CursorProject RAG API",
        "ui": "/",
        "docs": "/docs",
        "health": "/health",
    }
