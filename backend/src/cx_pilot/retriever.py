import json
import math
from pathlib import Path
from rank_bm25 import BM25Okapi
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from cx_pilot.schemas import Citation


def _tokenize(text: str) -> list[str]:
    return [tok.strip(".,!?:;()[]{}\"'").lower() for tok in text.split() if len(tok) > 1]


def _embed_stub(text: str, dim: int = 32) -> list[float]:
    vec = [0.0] * dim
    for tok in _tokenize(text):
        idx = abs(hash(tok)) % dim
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class HybridKBRetriever:
    def __init__(self, kb_path: Path) -> None:
        self.docs: list[dict] = json.loads(kb_path.read_text(encoding="utf-8"))
        tokenized_corpus = [_tokenize(f"{d['title']} {d['body']}") for d in self.docs]
        self.bm25 = BM25Okapi(tokenized_corpus)

        self.qdrant = QdrantClient(":memory:")
        self.collection = "cx_kb"
        dim = 32
        self.qdrant.create_collection(
            collection_name=self.collection,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )
        points = [
            PointStruct(
                id=i + 1,
                vector=_embed_stub(f"{d['title']} {d['body']}", dim=dim),
                payload=d,
            )
            for i, d in enumerate(self.docs)
        ]
        self.qdrant.upsert(collection_name=self.collection, points=points)

    def search(self, query: str, top_k: int = 3) -> list[Citation]:
        if not self.docs:
            return []

        bm25_scores = self.bm25.get_scores(_tokenize(query))
        max_bm25 = max(bm25_scores) if len(bm25_scores) and max(bm25_scores) > 0 else 1.0

        dense_hits = self.qdrant.query_points(
            collection_name=self.collection,
            query=_embed_stub(query, dim=32),
            limit=len(self.docs),
        ).points
        dense_map = {int(pt.id) - 1: float(pt.score) for pt in dense_hits}

        combined_scored: list[tuple[float, int]] = []
        for idx in range(len(self.docs)):
            b_norm = float(bm25_scores[idx]) / max_bm25
            d_norm = max(0.0, dense_map.get(idx, 0.0))
            hybrid_score = round(0.55 * b_norm + 0.45 * d_norm, 4)
            combined_scored.append((hybrid_score, idx))

        combined_scored.sort(key=lambda x: x[0], reverse=True)
        citations: list[Citation] = []
        for score, idx in combined_scored[:top_k]:
            doc = self.docs[idx]
            citations.append(
                Citation(
                    doc_id=doc["doc_id"],
                    title=doc["title"],
                    snippet=doc["body"][:220],
                    score=score,
                )
            )
        return citations
