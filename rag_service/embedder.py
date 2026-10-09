"""Paced Gemini Embedding 2 adapter. Limits are shared within one Python process."""
import logging
import math
import os
import random
import re
import threading
import time


log = logging.getLogger(__name__)
_GATE = threading.Lock()
_NEXT_CALL = 0.0

class EmbeddingError(RuntimeError):
    """Base error for embedding failures."""
    pass


class EmbeddingDependencyError(EmbeddingError):
    """An optional embedding dependency is unavailable."""
    pass


class EmbeddingConfigurationError(EmbeddingError):
    """Embedding configuration is missing or invalid."""
    pass

class EmbeddingRateLimitError(EmbeddingError):
    """Retries exhausted; successfully saved chunks can be reused."""


def _pace(interval):
    global _NEXT_CALL
    with _GATE:
        now = time.monotonic()
        delay = max(0.0, _NEXT_CALL - now)
        _NEXT_CALL = max(now, _NEXT_CALL) + interval
    if delay:
        time.sleep(delay)


def _retry_delay(exc, attempt):
    # Google's message includes e.g. 'Please retry in 16.704s'.
    match = re.search(r'retry in\s+([\d.]+)s', str(exc), re.I)
    suggested = float(match.group(1)) if match else 0.0
    return max(suggested + 1.0, min(60.0, 2 ** (attempt + 1))) + random.uniform(0, 1)

class BaseEmbedder:
    """Common interface for embedding providers."""

    model_name: str

    def embed(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            "Embedding providers must implement embed_texts()."
        )

    def _validate_texts(self, texts: list[str]) -> list[str]:
        """Validate and clean input texts."""
        if not texts:
            raise ValueError("texts list cannot be empty.")
        if not all(isinstance(t, str) for t in texts):
            raise TypeError("All texts must be strings.")
        return texts

class PacedGeminiEmbedder(BaseEmbedder):
    model_name = 'gemini-embedding-2'
    # Change this when the model or document/query formatting changes.
    index_signature = 'gemini-embedding-2-retrieval-prefix-v1'

    def __init__(self, api_key=None, requests_per_minute=50, max_retries=5):
        if not 1 <= requests_per_minute <= 100:
            raise ValueError('requests_per_minute must be between 1 and 100.')
        if not 0 <= max_retries <= 10:
            raise ValueError('max_retries must be between 0 and 10.')
        self.api_key = api_key
        self.interval = 60.0 / requests_per_minute
        self.max_retries = max_retries
        self._client = None

    def _get_client(self):
        if self._client is None:
            from google import genai
            from google.genai import types
            key = self.api_key or os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')
            if not key:
                raise EmbeddingConfigurationError('Set GEMINI_API_KEY or GOOGLE_API_KEY.')
            # This adapter owns retries, avoiding nested SDK retry loops.
            self._client = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=60000, retry_options=types.HttpRetryOptions(attempts=1)))
        return self._client

    def _embed_one(self, text):
        client = self._get_client()
        for attempt in range(self.max_retries + 1):
            _pace(self.interval)
            try:
                response = client.models.embed_content(model=self.model_name, contents=text)
            except Exception as exc:
                code = getattr(exc, 'code', None)
                if str(code) not in {'429', '500', '502', '503', '504'}:
                    raise EmbeddingError('Embedding request failed; inspect the chained exception.') from exc
                if attempt == self.max_retries:
                    error = EmbeddingRateLimitError if str(code) == '429' else EmbeddingError
                    raise error('Embedding retries exhausted. Retry later to resume indexing.') from exc
                delay = _retry_delay(exc, attempt)
                log.warning('Embedding HTTP %s; retrying in %.1f seconds', code, delay)
                time.sleep(delay)
                continue
            items = response.embeddings or []
            if len(items) != 1 or not items[0].values:
                raise EmbeddingError('Expected exactly one nonempty embedding per chunk.')
            vector = [float(value) for value in items[0].values]
            if not all(math.isfinite(value) for value in vector):
                raise EmbeddingError('Embedding contained non-finite values.')
            return vector

    def embed_texts(self, texts):
        return [self._embed_one(f'title: none | text: {text}')
                for text in self._validate_texts(texts)]

    def embed(self, text):
        if not isinstance(text, str):
            raise TypeError('Query must be a string.')
        return self._embed_one(f'task: search result | query: {text}')


def create_embedder(provider: str = "gemini", **config) -> BaseEmbedder:
    """
    Factory function to create embedder instances.
    
    Args:
        provider: Type of embedder ("gemini", "openai", "local")
        **config: Configuration options for the embedder
        
    Returns:
        BaseEmbedder instance
    """
    provider = provider.lower().strip() if provider else "gemini"
    
    if provider == "gemini":
        return PacedGeminiEmbedder(**config)
    else:
        raise ValueError(
            f"Unsupported embedder provider: {provider}. "
            f"Supported: 'gemini'"
        )
