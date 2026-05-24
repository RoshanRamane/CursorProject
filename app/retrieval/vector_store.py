from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from app.config import settings
from app.ollama_client import OllamaClient, ollama_client


class OllamaEmbeddingFunction(EmbeddingFunction):
    def __init__(self, client: OllamaClient) -> None:
        self._client = client

    def __call__(self, input: Documents) -> Embeddings:
        return self._client.embed_sync(list(input))


class VectorStore:
    def __init__(self) -> None:
        settings.chroma_path_resolved.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(settings.chroma_path_resolved))
        self._collection = self._client.get_or_create_collection(
            name=settings.chroma_collection,
            embedding_function=OllamaEmbeddingFunction(ollama_client),
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def collection(self):
        return self._collection

    def add_document_chunks(
        self,
        document_id: str,
        filename: str,
        chunks: list[dict],
    ) -> int:
        if not chunks:
            return 0

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, Any]] = []

        for chunk in chunks:
            ids.append(f"{document_id}:{chunk['chunk_index']}")
            documents.append(chunk["text"])
            metadatas.append(
                {
                    "document_id": document_id,
                    "filename": filename,
                    "page": chunk["page"] if chunk["page"] is not None else -1,
                    "chunk_index": chunk["chunk_index"],
                }
            )

        self._collection.add(ids=ids, documents=documents, metadatas=metadatas)
        return len(chunks)

    def delete_document(self, document_id: str) -> int:
        existing = self._collection.get(where={"document_id": document_id})
        ids = existing.get("ids") or []
        if ids:
            self._collection.delete(ids=ids)
        return len(ids)

    def query(self, query_text: str, top_k: int) -> list[dict]:
        result = self._collection.query(query_texts=[query_text], n_results=top_k)

        hits: list[dict] = []
        ids = (result.get("ids") or [[]])[0]
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]

        for idx, doc_id in enumerate(ids):
            metadata = metadatas[idx] if idx < len(metadatas) else {}
            distance = distances[idx] if idx < len(distances) else 1.0
            # Chroma cosine distance: lower is more similar; convert to simple score
            score = round(max(0.0, 1.0 - distance), 4)
            page_value = metadata.get("page", -1)
            hits.append(
                {
                    "id": doc_id,
                    "text": documents[idx] if idx < len(documents) else "",
                    "document_id": metadata.get("document_id", ""),
                    "filename": metadata.get("filename", ""),
                    "page": None if page_value == -1 else int(page_value),
                    "chunk_index": int(metadata.get("chunk_index", 0)),
                    "score": score,
                }
            )

        return hits

    def list_documents(self) -> list[dict]:
        data = self._collection.get()
        counts: dict[str, dict] = {}

        for metadata in data.get("metadatas") or []:
            if not metadata:
                continue
            doc_id = metadata.get("document_id")
            if not doc_id:
                continue
            entry = counts.setdefault(
                doc_id,
                {
                    "document_id": doc_id,
                    "filename": metadata.get("filename", "unknown"),
                    "chunk_count": 0,
                },
            )
            entry["chunk_count"] += 1

        return sorted(counts.values(), key=lambda item: item["filename"].lower())

    def document_count(self) -> int:
        return len(self.list_documents())


vector_store = VectorStore()
