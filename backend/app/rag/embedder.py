import logging
import hashlib
import numpy as np
from typing import List
from app.core.config import settings

logger = logging.getLogger(__name__)


def generate_embedding(text: str) -> List[float]:
    """
    Generates 1024-dimensional embedding vectors using Azure OpenAI
    (`text-embedding-3-small` with `dimensions=1024`).
    Falls back to a deterministic normalized hash-based vector generator when
    Azure credentials are absent or mock fallback is enabled.
    """
    dim = 1024
    if not text.strip():
        return [0.0] * dim

    # 1. Try Azure OpenAI Embeddings
    has_azure_auth = bool(settings.AZURE_OPENAI_ENDPOINT)
    if (
        settings.CLOUD_PROVIDER.lower() == "azure"
        and has_azure_auth
        and not settings.AZURE_MOCK_FALLBACK
    ):
        try:
            from app.ai.azure_openai_client import get_azure_openai_client

            client = get_azure_openai_client()
            response = client.embeddings.create(
                model=settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
                input=text,
                dimensions=dim,
            )
            if response.data and response.data[0].embedding:
                return list(response.data[0].embedding)
        except Exception as e:
            logger.warning(f"Azure OpenAI embedding generation failed: {e}. Falling back to deterministic embedding.")

    # 2. High-fidelity deterministic pseudo-semantic embedding for local/test execution
    return _generate_deterministic_embedding(text, dim)


def _generate_deterministic_embedding(text: str, dim: int = 1024) -> List[float]:
    """
    Produces consistent, normalized 1024-dimensional embeddings based on token hashes
    for offline development, CI pipelines, and unit tests.
    """
    vec = np.zeros(dim, dtype=np.float32)
    words = text.lower().split()
    for word in words:
        h = int(hashlib.sha256(word.encode()).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 10) & 1) else -1.0
        vec[idx] += sign

    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    else:
        vec[0] = 1.0
    return vec.tolist()
