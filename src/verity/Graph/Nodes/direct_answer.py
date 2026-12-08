from verity.Graph.Nodes._common import history
from verity.llm import get_generation_model
from verity.Prompts import DIRECT_ANSWER_PROMPT
from verity.state import GraphState


def direct_answer(state: GraphState) -> dict:
    """Conversational and meta turns only. Skips grading and the hallucination check."""
    message = (DIRECT_ANSWER_PROMPT | get_generation_model()).invoke(
        {"question": state["question"], "history": history(state)}
    )
    return {"answer": str(message.content).strip(), "citations": []}
