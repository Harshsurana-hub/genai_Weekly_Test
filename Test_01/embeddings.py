from typing import List
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

import config


class GeminiEmbeddingFunction(EmbeddingFunction):
    """ChromaDB-compatible embedding function using Google GenAI."""

    def __init__(self, api_key: str, model: str = "gemini-embedding-001"):
        from google import genai

        if not api_key:
            raise ValueError("GEMINI_API_KEY is required when EMBEDDING_PROVIDER=gemini.")
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def __call__(self, input: Documents) -> Embeddings:
        response = self._client.models.embed_content(
            model=self._model,
            contents=list(input),
        )
        return [emb.values for emb in response.embeddings]


class OpenAIEmbeddingFunction(EmbeddingFunction):
    """ChromaDB-compatible embedding function using OpenAI."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        from openai import OpenAI

        if not api_key:
            raise ValueError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai.")
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def __call__(self, input: Documents) -> Embeddings:
        response = self._client.embeddings.create(
            model=self._model,
            input=list(input),
        )
        return [item.embedding for item in response.data]


def get_embedding_function() -> EmbeddingFunction:
    """Return the configured ChromaDB embedding function."""
    provider = config.EMBEDDING_PROVIDER
    if provider == "local":
        return DefaultEmbeddingFunction()
    if provider == "gemini":
        return GeminiEmbeddingFunction(api_key=config.GEMINI_API_KEY)
    if provider == "openai":
        return OpenAIEmbeddingFunction(api_key=config.OPENAI_API_KEY)
    raise ValueError(f"Unsupported EMBEDDING_PROVIDER: {provider!r}")
