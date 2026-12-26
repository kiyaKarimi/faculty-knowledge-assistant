"""Load repository settings and local environment overrides."""
from dataclasses import dataclass, fields
import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values
import yaml

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    database_path: str
    database_timeout: int
    retrieval_method: str
    retrieval_limit: int
    bm25_k1: float
    bm25_b: float
    max_question_chars: int
    max_source_chars: int
    max_file_mib: int
    max_pdf_pages: int
    max_document_chars: int
    chunk_words: int
    chunk_overlap_words: int
    extract_min_overlap: int
    extract_min_coverage: float
    extract_max_citations: int
    llm_timeout: int
    llm_max_tokens: int
    llm_max_citations: int
    llm_excerpts_per_chunk: int
    llm_max_excerpt_chars: int
    llm_min_excerpt_chars: int


@dataclass(frozen=True)
class ModelSettings:
    base_url: str
    model: str
    api_key: str | None


def load_settings() -> Settings:
    path = Path(os.getenv("FACULTY_CONFIG", ROOT / "configs/default.yaml"))
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    expected = {field.name: field.type for field in fields(Settings)}
    if not isinstance(values, dict) or values.keys() != expected.keys():
        raise ValueError(f"{path}: expected exactly the fields in configs/default.yaml.")
    for key, kind in expected.items():
        value = values[key]
        if kind is float:
            valid = type(value) in (int, float)
        else:
            valid = type(value) is kind
        if not valid or (kind in (int, float) and value <= 0):
            raise ValueError(f"{path}: invalid value for {key}.")
    if values["chunk_overlap_words"] >= values["chunk_words"]:
        raise ValueError(f"{path}: chunk overlap must be shorter than a chunk.")
    if not 0 < values["bm25_b"] <= 1 or not 0 < values["extract_min_coverage"] <= 1:
        raise ValueError(f"{path}: ratios must be between zero and one.")
    if values["retrieval_method"] not in {"bm25", "char3", "hybrid"}:
        raise ValueError(f"{path}: unknown retrieval method.")
    if values["llm_min_excerpt_chars"] > values["llm_max_excerpt_chars"]:
        raise ValueError(f"{path}: invalid excerpt length limits.")
    return Settings(**values)


def local_environment() -> dict[str, str | None]:
    return {**dotenv_values(ROOT / ".env"), **os.environ}


def database_path(settings: Settings) -> Path:
    return Path(local_environment().get("FACULTY_DB") or settings.database_path)


def load_model_settings() -> ModelSettings | None:
    env = local_environment()
    base = env.get("LLM_BASE_URL") or env.get("FACULTY_LLM_URL")
    model = env.get("LLM_MODEL") or env.get("FACULTY_LLM_MODEL")
    key = env.get("LLM_API_KEY") or env.get("FACULTY_LLM_API_KEY")
    return endpoint(base, model, key)


def load_embedding_settings() -> ModelSettings | None:
    env = local_environment()
    return endpoint(env.get("EMBEDDING_BASE_URL"), env.get("EMBEDDING_MODEL"), env.get("EMBEDDING_API_KEY"))


def endpoint(base: str | None, model: str | None, api_key: str | None) -> ModelSettings | None:
    if not base and not model:
        return None
    if not base or not model:
        raise ValueError("برای مدل، نشانی سرور و نام مدل لازم است.")
    url = urlsplit(base)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.query or url.fragment:
        raise ValueError("نشانی سرور مدل معتبر نیست.")
    return ModelSettings(base, model, api_key)
