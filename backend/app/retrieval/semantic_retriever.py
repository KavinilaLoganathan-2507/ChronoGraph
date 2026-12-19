import math
import re
from collections import Counter
from typing import Dict, List

from app.schemas.investigation import EvidenceItem
from app.services.document_store import DocumentStore

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does",
        "for", "from", "had", "has", "have", "he", "her", "his", "how", "in",
        "is", "it", "its", "of", "on", "or", "she", "that", "the", "their",
        "them", "they", "this", "to", "was", "were", "what", "when", "where",
        "which", "who", "whom", "with", "would",
    }
)


def _tokenize(text: str) -> List[str]:
    return [
        tok
        for tok in _TOKEN_RE.findall(text.lower())
        if len(tok) >= 2 and tok not in _STOPWORDS
    ]


class SemanticChunkRetriever:
    """Lightweight TF-IDF cosine retriever over stored document chunks for optional semantic context."""

    def __init__(self, document_store: DocumentStore) -> None:
        self._store = document_store

    def search(
        self,
        query: str,
        top_k: int = 4,
        min_score: float = 0.10,
    ) -> List[EvidenceItem]:
        """Retrieve top-k matching document chunk previews using TF-IDF cosine similarity."""
        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        docs = self._store.list_documents()
        corpus_entries: List[Dict[str, object]] = []
        df: Counter[str] = Counter()

        for summary in docs:
            record = self._store.get_document(summary.id)
            if not record or not record.chunks:
                continue
            for chunk in record.chunks:
                tokens = _tokenize(chunk.preview)
                if not tokens:
                    continue
                tf = Counter(tokens)
                for term in tf.keys():
                    df[term] += 1
                corpus_entries.append(
                    {
                        "doc_id": record.id,
                        "filename": record.filename,
                        "uploaded_at": record.uploaded_at,
                        "chunk_id": chunk.chunk_id,
                        "preview": chunk.preview,
                        "tf": tf,
                    }
                )

        if not corpus_entries:
            return []

        n_docs = len(corpus_entries)

        def idf(term: str) -> float:
            if n_docs <= 2:
                return 1.0
            return math.log((n_docs + 1) / (df[term] + 1)) + 1.0

        query_tf = Counter(query_tokens)
        query_vec = {term: count * idf(term) for term, count in query_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in query_vec.values()))
        if q_norm == 0.0:
            return []

        scored: List[tuple[float, Dict[str, object]]] = []
        for entry in corpus_entries:
            tf: Counter[str] = entry["tf"]  # type: ignore[assignment]
            doc_vec = {term: count * idf(term) for term, count in tf.items()}
            d_norm = math.sqrt(sum(v * v for v in doc_vec.values()))
            if d_norm == 0.0:
                continue
            dot = sum(query_vec[t] * doc_vec.get(t, 0.0) for t in query_vec)
            score = dot / (q_norm * d_norm)
            if score >= min_score:
                scored.append((score, entry))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results: List[EvidenceItem] = []
        for score, entry in scored[:top_k]:
            results.append(
                EvidenceItem(
                    evidence_id=str(entry["chunk_id"]),
                    kind="semantic_chunk",
                    title=f"Document chunk ({entry['filename']})",
                    source_document=str(entry["doc_id"]),
                    document_filename=str(entry["filename"]),
                    evidence_passage=str(entry["preview"]),
                    recorded_at=str(entry["uploaded_at"]),
                    confidence=round(min(max(score, 0.0), 1.0), 2),
                )
            )
        return results
