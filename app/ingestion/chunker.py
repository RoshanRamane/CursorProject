from app.config import settings
from app.ingestion.loaders import TextSegment


def chunk_segments(segments: list[TextSegment]) -> list[dict]:
    chunks: list[dict] = []
    chunk_index = 0
    size = settings.chunk_size
    overlap = settings.chunk_overlap

    for segment in segments:
        text = segment.text.strip()
        if not text:
            continue

        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    {
                        "text": piece,
                        "page": segment.page,
                        "chunk_index": chunk_index,
                    }
                )
                chunk_index += 1

            if end >= len(text):
                break
            start = max(end - overlap, start + 1)

    return chunks
