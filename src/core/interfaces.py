"""Small contracts shared by the pipeline and offline test doubles."""
from collections.abc import Sequence
from typing import Protocol, TYPE_CHECKING

if TYPE_CHECKING:
    from faculty_assistant.storage import Chunk


class Retriever(Protocol):
    def __call__(self, question: str, chunks: list["Chunk"], limit: int,
                 /) -> list[tuple["Chunk", float]]: ...


class Embedder(Protocol):
    def embed_queries(self, texts: Sequence[str], /) -> Sequence[Sequence[float]]: ...
    def embed_passages(self, texts: Sequence[str], /) -> Sequence[Sequence[float]]: ...


class Reranker(Protocol):
    def __call__(self, question: str, chunks: list["Chunk"], limit: int,
                 /) -> list[tuple["Chunk", float]]: ...


class LLM(Protocol):
    def __call__(self, prompt: str, /) -> str: ...
