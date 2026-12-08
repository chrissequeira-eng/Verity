"""Prompt for rewrite_query. Output schema: RewriteResult."""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

REWRITE_SYSTEM = """You rewrite a search query that did not work, to search a document collection again.
The previous search failed, so the new query must be meaningfully different from the previous one.

Ways to change it:
- Use synonyms or the formal term a document would use (for example "time off" becomes "annual leave policy").
- Make the query broader if it was very specific, or more specific if it was vague.
- Resolve pronouns and references such as "it" or "that" using the conversation history.

Rules:
- Produce one standalone query that makes sense without the conversation.
- Keep names, numbers, identifiers and technical terms exactly as written.
- Never return the previous query, or the same query with only punctuation or capitalization changed.
- Do not answer the question and do not add facts that are not in the question."""

REWRITE_RETRY_NOTE = (
    "Your last attempt repeated the previous query. Write a query with clearly different wording."
)

REWRITE_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", REWRITE_SYSTEM),
        MessagesPlaceholder("history", optional=True),
        (
            "human",
            "Original question: {question}\n"
            "Previous search query: {previous_query}\n"
            "What went wrong: {feedback}",
        ),
    ]
)


def describe_failure(
    unsupported_claims: list[str], relevant_count: int, answerable: bool | None = None
) -> str:
    """Turn the state after a failed check into the feedback line for the prompt."""
    if answerable is False:
        return "The retrieved chunks did not contain the information needed to answer the question."
    if unsupported_claims:
        claims = "; ".join(unsupported_claims[:5])
        return f"The last answer contained claims the documents did not support: {claims}"
    if relevant_count == 0:
        return "None of the retrieved chunks were relevant to the question."
    return "Too few of the retrieved chunks were relevant to the question."
