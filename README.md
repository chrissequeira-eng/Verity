Verity

Self-correcting agentic RAG for enterprise documents.

Verity answers questions over PDFs, Markdown, text and HTML exports. It does not stop at retrieve-and-answer. A LangGraph agent decides how to answer, grades what it retrieved, checks its own answer against the sources, rewrites the search and retries when quality is low, and says so plainly when it cannot find reliable support. Web search only runs after a human approves it.

Everything runs on local open models (Qwen3 through Ollama), so no document or question leaves your machine unless you approve a web search.

<!-- Screenshots: add images under docs/images and link them here, for example ![Chat](docs/images/chat.png) -->
Status
Area	State
Ingestion, retrieval, plain baseline	Working
Self-correcting LangGraph agent with human approval	Working
FastAPI service with streaming and a Postgres checkpointer	Working
FastMCP tool server	Working
Streamlit test UI	Working
Docker images and compose stack	Included
Evals	Planned for v3, see the roadmap
AWS deployment	Documented, not deployed because of cost
How it works
docs
web
direct
approved
rejected
enough relevant chunks
too few, retries left
retry cap reached
answerable
not answerable, retries left
retry cap reached
grounded
ungrounded, retries left
retry cap reached
Question
route_question
retrieve
approve_web
direct_answer
web_search
abstain
grade_docs
generate
rewrite_query
check_hallucination
finalize
Answer with citations
Router: sends a question to the documents, to the web, or to a direct reply. Direct replies are limited to conversation and questions about the assistant, so every factual answer goes through retrieval and the checks.
Grading: one batched call keeps only the chunks that help answer the question.
Answerable check: the generator decides, before writing, whether the chunks can answer the question at all. If not, the graph rewrites the search instead of guessing.
Hallucination check: a judge verifies that every claim in the answer is supported by the cited chunks.
Rewrite loop: a failed grade, an unanswerable question or an ungrounded answer sends the graph back through a rewritten search. The loop is capped at two retries, then the agent abstains and shows the closest sources it found.
Human approval: the graph pauses at approve_web with a LangGraph interrupt and resumes only when a person approves or rejects. Paused runs are stored in Postgres, so they survive a server restart.

Failure behavior is deliberate. A failing router defaults to the documents, a failing grader keeps all chunks, and a failing hallucination check treats the answer as ungrounded, so an unchecked answer never passes silently.

Tech stack
Layer	Tools
Agent	LangGraph, LangChain
Models	Qwen3 (qwen3:4b for testing, qwen3:8b for full runs) and nomic-embed-text, served by Ollama
Tools	FastMCP
API	FastAPI with Server-Sent Events
Storage	PostgreSQL with pgvector for vectors, the same database for paused-run state
Observability	LangSmith tracing
UI	Streamlit
Packaging	uv, Docker
Project layout
Verity/
├── src/verity/
│   ├── config.py          settings from VERITY_ environment variables
│   ├── state.py           graph state and input/output schemas
│   ├── schemas.py         structured outputs for the LLM nodes
│   ├── llm.py             model factory
│   ├── prompts/           one prompt module per LLM node
│   ├── Graph/             routing, builder, terminal runner
│   │   └── Nodes/         one file per node
│   ├── ingestion/         loaders, chunker, pipeline
│   ├── retrieval/         vector store and web search
│   ├── mcp/               FastMCP server
│   ├── Api/               FastAPI app
│   └── baseline.py        plain RAG runner, the before measurement
├── Ui/                    Streamlit test UI
├── tests/unit/
├── data/samples/          sample document
├── docs/                  project journal
├── Dockerfile
├── docker-compose.yml
└── docker-compose.app.yml
Getting started

Requirements: Python 3.13 or later, uv, Docker, and Ollama.

bash
# 1. Models
ollama pull qwen3:4b
ollama pull qwen3:8b
ollama pull nomic-embed-text

# 2. Dependencies and database
uv sync
docker compose up -d

# 3. Configuration: copy .env.example to .env and edit it

Settings use the VERITY_ prefix. The ones you will touch most:

Variable	Meaning	Default
VERITY_MODEL_PROFILE	test uses qwen3:4b, full uses qwen3:8b	test
VERITY_PG_DSN	database connection string	local Docker database
VERITY_OLLAMA_BASE_URL	where Ollama runs	http://localhost:11434
VERITY_MAX_RETRIES	rewrite loops before abstaining	2
VERITY_RETRIEVAL_K	chunks fetched per search	5
VERITY_DOCUMENTS_DIR	folder the document loading tool may read	data

LangSmith tracing uses its own variables: LANGSMITH_TRACING, LANGSMITH_API_KEY and LANGSMITH_PROJECT. uv run python -m verity.config shows where each setting comes from.

Usage

Ingest and ask from the terminal

bash
uv run verity ingest data/samples
uv run verity ask "How many days of annual leave do new employees get?"
uv run verity summarize "remote work"

This is the plain baseline: retrieve, then answer, with no checks.

Run the full agent

bash
uv run python -m verity.Graph.cli "How many days of annual leave do new employees get?"
uv run python -m verity.Graph.cli --model-profile full     # interactive, with memory

It prints the path through the graph and asks for approval when the web path pauses.

API and UI

bash
uv run uvicorn verity.Api.main:app --port 8000
uv run streamlit run Ui/streamlit_app.py
Endpoint	Purpose
GET /health, GET /ready	liveness and readiness (Postgres and Ollama)
POST /ingest	upload files, then chunk, embed and store them
POST /query	ask a question, streamed as events or returned as JSON
POST /threads/{thread_id}/approve	resume a run paused at the web search gate
GET /threads/{thread_id}	conversation history and pending approval
GET /documents	ingested documents with chunk counts

Interactive docs are at http://localhost:8000/docs.

MCP tools

bash
uv run python -m verity.mcp.server --transport http

Exposes search_documents, load_document and web_search. Document loading is restricted to the configured documents folder.

Everything in containers

bash
docker compose -f docker-compose.yml -f docker-compose.app.yml up --build

Ollama keeps running on the host. Add POSTGRES_USER, POSTGRES_PASSWORD and POSTGRES_DB to .env first, matching docker-compose.yml.

Tests
bash
uv run pytest tests/unit

The routers are pure functions of state, so the retry and approval logic is tested without any model or database.

Deployment

Verity is not deployed. Hosting the models on a GPU instance is the main cost, and new AWS accounts get credits for a limited time, so a permanent live deployment is not affordable for a portfolio project. The deployment is designed and documented instead: container images, a full-stack compose file, and a step-by-step AWS runbook (ECR, ECS Fargate, RDS with pgvector, S3, Secrets Manager, a load balancer, and GPU or Bedrock model hosting). The S3 storage layer, API key authentication, a CI workflow and Terraform files are planned and not yet built.

Roadmap
v2: hybrid search with a reranker, per-chunk grading, claim-by-claim hallucination checking, tuned retry limits, approval gates for ingestion and deletion, LangMem for user preferences and domain terms
v3: evals (a minimal question set comparing the baseline and the graph, then richer scoring), and resuming past conversations with thread ownership, stored citations and history summaries
Deployment: S3 storage, API key authentication, CI and Terraform
Project journal

docs/verity-project-journal.md records the decisions, problems and fixes behind each part of the build.