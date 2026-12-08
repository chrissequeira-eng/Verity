"""Helpers shared by the nodes."""

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from pydantic import BaseModel

from verity.llm import get_structured_llm
from verity.state import GraphState


def history(state: GraphState) -> list[BaseMessage]:
    """Conversation so far (the current turn is appended only by finalize / abstain)."""
    return list(state.get("messages", []))


def turn_messages(question: str, answer: str) -> list[BaseMessage]:
    return [HumanMessage(content=question), AIMessage(content=answer)]


def run_structured(prompt, schema: type[BaseModel], inputs: dict):
    """Run prompt | structured LLM and make sure we really got the schema back."""
    result = (prompt | get_structured_llm(schema)).invoke(inputs)
    if not isinstance(result, schema):
        raise ValueError(f"Model did not return a valid {schema.__name__}: {result!r}")
    return result
