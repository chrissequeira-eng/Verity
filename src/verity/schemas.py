"""Structured outputs for the LLM nodes.

Every LLM node that feeds a router returns one of these via
`llm.with_structured_output(...)`, so routing never parses free text.
"""

from pydantic import BaseModel, Field

from verity.state import Route


class RouteDecision(BaseModel):
    route: Route = Field(
        description=(
            "'docs' for any factual question about the document corpus, "
            "'web' only if the question clearly needs outside, current information, "
            "'direct' only for conversational or meta turns (greetings, thanks, "
            "rephrase requests, questions about the assistant itself)."
        )
    )
    reason: str = Field(description="One short sentence explaining the choice.")


class GradeResult(BaseModel):
    """One batched call grades all retrieved chunks."""

    relevant_ids: list[str] = Field(
        description="Ids of the chunks that help answer the question. Empty if none do."
    )


class AnswerWithCitations(BaseModel):
    answerable: bool = Field(
        description=(
            "True only if the chunks contain enough information to answer the question. "
            "False if they do not."
        )
    )
    answer: str = Field(
        description=(
            "Answer using only the provided chunks. "
            "If answerable is false, one short sentence saying the information was not found."
        )
    )
    cited_chunk_ids: list[str] = Field(
        description="Ids of the chunks that support the answer."
    )


class GroundednessResult(BaseModel):
    """Whole-answer judge: is every claim supported by the chunks?"""

    grounded: bool
    unsupported_claims: list[str] = Field(
        default_factory=list,
        description="Claims in the answer that the chunks do not support.",
    )


class RewriteResult(BaseModel):
    rewritten_query: str = Field(
        description="A clearer, search-ready version of the question."
    )
