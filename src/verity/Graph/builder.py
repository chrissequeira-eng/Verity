"""Assemble the Verity StateGraph."""

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from verity.Graph.Nodes.abstain import abstain
from verity.Graph.Nodes.approve_web import approve_web
from verity.Graph.Nodes.check_hallucination import check_hallucination
from verity.Graph.Nodes.direct_answer import direct_answer
from verity.Graph.Nodes.finalize import finalize
from verity.Graph.Nodes.generate import generate
from verity.Graph.Nodes.grade_docs import grade_docs
from verity.Graph.Nodes.retrieve import retrieve
from verity.Graph.Nodes.rewrite_query import rewrite_query
from verity.Graph.Nodes.route_question import route_question
from verity.Graph.Nodes.web_search import web_search
from verity.Graph.routing import (
    route_after_approval,
    route_after_check,
    route_after_generate,
    route_after_grading,
    route_after_router,
)
from verity.state import GraphState, InputState, OutputState


def build_graph(checkpointer: BaseCheckpointSaver | None = None):
    """Compile the graph. A checkpointer is required for approve_web's interrupt to work.

    Defaults to in-memory (fine for the CLI and tests). The API will pass a durable one.
    """
    graph = StateGraph(GraphState, input_schema=InputState, output_schema=OutputState)

    graph.add_node("route_question", route_question)
    graph.add_node("approve_web", approve_web)
    graph.add_node("web_search", web_search)
    graph.add_node("retrieve", retrieve)
    graph.add_node("direct_answer", direct_answer)
    graph.add_node("grade_docs", grade_docs)
    graph.add_node("generate", generate)
    graph.add_node("check_hallucination", check_hallucination)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("finalize", finalize)
    graph.add_node("abstain", abstain)

    graph.add_edge(START, "route_question")
    graph.add_conditional_edges(
        "route_question", route_after_router, ["retrieve", "approve_web", "direct_answer"]
    )
    graph.add_conditional_edges("approve_web", route_after_approval, ["web_search", "abstain"])
    graph.add_edge("retrieve", "grade_docs")
    graph.add_edge("web_search", "grade_docs")
    graph.add_conditional_edges(
        "grade_docs", route_after_grading, ["generate", "rewrite_query", "abstain"]
    )
    graph.add_conditional_edges(
        "generate", route_after_generate, ["check_hallucination", "rewrite_query", "abstain"]
    )
    graph.add_conditional_edges(
        "check_hallucination", route_after_check, ["finalize", "rewrite_query", "abstain"]
    )
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("direct_answer", "finalize")
    graph.add_edge("finalize", END)
    graph.add_edge("abstain", END)

    return graph.compile(checkpointer=checkpointer or InMemorySaver())
