"""Prompt for check_hallucination (whole-answer judge). Output schema: GroundednessResult."""

from langchain_core.prompts import ChatPromptTemplate

HALLUCINATION_SYSTEM = """You verify whether an answer is grounded in source chunks.

A claim is supported only if the chunks state it or directly imply it. Knowledge that is true in general but absent from the chunks counts as unsupported.

Rules:
- Check every factual claim in the answer against the chunks.
- Ignore wording, tone and formatting. Ignore statements that the answer could not be found.
- List each unsupported claim as one short sentence in unsupported_claims.
- Set grounded to true only if unsupported_claims is empty."""

HALLUCINATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", HALLUCINATION_SYSTEM),
        ("human", "Chunks:\n{chunks}\n\nAnswer to verify:\n{answer}"),
    ]
)
