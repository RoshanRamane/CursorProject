import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.ingestion.indexer import IndexerError, ingest_file
from app.ingestion.loaders import SUPPORTED_EXTENSIONS
from app.schemas import DocumentInfo, IngestResponse

router = APIRouter(prefix="/api", tags=["ingest"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_document(file: UploadFile = File(...)) -> IngestResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        tmp.write(content)
        temp_path = Path(tmp.name)

    try:
        result = await ingest_file(temp_path, file.filename)
    except IndexerError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        temp_path.unlink(missing_ok=True)

    return IngestResponse(
        document_id=result["document_id"],
        filename=result["filename"],
        chunks_indexed=result["chunks_indexed"],
        message="Document indexed successfully.",
    )


@router.get("/documents", response_model=list[DocumentInfo])
async def list_documents() -> list[DocumentInfo]:
    from app.retrieval.vector_store import vector_store

    return [DocumentInfo(**doc) for doc in vector_store.list_documents()]


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str) -> dict:
    from app.retrieval.vector_store import vector_store

    removed = vector_store.delete_document(document_id)
    if removed == 0:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document_id": document_id, "chunks_removed": removed}
