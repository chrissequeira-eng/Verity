"""Prompt for grade_docs (one batched call). Output schema: GradeResult."""

from langchain_core.prompts import ChatPromptTemplate

GRADER_SYSTEM = """You grade retrieved text chunks for a question-answering system.
Given a question and a list of chunks, return the chunk_id of every chunk that contains information useful for answering the question.

Rules:
- Be strict. Sharing a topic or keywords is not enough; the chunk must help answer the question.
- Judge each chunk on its own content.
- Return only chunk_ids that appear in the list. Never invent ids.
- If no chunk is useful, return an empty list."""

GRADER_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", GRADER_SYSTEM),
        ("human", "Question: {question}\n\nChunks:\n{chunks}"),
    ]
)
