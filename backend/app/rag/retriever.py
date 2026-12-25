import logging
import re
import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.user import User, RoleEnum
from app.models.profile import Student
from app.models.rag import Document, DocumentChunk
from app.rag.embedder import generate_embedding
from app.rag.guardrails import sanitize_retrieved_chunk

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the", "is", "are", "was", "were", "what", "how", "why", "who", "when", "where",
    "for", "and", "with", "that", "this", "from", "have", "has", "can", "will", "about",
    "tell", "show", "give", "my", "me", "in", "on", "of", "to", "a", "an", "or",
}


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    if not v1 or not v2:
        return 0.0
    a = np.array(v1, dtype=np.float32)
    b = np.array(v2, dtype=np.float32)
    if a.shape != b.shape:
        return 0.0
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def _keyword_overlap_score(query: str, text: str) -> float:
    """Computes lexical overlap score (0.0 to 1.0) so exact course codes and policy terms rank accurately."""
    q_tokens = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 1 and w not in _STOPWORDS}
    if not q_tokens:
        return 0.0
    t_tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
    matches = q_tokens.intersection(t_tokens)
    return len(matches) / len(q_tokens)


def search_documents(
    db: Session,
    query: str,
    user: Optional[User] = None,
    department_id: Optional[int] = None,
    semester: Optional[int] = None,
    top_k: int = 4,
) -> List[Dict[str, Any]]:
    """
    Hybrid retrieval (semantic cosine similarity + lexical keyword boost) over academic chunks.
    Enforces authorization boundaries so students only see documents for their department/semester.
    """
    if not query.strip():
        return []

    query_vec = generate_embedding(query)

    # Resolve authorization filters for students
    allowed_dept_id = department_id
    allowed_semester = semester
    if user and user.role == RoleEnum.STUDENT:
        student = db.query(Student).filter(Student.user_id == user.id).first()
        if student:
            allowed_dept_id = student.department_id
            allowed_semester = student.current_semester

    # Build base query
    q = db.query(DocumentChunk, Document).join(Document, DocumentChunk.document_id == Document.id)
    if allowed_dept_id:
        q = q.filter((Document.department_id == allowed_dept_id) | (Document.department_id == None))
    if allowed_semester:
        q = q.filter((Document.semester == allowed_semester) | (Document.semester == None))

    records = q.all()
    if not records:
        return []

    # Score chunks using hybrid semantic + keyword scoring
    scored_results = []
    for chunk, doc in records:
        chunk_embedding = chunk.embedding
        vec_sim = max(0.0, cosine_similarity(query_vec, chunk_embedding)) if chunk_embedding else 0.0
        kw_sim = _keyword_overlap_score(query, f"{doc.title} {chunk.content}")
        hybrid_score = (0.65 * vec_sim) + (0.35 * kw_sim)
        clean_content = sanitize_retrieved_chunk(chunk.content)
        scored_results.append({
            "chunk_id": chunk.id,
            "document_id": doc.id,
            "document_title": doc.title,
            "page_number": chunk.page_number,
            "content": clean_content,
            "score": round(hybrid_score, 4),
        })

    scored_results.sort(key=lambda x: x["score"], reverse=True)
    return scored_results[:top_k]
