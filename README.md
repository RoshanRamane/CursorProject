# CursorProject — Local Vector RAG with Ollama

A local **Retrieval-Augmented Generation (RAG)** API that ingests PDF, DOCX, and TXT files, stores embeddings in **ChromaDB**, and answers questions using **Ollama** — no cloud API keys required.

## Architecture

```text
Upload (PDF/DOCX/TXT)
    → Extract text → Chunk → Embed (Ollama)
    → Store in ChromaDB (vectors + metadata)

User question
    → Embed query → Retrieve top-k chunks
    → Prompt local LLM (Ollama) with context + citations
```

## Prerequisites

1. **[Ollama](https://ollama.com)** installed and running
2. **Python 3.11+**

Pull the required models:

```powershell
ollama pull nomic-embed-text
ollama pull llama3.2:3b
```

Use a larger chat model if you have more RAM (e.g. `ollama pull qwen2.5:7b` and set `OLLAMA_CHAT_MODEL=qwen2.5:7b` in `.env`).

## Quick start

```powershell
cd c:\Workspace\CursorProject

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Optional: copy and edit environment variables
copy .env.example .env

# Start the API
python run.py
```

**Web UI:** **http://localhost:8000**  
API docs: **http://localhost:8000/docs**

## Web UI

Open **http://localhost:8000** in your browser:

- **Upload** PDF, DOCX, or TXT via drag-and-drop or click
- **Chat** with your indexed documents
- View **source citations** under each answer
- **Manage** indexed documents from the sidebar

## API usage

### Health check

```powershell
curl http://localhost:8000/health
```

### Ingest a document

```powershell
curl -X POST "http://localhost:8000/api/ingest" `
  -F "file=@C:\path\to\document.pdf"
```

### Ask a question

```powershell
curl -X POST "http://localhost:8000/api/chat" `
  -H "Content-Type: application/json" `
  -d "{\"query\": \"What is this document about?\"}"
```

### List indexed documents

```powershell
curl http://localhost:8000/api/documents
```

### Delete a document

```powershell
curl -X DELETE "http://localhost:8000/api/documents/{document_id}"
```

## Configuration

Copy `.env.example` to `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_CHAT_MODEL` | `llama3.2:3b` | LLM for answers |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `CHUNK_SIZE` | `800` | Characters per chunk |
| `CHUNK_OVERLAP` | `100` | Overlap between chunks |
| `TOP_K` | `5` | Chunks retrieved per query |

## Project structure

```text
app/
  main.py              # FastAPI app
  config.py            # Settings
  ollama_client.py     # Ollama chat + embed
  rag.py               # RAG prompt + answer
  ingestion/
    loaders.py         # PDF / DOCX / TXT parsing
    chunker.py         # Text chunking
    indexer.py         # Ingest pipeline
  retrieval/
    vector_store.py    # ChromaDB + Ollama embeddings
  routes/
    ingest.py          # Upload & document management
    chat.py            # Q&A endpoint
data/
  uploads/             # Stored uploaded files
  chroma/              # ChromaDB persistence
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Ollama unreachable` | Run `ollama serve` or start the Ollama desktop app |
| `Embedding failed` | Run `ollama pull nomic-embed-text` |
| `Chat failed` | Run `ollama pull llama3.2:3b` (or your configured chat model) |
| Empty PDF text | Scanned PDFs need OCR (not included in v1) |
| Slow on CPU | Use a smaller model (`llama3.2:3b`) or fewer chunks (`TOP_K=3`) |

## License

MIT
