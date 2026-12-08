"""Prompt for route_question. Output schema: RouteDecision."""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

ROUTER_SYSTEM = """You route messages for a document question-answering assistant.
Choose exactly one route:

- docs: the user asks for any fact, number, policy, process, definition or explanation that could be answered from the user's own documents. This is the default.
- web: the question clearly needs outside or current information that an internal document collection would not contain (for example today's news, public prices, or another company's announcements).
- direct: the message is purely conversational or about the assistant itself: greetings, thanks, requests to rephrase or summarize something already said in this conversation, or questions about what the assistant can do.

Rules:
- If you are unsure between docs and direct, choose docs.
- If you are unsure between docs and web, choose docs.
- Never choose direct for a message that asks for new facts.
- Use the conversation history only to understand follow-up questions."""

ROUTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", ROUTER_SYSTEM),
        MessagesPlaceholder("history", optional=True),
        ("human", "{question}"),
    ]
)
