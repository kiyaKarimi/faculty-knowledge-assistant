"""Combine Persian BM25 with multilingual E5 vectors from an embeddings endpoint."""
from functools import lru_cache
import json
import math
from urllib import error, request

from .config import ModelSettings, Settings, load_embedding_settings
from .interfaces import Retriever
from .retrieval import rank
from .storage import Chunk

BATCH_SIZE = 24
# Emphasize leading results when fusing the app's short candidate lists.
RRF_OFFSET = 5


def fetch_vectors(config: ModelSettings, texts: tuple[str, ...], timeout: int) -> tuple[tuple[float, ...], ...]:
    headers = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    payload = json.dumps({"model": config.model, "input": texts}).encode()
    req = request.Request(config.base_url.rstrip("/") + "/embeddings", data=payload, headers=headers)
    try:
        with request.urlopen(req, timeout=timeout) as response:
            rows = sorted(json.load(response)["data"], key=lambda row: row["index"])
        if [row["index"] for row in rows] != list(range(len(texts))):
            raise ValueError("Incorrect embeddings count or indices")
        vectors = tuple(normalize_vector(row["embedding"]) for row in rows)
        if len({len(v) for v in vectors}) != 1:
            raise ValueError("Inconsistent vector dimensions")
        return vectors
    except (error.URLError, TimeoutError, ValueError, TypeError, KeyError) as exc:
        raise RuntimeError("مدل بردارساز پاسخ معتبر نداد. تنظیمات سرور را بررسی کنید.") from exc


def normalize_vector(values: list[float]) -> tuple[float, ...]:
    length = math.hypot(*values)
    if not math.isfinite(length) or length == 0:
        raise ValueError("Invalid embedding")
    return tuple(value / length for value in values)


@lru_cache(maxsize=256)
def document_vectors(config: ModelSettings, texts: tuple[str, ...], timeout: int):
    return fetch_vectors(config, tuple("passage: " + text for text in texts), timeout)


def hybrid_retriever(settings: Settings) -> Retriever:
    config = load_embedding_settings()
    if config is None:
        raise ValueError("برای بازیابی ترکیبی نشانی و نام مدل بردارساز را تنظیم کنید.")

    def retrieve(question: str, chunks: list[Chunk], limit: int):
        if not chunks or not question.strip():
            return []
        query, = fetch_vectors(config, ("query: " + question,), settings.llm_timeout)
        texts = tuple(dict.fromkeys(chunk.text for chunk in chunks))
        vectors = {}
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start:start + BATCH_SIZE]
            vectors.update(zip(batch, document_vectors(config, batch, settings.llm_timeout)))
        if any(len(vector) != len(query) for vector in vectors.values()):
            raise RuntimeError("ابعاد بردار سند و پرسش با هم سازگار نیست.")
        scores = {
            chunk.id: sum(a * b for a, b in zip(query, vectors[chunk.text]))
            for chunk in chunks
        }
        semantic = sorted(chunks, key=lambda chunk: (-scores[chunk.id], chunk.id))
        lexical = [chunk for chunk, _ in rank(question, chunks, "bm25", limit * 3, settings=settings)]
        fused = {}
        for ranking in (semantic[:limit * 3], lexical):
            for position, chunk in enumerate(ranking, start=1):
                fused[chunk] = fused.get(chunk, 0) + 1 / (RRF_OFFSET + position)
        return sorted(fused.items(), key=lambda hit: (-hit[1], hit[0].id))[:limit]

    return retrieve
