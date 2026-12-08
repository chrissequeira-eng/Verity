"""Prompt for generate. Output schema: AnswerWithCitations."""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

GENERATOR_SYSTEM = """You answer questions using only the provided chunks.

Rules:
- Use only information stated in the chunks. Do not add outside knowledge, even if you are confident.
- Answer directly and concisely.
- In cited_chunk_ids, list the chunk_id of every chunk that supports your answer. Use only ids from the chunks.
- Set answerable to false if the chunks do not contain enough information to answer. Then give a one-sentence answer saying so, cite nothing, and do not guess.
- Set answerable to true only when the chunks actually answer the question.
- Use the conversation history only to interpret follow-up questions, never as a source of facts."""

GENERATOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", GENERATOR_SYSTEM),
        MessagesPlaceholder("history", optional=True),
        ("human", "Question: {question}\n\nChunks:\n{chunks}"),
    ]
)
