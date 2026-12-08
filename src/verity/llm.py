"""Model factory.

All model construction goes through here so the rest of the code never
hardcodes a model name. Switching between qwen3:4b and qwen3:8b is one
setting (VERITY_MODEL_PROFILE), which is also how the 4B vs 8B experiments run.
"""

from functools import lru_cache
from typing import TypeVar

from langchain_core.embeddings import Embeddings
from langchain_core.runnables import Runnable
from langchain_ollama import ChatOllama, OllamaEmbeddings
from pydantic import BaseModel

from verity.config import get_settings

T = TypeVar("T", bound=BaseModel)


@lru_cache
def get_chat_model(*, reasoning: bool = False, temperature: float = 0.0) -> ChatOllama:
    """Chat model for the active profile.

    `reasoning` toggles Qwen3's thinking mode (needs a recent langchain-ollama).
    Keep it off for graders and routers: it is slower and can pollute
    structured output.
    """
    s = get_settings()
    return ChatOllama(
        model=s.chat_model,
        base_url=s.ollama_base_url,
        temperature=temperature,
        num_ctx=s.num_ctx,
        reasoning=reasoning,
    )


def get_structured_llm(schema: type[T]) -> Runnable:
    """Deterministic model that returns an instance of `schema`.

    Used by route_question, grade_docs, check_hallucination, rewrite_query,
    and generate (AnswerWithCitations), so routers never parse free text.
    """
    return get_chat_model(reasoning=False, temperature=0.0).with_structured_output(schema)


def get_generation_model() -> ChatOllama:
    """Model for free-text answers (direct_answer). Slight temperature, optional thinking."""
    s = get_settings()
    return get_chat_model(reasoning=s.generation_reasoning, temperature=0.2)


@lru_cache
def get_embeddings() -> Embeddings:
    s = get_settings()
    return OllamaEmbeddings(model=s.embedding_model, base_url=s.ollama_base_url)


def reset_caches() -> None:
    """For tests and profile-switching experiments: drop cached settings and models."""
    get_settings.cache_clear()
    get_chat_model.cache_clear()
    get_embeddings.cache_clear()
