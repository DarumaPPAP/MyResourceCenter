from __future__ import annotations

"""Provider-neutral embedding adapters for the Knowledge index.

The deterministic provider is intentionally useful for local tests and
reproducible evaluation only. Production deployments should configure an
OpenAI-compatible provider through environment variables or replace the
adapter with the organization's approved provider.
"""

import hashlib
import json
import math
import os
import re
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol, Sequence


class EmbeddingProviderError(RuntimeError):
    """Safe provider error that never contains credentials or source text."""


class EmbeddingProvider(Protocol):
    model_version: str
    dimensions: int

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        ...

    def embed_query(self, text: str) -> list[float]:
        ...

    def health(self) -> dict[str, Any]:
        ...


def _unit_vector(values: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in values))
    if norm <= 0:
        return values
    return [value / norm for value in values]


def _features(text: str) -> tuple[str, ...]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    tokens = re.findall(r"[A-Za-z0-9_+#.-]+|[\u3040-\u30ff\u3400-\u9fff]+", normalized)
    features = list(tokens)
    for token in tokens:
        if len(token) >= 3:
            features.extend(token[index : index + 3] for index in range(len(token) - 2))
    return tuple(features)


class DeterministicEmbeddingProvider:
    """Small, reproducible embedding used for local/staging contract tests."""

    model_version = "deterministic-hash-v1"

    def __init__(self, dimensions: int = 96) -> None:
        if dimensions < 8:
            raise ValueError("dimensions must be at least 8")
        self.dimensions = dimensions

    def _embed(self, text: str) -> list[float]:
        values = [0.0] * self.dimensions
        features = _features(text)
        if not features:
            return values
        for feature in features:
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=16).digest()
            position = int.from_bytes(digest[:8], "big") % self.dimensions
            sign = 1.0 if digest[8] & 1 else -1.0
            magnitude = 1.0 + (digest[9] / 255.0)
            values[position] += sign * magnitude
        return _unit_vector(values)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def health(self) -> dict[str, Any]:
        return {
            "ready": True,
            "provider": "deterministic",
            "model_version": self.model_version,
            "dimensions": self.dimensions,
        }


@dataclass(frozen=True)
class OpenAICompatibleEmbeddingConfig:
    endpoint: str
    api_key: str
    model: str
    dimensions: int | None = None
    timeout_seconds: float = 15.0
    max_retries: int = 2


class OpenAICompatibleEmbeddingProvider:
    """HTTP adapter for providers accepting the standard embeddings payload."""

    def __init__(self, config: OpenAICompatibleEmbeddingConfig) -> None:
        if not config.endpoint.startswith(("http://", "https://")):
            raise ValueError("embedding endpoint must use HTTP or HTTPS")
        if not config.api_key:
            raise ValueError("embedding api key is required")
        if not config.model:
            raise ValueError("embedding model is required")
        if config.timeout_seconds <= 0:
            raise ValueError("embedding timeout must be positive")
        self.config = config
        self.model_version = config.model
        self.dimensions = config.dimensions or 0

    @classmethod
    def from_environment(cls) -> "OpenAICompatibleEmbeddingProvider":
        endpoint = os.environ.get("KNOWLEDGE_EMBEDDING_ENDPOINT", "").strip()
        api_key = os.environ.get("KNOWLEDGE_EMBEDDING_API_KEY", "").strip()
        model = os.environ.get("KNOWLEDGE_EMBEDDING_MODEL", "").strip()
        raw_dimensions = os.environ.get("KNOWLEDGE_EMBEDDING_DIMENSIONS", "").strip()
        dimensions = int(raw_dimensions) if raw_dimensions else None
        return cls(
            OpenAICompatibleEmbeddingConfig(
                endpoint=endpoint,
                api_key=api_key,
                model=model,
                dimensions=dimensions,
            )
        )

    def _request(self, inputs: Sequence[str]) -> list[list[float]]:
        body: dict[str, Any] = {"model": self.config.model, "input": list(inputs)}
        if self.config.dimensions is not None:
            body["dimensions"] = self.config.dimensions
        request = urllib.request.Request(
            self.config.endpoint,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                data = payload.get("data") if isinstance(payload, dict) else None
                if not isinstance(data, list) or len(data) != len(inputs):
                    raise EmbeddingProviderError("embedding provider returned an invalid data shape")
                vectors: list[list[float]] = []
                for item in sorted(data, key=lambda value: int(value.get("index", 0)) if isinstance(value, dict) else 0):
                    vector = item.get("embedding") if isinstance(item, dict) else None
                    if not isinstance(vector, list) or not vector or not all(isinstance(value, (int, float)) for value in vector):
                        raise EmbeddingProviderError("embedding provider returned an invalid vector")
                    vectors.append([float(value) for value in vector])
                if not vectors or len(vectors) != len(inputs):
                    raise EmbeddingProviderError("embedding provider returned incomplete vectors")
                dimensions = len(vectors[0])
                if any(len(vector) != dimensions for vector in vectors):
                    raise EmbeddingProviderError("embedding provider returned inconsistent dimensions")
                self.dimensions = dimensions
                return vectors
            except EmbeddingProviderError:
                raise
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
                last_error = error
                if attempt >= self.config.max_retries:
                    break
        raise EmbeddingProviderError("embedding provider request failed") from last_error

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._request(texts)

    def embed_query(self, text: str) -> list[float]:
        vectors = self._request([text])
        return vectors[0]

    def health(self) -> dict[str, Any]:
        return {
            "ready": bool(self.config.endpoint and self.config.api_key),
            "provider": "openai-compatible",
            "model_version": self.model_version,
            "dimensions": self.dimensions or None,
        }


def configured_embedding_provider() -> EmbeddingProvider:
    """Resolve the provider without ever accepting credentials from source data."""

    configured = [
        os.environ.get(name, "").strip()
        for name in (
            "KNOWLEDGE_EMBEDDING_ENDPOINT",
            "KNOWLEDGE_EMBEDDING_API_KEY",
            "KNOWLEDGE_EMBEDDING_MODEL",
        )
    ]
    if any(configured):
        return OpenAICompatibleEmbeddingProvider.from_environment()
    return DeterministicEmbeddingProvider()
