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
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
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


class CachedEmbeddingProvider:
    """Cache document vectors by provider/model/input hash.

    The cache stores vectors and opaque hashes only. Source text and query
    text are never written to the cache; query vectors remain process-local.
    """

    def __init__(
        self,
        provider: EmbeddingProvider,
        path: Path | None = None,
        *,
        max_entries: int = 10000,
    ) -> None:
        if max_entries < 1:
            raise ValueError("embedding cache max_entries must be positive")
        self.provider = provider
        self.path = path
        self.max_entries = max_entries
        self._documents: dict[str, list[float]] = {}
        self._queries: dict[str, list[float]] = {}
        self._load()

    @property
    def model_version(self) -> str:
        return self.provider.model_version

    @property
    def dimensions(self) -> int:
        return self.provider.dimensions

    @staticmethod
    def _key(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _load(self) -> None:
        if self.path is None or not self.path.exists():
            return
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if payload.get("schema_version") != 1 or payload.get("model_version") != self.model_version:
                return
            entries = payload.get("entries")
            if not isinstance(entries, dict):
                return
            self._documents = {
                str(key): [float(value) for value in vector]
                for key, vector in list(entries.items())[-self.max_entries :]
                if isinstance(vector, list) and vector and all(isinstance(value, (int, float)) for value in vector)
            }
        except (OSError, ValueError, TypeError):
            self._documents = {}

    def _save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "model_version": self.model_version,
            "entries": dict(list(self._documents.items())[-self.max_entries :]),
        }
        temporary: str | None = None
        try:
            fd, temporary = tempfile.mkstemp(prefix=".embedding-cache-", suffix=".json", dir=self.path.parent)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, separators=(",", ":"))
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            temporary = None
        except OSError:
            # A cache is an optimization; a failed write must not fail indexing.
            pass
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        keys = [self._key(text) for text in texts]
        missing_keys: list[str] = []
        missing_texts: list[str] = []
        for key, text in zip(keys, texts):
            if key not in self._documents and key not in missing_keys:
                missing_keys.append(key)
                missing_texts.append(text)
        if missing_texts:
            vectors = self.provider.embed_documents(missing_texts)
            if len(vectors) != len(missing_keys):
                raise EmbeddingProviderError("embedding provider returned incomplete vectors")
            for key, vector in zip(missing_keys, vectors):
                self._documents[key] = [float(value) for value in vector]
            self._documents = dict(list(self._documents.items())[-self.max_entries :])
            self._save()
        return [list(self._documents[key]) for key in keys]

    def embed_query(self, text: str) -> list[float]:
        key = self._key(text)
        if key not in self._queries:
            self._queries[key] = [float(value) for value in self.provider.embed_query(text)]
        return list(self._queries[key])

    def health(self) -> dict[str, Any]:
        provider_health = self.provider.health()
        return {
            **provider_health,
            "cache": {
                "document_entries": len(self._documents),
                "query_entries": len(self._queries),
                "persistent": self.path is not None,
            },
        }


class CircuitBreakingEmbeddingProvider:
    """Stop hammering a failing embedding endpoint and recover after cooldown."""

    def __init__(self, provider: EmbeddingProvider, *, failure_threshold: int = 3, cooldown_seconds: float = 30.0) -> None:
        if failure_threshold < 1 or cooldown_seconds <= 0:
            raise ValueError("embedding circuit configuration is invalid")
        self.provider = provider
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._lock = threading.Lock()
        self._consecutive_failures = 0
        self._open_until = 0.0

    @property
    def model_version(self) -> str:
        return self.provider.model_version

    @property
    def dimensions(self) -> int:
        return self.provider.dimensions

    def _call(self, method: str, value: Any) -> Any:
        now = time.monotonic()
        with self._lock:
            if now < self._open_until:
                raise EmbeddingProviderError("embedding provider circuit is open")
            if self._open_until:
                self._open_until = 0.0
        try:
            result = getattr(self.provider, method)(value)
        except EmbeddingProviderError:
            with self._lock:
                self._consecutive_failures += 1
                if self._consecutive_failures >= self.failure_threshold:
                    self._open_until = time.monotonic() + self.cooldown_seconds
            raise
        except Exception as error:
            with self._lock:
                self._consecutive_failures += 1
                if self._consecutive_failures >= self.failure_threshold:
                    self._open_until = time.monotonic() + self.cooldown_seconds
            raise EmbeddingProviderError("embedding provider request failed") from error
        with self._lock:
            self._consecutive_failures = 0
            self._open_until = 0.0
        return result

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._call("embed_documents", texts)

    def embed_query(self, text: str) -> list[float]:
        return self._call("embed_query", text)

    def health(self) -> dict[str, Any]:
        with self._lock:
            open_state = time.monotonic() < self._open_until
            failures = self._consecutive_failures
        return {
            **self.provider.health(),
            "ready": not open_state,
            "circuit": {
                "open": open_state,
                "consecutive_failures": failures,
                "failure_threshold": self.failure_threshold,
                "cooldown_seconds": self.cooldown_seconds,
            },
        }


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
    def from_environment(cls, *, role: str = "query") -> "OpenAICompatibleEmbeddingProvider":
        if role not in {"query", "index"}:
            raise ValueError("embedding role must be query or index")
        endpoint = os.environ.get("KNOWLEDGE_EMBEDDING_ENDPOINT", "").strip()
        role_key_name = (
            "KNOWLEDGE_EMBEDDING_QUERY_API_KEY"
            if role == "query"
            else "KNOWLEDGE_EMBEDDING_INDEX_API_KEY"
        )
        configured_role_key = os.environ.get(role_key_name, "").strip()
        other_role_key_name = (
            "KNOWLEDGE_EMBEDDING_INDEX_API_KEY"
            if role == "query"
            else "KNOWLEDGE_EMBEDDING_QUERY_API_KEY"
        )
        if not configured_role_key and os.environ.get(other_role_key_name, "").strip():
            raise ValueError(f"{role} embedding key is required; the other role key cannot be reused")
        if not configured_role_key and os.environ.get("KNOWLEDGE_EMBEDDING_API_KEY", "").strip():
            raise ValueError(f"{role} embedding key is required; the legacy embedding key is not supported")
        api_key = configured_role_key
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


def configured_embedding_provider(*, role: str = "query") -> EmbeddingProvider:
    """Resolve the provider without ever accepting credentials from source data."""

    if role not in {"query", "index"}:
        raise ValueError("embedding role must be query or index")

    configured = [
        os.environ.get(name, "").strip()
        for name in (
            "KNOWLEDGE_EMBEDDING_ENDPOINT",
            "KNOWLEDGE_EMBEDDING_QUERY_API_KEY",
            "KNOWLEDGE_EMBEDDING_INDEX_API_KEY",
            "KNOWLEDGE_EMBEDDING_API_KEY",
            "KNOWLEDGE_EMBEDDING_MODEL",
        )
    ]
    provider: EmbeddingProvider
    if any(configured):
        provider = OpenAICompatibleEmbeddingProvider.from_environment(role=role)
    else:
        provider = DeterministicEmbeddingProvider()
    return CircuitBreakingEmbeddingProvider(
        provider,
        failure_threshold=int(os.environ.get("KNOWLEDGE_EMBEDDING_CIRCUIT_FAILURE_THRESHOLD", "3")),
        cooldown_seconds=float(os.environ.get("KNOWLEDGE_EMBEDDING_CIRCUIT_COOLDOWN_SECONDS", "30")),
    )
