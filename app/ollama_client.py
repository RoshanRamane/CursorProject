import httpx

from app.config import settings


class OllamaError(Exception):
    pass


class OllamaClient:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.chat_model = settings.ollama_chat_model
        self.embed_model = settings.ollama_embed_model

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except httpx.HTTPError:
            return False

    def embed_sync(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{self.base_url}/api/embed",
                json={"model": self.embed_model, "input": texts},
            )

        if response.status_code != 200:
            raise OllamaError(
                f"Embedding failed ({response.status_code}): {response.text}"
            )

        payload = response.json()
        embeddings = payload.get("embeddings")
        if not embeddings or len(embeddings) != len(texts):
            raise OllamaError("Ollama returned an unexpected embedding response.")

        return embeddings

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return self.embed_sync(texts)

    async def chat(self, system_prompt: str, user_prompt: str) -> str:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.chat_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
            )

        if response.status_code != 200:
            raise OllamaError(f"Chat failed ({response.status_code}): {response.text}")

        message = response.json().get("message", {})
        content = message.get("content", "").strip()
        if not content:
            raise OllamaError("Ollama returned an empty chat response.")
        return content


ollama_client = OllamaClient()
