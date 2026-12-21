"""Text chunking + OpenAI embeddings for the RAG document pipeline."""
import re

from openai import OpenAI, OpenAIError

from app.core.config import settings

# A long manual exceeds OpenAI's per-request token limit if sent all at once.
EMBEDDING_BATCH_SIZE = 100

_client: OpenAI | None = None


def get_openai_client() -> OpenAI:
    global _client
    if not settings.OPENAI_API_KEY:
        raise OpenAIError("OPENAI_API_KEY is not set")
    if _client is None:
        _client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


def chunk_text(text: str, max_chars: int = 1800, overlap: int = 200) -> list[str]:
    """Simple paragraph-aware sliding-window chunker suitable for manuals and standards."""
    text = re.sub(r"\s+\n", "\n", text).strip()
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}" if current else para
        else:
            if current:
                chunks.append(current)
            if len(para) > max_chars:
                for i in range(0, len(para), max_chars - overlap):
                    chunks.append(para[i : i + max_chars])
                current = ""
            else:
                current = para
    if current:
        chunks.append(current)
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    client = get_openai_client()
    embeddings: list[list[float]] = []
    for i in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        response = client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL, input=texts[i : i + EMBEDDING_BATCH_SIZE]
        )
        embeddings.extend(d.embedding for d in response.data)
    return embeddings


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]
