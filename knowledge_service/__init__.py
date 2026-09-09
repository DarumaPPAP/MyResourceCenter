"""MyResourceCenter Knowledge/RAG retrieval boundary.

The package deliberately depends on the repository's existing Evidence and
lexical search builders.  Dense/vector backends can be added behind the
adapter without changing the public contract.
"""

from .contracts import (
    ERROR_CODES,
    KNOWLEDGE_STATUSES,
    KnowledgeIdentity,
    KnowledgeSearchRequest,
)
from .embeddings import (
    CachedEmbeddingProvider,
    CircuitBreakingEmbeddingProvider,
    DeterministicEmbeddingProvider,
    EmbeddingProvider,
    OpenAICompatibleEmbeddingProvider,
)
from .dense import QdrantDenseConfig, QdrantDenseIndex
from .ingestion import GoogleDriveRestClient, JsonRuntimeStore, KnowledgeSyncEngine, load_runtime_chunks_from_state
from .index import KnowledgeIndexAdapter
from .service import KnowledgeService

__all__ = [
    "ERROR_CODES",
    "KNOWLEDGE_STATUSES",
    "KnowledgeIdentity",
    "EmbeddingProvider",
    "CachedEmbeddingProvider",
    "CircuitBreakingEmbeddingProvider",
    "DeterministicEmbeddingProvider",
    "OpenAICompatibleEmbeddingProvider",
    "QdrantDenseConfig",
    "QdrantDenseIndex",
    "GoogleDriveRestClient",
    "JsonRuntimeStore",
    "KnowledgeSyncEngine",
    "load_runtime_chunks_from_state",
    "KnowledgeIndexAdapter",
    "KnowledgeSearchRequest",
    "KnowledgeService",
]
