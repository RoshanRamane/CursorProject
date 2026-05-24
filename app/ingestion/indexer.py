import shutil
from pathlib import Path
from uuid import uuid4

from app.config import settings
from app.ingestion.chunker import chunk_segments
from app.ingestion.loaders import load_document
from app.retrieval.vector_store import vector_store


class IndexerError(Exception):
    pass


async def ingest_file(upload_path: Path, original_filename: str) -> dict:
    settings.upload_dir_resolved.mkdir(parents=True, exist_ok=True)

    document_id = str(uuid4())
    stored_name = f"{document_id}{upload_path.suffix.lower()}"
    stored_path = settings.upload_dir_resolved / stored_name
    shutil.copy2(upload_path, stored_path)

    segments = load_document(stored_path)
    if not segments:
        stored_path.unlink(missing_ok=True)
        raise IndexerError("No text could be extracted from the document.")

    chunks = chunk_segments(segments)
    if not chunks:
        stored_path.unlink(missing_ok=True)
        raise IndexerError("Document produced no indexable chunks.")

    indexed = vector_store.add_document_chunks(
        document_id=document_id,
        filename=original_filename,
        chunks=chunks,
    )

    return {
        "document_id": document_id,
        "filename": original_filename,
        "chunks_indexed": indexed,
        "stored_path": str(stored_path),
    }
