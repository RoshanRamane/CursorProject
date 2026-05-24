from dataclasses import dataclass
from pathlib import Path

import fitz
from docx import Document


@dataclass
class TextSegment:
    text: str
    page: int | None


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def load_document(path: Path) -> list[TextSegment]:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{suffix}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if suffix == ".pdf":
        return _load_pdf(path)
    if suffix == ".docx":
        return _load_docx(path)
    return _load_txt(path)


def _load_pdf(path: Path) -> list[TextSegment]:
    segments: list[TextSegment] = []
    with fitz.open(path) as doc:
        for page_index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                segments.append(TextSegment(text=text, page=page_index))
    return segments


def _load_docx(path: Path) -> list[TextSegment]:
    document = Document(path)
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    if not paragraphs:
        return []
    return [TextSegment(text="\n".join(paragraphs), page=None)]


def _load_txt(path: Path) -> list[TextSegment]:
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return []
    return [TextSegment(text=text, page=None)]
