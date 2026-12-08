"""Run the graph from the terminal.

    uv run python -m verity.graph.cli "How many days of annual leave do I get?"
    uv run python -m verity.graph.cli                 # interactive, keeps conversation memory
    uv run python -m verity.graph.cli --model-profile full "..."

Prints the path through the graph. If the router picks the web, it pauses and
asks you to approve or reject the search (the human-in-the-loop step).
"""

import argparse
import os
import time
import uuid

from langgraph.types import Command

from verity.Graph.builder import build_graph
from verity.llm import reset_caches


def _stream(graph, payload, config, path: list[str]) -> None:
    for chunk in graph.stream(payload, config, stream_mode="updates"):
        for node in chunk:
            if node != "__interrupt__":
                path.append(node)


def run_turn(graph, question: str, thread_id: str) -> tuple[dict, list[str]]:
    config = {
        "configurable": {"thread_id": thread_id},
        "tags": ["graph"],
        "run_name": "verity_graph",
    }
    path: list[str] = []
    _stream(graph, {"question": question}, config, path)
    while True:
        snapshot = graph.get_state(config)
        interrupts = [i for task in snapshot.tasks for i in task.interrupts]
        if not interrupts:
            return snapshot.values, path
        reply = input(f"\n[approval needed] {interrupts[0].value['message']} [y/N] ")
        _stream(graph, Command(resume=reply.strip().lower() in {"y", "yes"}), config, path)


def print_result(values: dict, path: list[str], seconds: float) -> None:
    print("\nPath: " + " -> ".join(path))
    status = values.get("final_status")
    extra = f", reason: {values['abstain_reason']}" if values.get("abstain_reason") else ""
    print(f"Status: {status}{extra} | rewrite loops used: {values.get('retry_count', 0)} | {seconds:.1f}s")
    print(f"\n{values.get('answer', '')}\n")
    for citation in values.get("citations", []):
        print(f"  source: {citation['source']}  ({citation['chunk_id']})")


def main() -> None:
    parser = argparse.ArgumentParser(prog="verity.graph.cli")
    parser.add_argument("question", nargs="?", help="omit for interactive mode")
    parser.add_argument("--model-profile", choices=["test", "full"])
    args = parser.parse_args()
    if args.model_profile:
        os.environ["VERITY_MODEL_PROFILE"] = args.model_profile
        reset_caches()

    graph = build_graph()
    thread_id = str(uuid.uuid4())

    questions = [args.question] if args.question else iter(lambda: input("you> ").strip(), "quit")
    for question in questions:
        if not question:
            continue
        start = time.perf_counter()
        values, path = run_turn(graph, question, thread_id)
        print_result(values, path, time.perf_counter() - start)


if __name__ == "__main__":
    main()
