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
    DeterministicEmbeddingProvider,
    EmbeddingProvider,
    OpenAICompatibleEmbeddingProvider,
)
from .ingestion import GoogleDriveRestClient, JsonRuntimeStore, KnowledgeSyncEngine
from .index import KnowledgeIndexAdapter
from .service import KnowledgeService

__all__ = [
    "ERROR_CODES",
    "KNOWLEDGE_STATUSES",
    "KnowledgeIdentity",
    "EmbeddingProvider",
    "DeterministicEmbeddingProvider",
    "OpenAICompatibleEmbeddingProvider",
    "GoogleDriveRestClient",
    "JsonRuntimeStore",
    "KnowledgeSyncEngine",
    "KnowledgeIndexAdapter",
    "KnowledgeSearchRequest",
    "KnowledgeService",
]
