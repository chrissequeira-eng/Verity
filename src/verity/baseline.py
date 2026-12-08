"""Plain RAG baseline: vector search, then one LLM call.

No routing, grading, citations or hallucination check. This is the "before"
that the self-correcting graph is measured against, so keep it naive.

Run from the repo root:
    python -m verity.baseline ingest data/samples
    python -m verity.baseline ask "How many days of annual leave do I get?" -k 5
    python -m verity.baseline summarize "remote work"
    python -m verity.baseline --model-profile full ask "..."
"""

import argparse
import os
import time
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langsmith import traceable

from verity.llm import get_generation_model, reset_caches
from verity.Retrieval import search_chunks

ASK_PROMPT = ChatPromptTemplate.from_template(
    "Answer the question using the context below.\n\n"
    "Context:\n{context}\n\n"
    "Question: {question}\n\n"
    "Answer:"
)

SUMMARY_PROMPT = ChatPromptTemplate.from_template(
    "Summarize what the context says about the topic.\n\n"
    "Context:\n{context}\n\n"
    "Topic: {question}\n\n"
    "Summary:"
)


@dataclass
class BaselineResult:
    answer: str
    docs: list[Document]
    retrieval_seconds: float
    generation_seconds: float


def _run(prompt: ChatPromptTemplate, question: str, k: int | None) -> BaselineResult:
    start = time.perf_counter()
    docs = search_chunks(question, k=k)
    retrieved = time.perf_counter()

    context = "\n\n".join(doc.page_content for doc in docs)
    message = (prompt | get_generation_model()).invoke(
        {"context": context, "question": question}
    )
    done = time.perf_counter()

    return BaselineResult(
        answer=str(message.content).strip(),
        docs=docs,
        retrieval_seconds=retrieved - start,
        generation_seconds=done - retrieved,
    )


@traceable(name="baseline_ask", tags=["baseline"])
def ask(question: str, k: int | None = None) -> BaselineResult:
    return _run(ASK_PROMPT, question, k)


@traceable(name="baseline_summarize", tags=["baseline"])
def summarize(topic: str, k: int | None = None) -> BaselineResult:
    return _run(SUMMARY_PROMPT, topic, k)


def _print_result(result: BaselineResult) -> None:
    print(f"\nRetrieved {len(result.docs)} chunks in {result.retrieval_seconds:.2f}s")
    for i, doc in enumerate(result.docs, start=1):
        meta = doc.metadata
        page = f" p.{meta['page']}" if "page" in meta else ""
        preview = " ".join(doc.page_content.split())[:110]
        print(f"  {i}. {meta.get('source', '?')}{page}  distance={meta.get('distance', 0):.3f}")
        print(f"     {preview}...")
    print(f"\nAnswer ({result.generation_seconds:.2f}s):\n{result.answer}\n")


def main() -> None:
    parser = argparse.ArgumentParser(prog="verity.baseline", description=__doc__.split("\n")[0])
    parser.add_argument("--model-profile", choices=["test", "full"], help="qwen3:4b or qwen3:8b")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest_cmd = sub.add_parser("ingest", help="ingest a file or folder")
    ingest_cmd.add_argument("path")

    for name, help_text in (("ask", "retrieve, then answer"), ("summarize", "retrieve, then summarize")):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("text")
        cmd.add_argument("-k", type=int, default=None, help="chunks to retrieve")

    args = parser.parse_args()
    if args.model_profile:
        os.environ["VERITY_MODEL_PROFILE"] = args.model_profile
        reset_caches()

    if args.command == "ingest":
        from verity.Ingestion import ingest_path

        report = ingest_path(args.path)
        print(f"Ingested {report.files_ingested} files, {report.chunks_added} chunks.")
        for source, reason in report.skipped:
            print(f"  skipped {source}: {reason}")
    elif args.command == "ask":
        _print_result(ask(args.text, args.k))
    else:
        _print_result(summarize(args.text, args.k))


if __name__ == "__main__":
    main()
