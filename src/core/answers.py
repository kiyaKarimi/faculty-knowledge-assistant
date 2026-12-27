"""Typed inputs and results shared across the answering pipeline."""
from dataclasses import dataclass, field

from faculty_assistant.storage import Chunk


@dataclass(frozen=True)
class Citation:
    chunk: Chunk
    quote: str
    display: str | None = None


@dataclass(frozen=True)
class SectionClarification:
    question: str
    revision: int
    groups: tuple[str, ...]


@dataclass(frozen=True)
class Answer:
    citations: tuple[Citation, ...] = ()
    message: str = "شواهد کافی برای پاسخ در اسناد فعال پیدا نشد."
    invalid: bool = False
    partial: bool = False
    mode: str = "extractive"
    notice: str = ""
    followup: str | None = None
    section_clarification: SectionClarification | None = None
    course: str | None = None
    synthesized: tuple[str, ...] = ()

    @property
    def action(self) -> str:
        if self.invalid:
            return "error"
        if self.followup:
            return self.followup
        if self.partial and self.citations:
            return "partial"
        return "answer" if self.citations else "abstain"

    @property
    def text(self) -> str:
        lines = list(self.synthesized) or [
            f"{citation.display or citation.quote} [{i}]" for i, citation in enumerate(self.citations, start=1)
        ]
        if not lines or self.partial or self.followup:
            lines.append(self.message)
        return "\n".join(lines)


@dataclass
class AnswerTrace:
    revision: int | None = None
    scoped_chunk_ids: list[int] = field(default_factory=list)
    verified_scope_terms: list[str] = field(default_factory=list)
    retrieval_query: str | None = None
    retrieval_pool_ids: list[int] = field(default_factory=list)
    ranked_chunks: list[tuple[Chunk, float]] = field(default_factory=list)
    structured_candidates: list[Citation] = field(default_factory=list)
    model_candidates: dict[int, Citation] = field(default_factory=dict)
    model_prompt: str | None = None
