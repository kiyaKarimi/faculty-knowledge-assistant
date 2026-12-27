"""CPU lexical rankers and their rank fusion, with Persian normalization and score inspection."""
from collections import Counter
import math
import re
import unicodedata

from .config import Settings, load_settings
from .interfaces import Retriever
from .storage import Chunk
from .text import VARIANTS

LEXICAL_METHODS = ("bm25", "char3", "fusion")
FUSION_DEPTH = 30
FUSION_OFFSET = 60
STOP_WORDS = set("از به و در برای با را که این آن است چیست چه چند چقدر کدام کی کجاست شود باید می آیا هست روز زمان".split())


def tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text).translate(VARIANTS)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.replace("\u200c", " ").replace("ـ", "").casefold()
    return [word for word in re.findall(r"[^\W_]+", text) if word not in STOP_WORDS]


def grams(words: list[str]) -> Counter:
    return Counter(f"^{word}$"[i:i + 3] for word in words for i in range(len(word)))


def cosine(a: Counter, b: Counter) -> float:
    denominator = math.sqrt(sum(x * x for x in a.values()) * sum(x * x for x in b.values()))
    return 0.0 if not denominator else sum(x * b[w] for w, x in a.items()) / denominator


def fuse(rankings: list[list[tuple[Chunk, float]]], limit: int) -> list[tuple[Chunk, float]]:
    """Reciprocal rank fusion: words find exact terms, trigrams recover spelling variants."""
    scores, found = Counter(), {}
    for ranking in rankings:
        for position, (chunk, _) in enumerate(ranking, 1):
            scores[chunk.id] += 1 / (FUSION_OFFSET + position)
            found[chunk.id] = chunk
    return sorted(((found[i], score) for i, score in scores.items()), key=lambda hit: (-hit[1], hit[0].id))[:limit]


def rank(question: str, chunks: list[Chunk], method: str, limit: int | None = None,
         *, settings: Settings | None = None) -> list[tuple[Chunk, float]]:
    settings = settings or load_settings()
    limit = settings.retrieval_limit if limit is None else limit
    if method not in LEXICAL_METHODS:
        raise ValueError("روش بازیابی نامعتبر است.")
    if method == "fusion":
        return fuse([rank(question, chunks, name, FUSION_DEPTH, settings=settings) for name in ("bm25", "char3")], limit)
    query = set(tokens(question))
    if not query or not chunks:
        return []
    docs = [Counter(tokens(chunk.text)) for chunk in chunks]
    df = Counter(term for doc in docs for term in doc)
    avg_len = max(sum(doc.total() for doc in docs) / len(docs), 1)
    query_grams = grams(sorted(query))
    ranked = []
    for chunk, doc in zip(chunks, docs):
        if method == "bm25":
            scale = settings.bm25_k1 * (1 - settings.bm25_b + settings.bm25_b * doc.total() / avg_len)
            score = sum(math.log1p((len(docs) - df[w] + 0.5) / (df[w] + 0.5))
                        * doc[w] * (settings.bm25_k1 + 1) / (doc[w] + scale) for w in query & doc.keys())
        else:
            score = cosine(query_grams, grams(list(doc.elements())))
        if score > 0:
            ranked.append((chunk, score))
    return sorted(ranked, key=lambda hit: (-hit[1], hit[0].id))[:limit]


def lexical_retriever(method: str, settings: Settings) -> Retriever:
    def retrieve(question: str, chunks: list[Chunk], limit: int) -> list[tuple[Chunk, float]]:
        return rank(question, chunks, method, limit, settings=settings)

    return retrieve
