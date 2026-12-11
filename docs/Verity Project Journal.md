Verity Project Journal

Verity project · Journal created 9 December 2026 · Closed 11 December 2026

How to read this journal

Entries are in the order things happened. Dates are not recorded per entry yet, so fill them in from git commits and tags. Each entry holds the question or problem, the options considered, what was decided and why, and what changed in the code or the plan. Entries 1 to 22 were written from the conversation on 9 December 2026. Later entries are added as they happen.

Journal
1. Project setup and goal
Question: what to build as a resume project for AI Engineer roles, and with what tools
Options: three themes were on the table: a retrieval Q&A system with self-checking, a cloud and ops assistant that investigates alerts safely, and a job-search assistant that scores resumes against postings
Decision: start with the retrieval Q&A system. Stack: LangChain, LangGraph, FastMCP, FastAPI, LangSmith, AWS and LangMem, with local Qwen3 models (qwen3:4b for testing, qwen3:8b for full-flow runs). Priorities: measurable results, human approval before consequential actions, and clean deployable code
Change: none yet, planning only
2. Choosing the first project and adopting the brief
Question: what should the first project look like
Options: a first plan was drafted for a question answering agent that grades its retrieval, checks its answer and abstains when evidence is missing. The user then shared a fuller brief: a router that chooses document retrieval, web search or a direct answer, hybrid search with a reranker, FastMCP tools, LangMem for preferences and terminology, RAGAS-style evals, FastAPI and AWS
Decision: the brief became the source of truth and the plan was updated to match it, with a router node, a web search path, MCP tools, and an interview story built on measuring hallucination before and after the self-correction loop
Change: plan only. The first plan put a plain baseline and the evals before the graph. That order changed later, see entry 21
3. Workflow diagram and node plan
Question: how should the graph be structured and documented
Options: a thorough description and a simple summary, a workflow diagram, and a LangGraph node plan with state, nodes, edges and routers. The user later asked for each node's type (sequential, conditional or parallel) and for the diagram to be layered in supersteps
Decision: four conditional nodes (router, approval, grading, hallucination check) with dashed conditional edges, and no parallel nodes in v1. Two parallel candidates were logged for v2: hybrid search inside retrieval, and per-chunk grading
Change: diagrams produced in chat and the node names fixed
4. Human approval for web search
Question: where does human-in-the-loop belong
Options: approval for web search, for ingestion, and for re-indexing or deleting documents
Decision: web search is gated by an approve_web node that pauses the graph with an interrupt and resumes on approve or reject. The other gates went to the v2 backlog
Change: the approve_web node and the rejected path to abstain were added to the design
5. Keeping direct_answer narrow
Question: what should the direct answer path handle, given that it skips grading and the hallucination check
Options: keep it narrow (conversation and meta questions only), add a confidence guardrail, and add router accuracy as a metric
Decision: narrow, plus router accuracy as an eval metric, so every factual answer goes through retrieval and the check
Change: the router prompt defaults to documents when unsure
6. Keeping v1 basic
Question: how much to build first
Options: build every option now, or pick simple defaults and log the rest
Decision: a basic v1 with two rewrite loops and then abstain, one batched grading call, a whole-answer hallucination judge, plain vector search, approval only for web search, and conversation memory only. Logged for v2: tuning the retry limit, per-chunk grading, claim-by-claim checking, hybrid search with a reranker, more approval gates, LangMem preferences, and a 4B grader with an 8B generator
Change: the v1 node diagram was finalized
7. Choosing the name Verity
Question: what should the project be called so that a reader understands it at a glance
Options considered: Verity, SelfCheck RAG, GroundedRAG, CiteCheck and Recheck
Decision: Verity was recommended. It is short, and it means truthfulness, which is the project's promise. A tagline carries the technical keywords: Self-correcting agentic RAG for enterprise documents. SelfCheck RAG was the alternative if the name alone had to explain the project. The repository and package were then created as verity, with that tagline as the project description
Note: Verity is an existing word used by other products, so check for name conflicts before using it for a public GitHub repository or a deployed address
Change: the repository and package were named verity
8. Code structure and graph state
Question: how to lay out the code, and what the shared state holds
Decision: a src layout with one file per node, a pure routing module, and top-level folders for evals, tests, data and infra. Each state field has one owner. A single retry counter is shared by both failure loops. Per-turn fields are reset at the start of each turn so a new question never inherits leftovers, and there are separate input and output schemas. Every LLM node that feeds a router returns a structured Pydantic output
Change: state and schemas written
9. Core modules
Question: what the foundations need to be before the graph
Decisions: settings driven by environment variables with a test profile (qwen3:4b) and a full profile (qwen3:8b). A model factory with Qwen3 thinking mode off for structured nodes and a larger context window than Ollama's default. One prompt module per LLM node. Ingestion for PDF, Markdown, text and HTML with deterministic chunk ids. pgvector in Docker as the vector store, so the same code can later run on RDS
Change: config, llm, prompts, ingestion and retrieval modules, a Docker compose file and a sample document
10. Testing the baseline, and the setup problems
Question: do plain retrieval and summarization work before the graph is built
Problem 1: Postgres authentication failed. The database user and password are applied only when the Docker volume is first created, so changing them later did nothing until the volume was recreated
Problem 2: the application still used the default connection string, because the .env file was in the package folder instead of the repository root, so it was never read. A small config check command now shows where each setting comes from
Problem 3: the sample document was 964 characters against a 1000 character chunk size, so it became a single chunk. Smaller chunk sizes were suggested for testing
Decision: the baseline runner stays deliberately naive, as the before measurement for the self-correcting graph
Change: baseline runner added, .env moved to the repository root, ingest confirmed working
11. LangSmith tracing
Problem: the tracing variables in .env were invisible to LangChain, because the settings class does not export them
Fix: the package loads .env into the process environment at import, and the retrieval and baseline steps are traced, so each trace shows the retrieved chunks
Change: the package init, and traced search and baseline functions
12. Building the graph
Decision: pure router functions in one module, one file per node, a builder with an in-memory checkpointer for the terminal runner, and a terminal runner that prints the path taken and asks for approval when the web path pauses. Web search uses DuckDuckGo through the ddgs package, with results shaped like chunks. Failure behavior is deliberate: a failing router defaults to documents, a failing grader keeps all chunks, and a failing hallucination check treats the answer as ungrounded
Change: routing, eleven nodes, the builder, the terminal runner and router unit tests. One question per path was tested and worked
13. The rewrite step repeating the same query
Problem: LangSmith showed the model returning the original question as its rewrite
Investigation: the model call succeeded, so it was the model plus a weak prompt and not a bug
Fix: a stronger prompt (the last search failed, so the wording must change, with ways to change it) and one retry when the model repeats the query. On a question that is not in the corpus the rewrites stay close paraphrases, which is expected, because no wording can find an answer that does not exist
Idea for v2: give the rewriter the headings of what was retrieved so it can match the corpus vocabulary
14. The slow first run on the 8B model
Problem: the same question took about twice as long on qwen3:8b
Investigation: Ollama showed the model split 37 percent on CPU and 63 percent on GPU, which means part of it does not fit in GPU memory
Result: the rerun was back to normal speed, so the slow run was a cold start while the model loaded. For the evals: run one warm-up call before timing, and report latency with the CPU and GPU split
15. The answerable flag
Problem: for a question the documents do not cover, the system answered that the documents do not say, and counted it as answered
Options: leave it, or make generate decide whether the chunks can answer
Decision: generate returns an answerable field, decided before the answer is written. If it is false, the graph rewrites and retries, and ends in abstain after the cap. This makes the abstention metrics honest, and generate became a fifth conditional node
Change: schema, state, prompt, generate node, a new router, builder and tests
16. MCP tools
Decision: a FastMCP server with search_documents, load_document and web_search, all wrapping the functions the graph already uses. load_document is restricted to the configured documents folder with a path guard, because it writes to the store
Result: the in-memory check script passed
Open: whether the graph itself should call these tools through an MCP client. For now the graph calls the functions directly
17. Planning and building the API
Question: which endpoints, and how should paused runs survive a restart
Decision: seven endpoints: health, ready, ingest, query (streamed as Server-Sent Events), approve, thread state, and a document list that was added at the user's request. A Postgres checkpointer replaces the in-memory one, so a run paused for approval survives a server restart. The spec was written as a doc
Notes: the answer is not streamed token by token, because the generator returns structured output. Node progress is streamed instead. Small issues along the way: a strikethrough in the editor on a decorator was a type-hint hint and not an error, and one node file had pasted test code in it by mistake and was restored
Change: the API package and its tests, confirmed working
18. Capitalized folder names
Decision: the user capitalizes folder names. This works as long as every import matches the folder spelling exactly. Windows ignores case in paths and Linux does not, so a mismatch would first show up in Docker or on AWS
19. Streamlit test UI
Question: how to test the API in a browser, with room for future features
Decision: a Streamlit app with live node progress, the approval card, a conversation list, a document uploader and list, an API status panel and example questions for each graph path. The conversation list is kept locally because the API cannot list threads yet. Polish and screenshots were deferred to the end of the project
Change: the ui folder, confirmed working with the API
20. Planning resume chat for v3
Question: what would it take to reopen and continue past conversations
Decision: planned in the API spec doc: a list of conversations, thread ownership, per-turn citations stored with the messages, a history limit with a LangMem summary, rename and delete, and retention. Open decisions: how users are identified, how titles are made, and how much history to keep
21. Planning the evals
Question: would evals limit what the app can do for viewers, or add to the model's context
Answers: no to both. Evals run offline and never enter prompts. The real risks are overfitting to the test questions and over-abstaining, handled by a dev and test split and by reporting answer rate next to abstention accuracy
Decision: evals come after the graph works, with the harness built on the sample corpus first. The how-it-works explanation, with a diagram, is in its own doc
Note: the order changed from the original plan, which had the baseline and evals first. The graph was built first and the evals were parked
22. Starting this journal
Question: write the journal at the end, or now
Decision: now, with an entry after each significant discussion, so the timeline is assembled from the entries and the git history and not reconstructed
23. Evals moved to v3
Question: what to do about evals when the reasoning behind LLM evals was not clear to the project owner
Options: remove them completely, build a minimal version with no LLM judge, or decide later
Decision: write them as a v3 requirement, in the API spec doc. First learn the logic in plain language. Then build a minimal table of about 15 to 20 questions that compares the baseline and the graph by simple counts, with a dev and test split and the answer rate reported next to abstention accuracy. The LLM judge, router accuracy and LangSmith experiments come later
Change: v1 and v2 ship without eval numbers. The baseline runner is kept, so the before measurement can still be taken later. This supersedes the plan in entry 21
24. Not deploying to AWS, but building the deployment code
Question: can Verity be hosted on EC2 for free
Findings: AWS no longer gives new accounts a free tier of EC2 hours. New accounts get credits for up to six months, after which the Free plan account closes. The main cost is a GPU instance for the models. A stopped instance still bills for its disk, and load balancers and NAT gateways bill by the hour
Options for the models: Ollama on a GPU EC2 instance, a hosted model on Amazon Bedrock, or deploying everything except the models
Decision: do not deploy, because of cost, and document the project as not deployed for that reason. Build the deployment code anyway, so that the user story and timeline can show LLMOps knowledge
Change: a six-piece build plan (containers, S3 storage layer, API key authentication, CI workflow, Terraform, deployment doc). Only the containers and the doc were built, see entries 25 and 26
25. Containers
Question: how to package the API and the UI so that the whole stack starts from one command
Decision: an API image built in two stages so that dependencies are cached, running as a non-root user with a health check and a single worker. A UI image. A compose override file that adds the API and UI beside the database, with Ollama still running on the host
Change: Dockerfile, .dockerignore, docker-compose.app.yml, the UI's own Dockerfile, and a small change so that the UI reads the API address from an environment variable. These are written but have not been confirmed by running
26. Cloud runbook
Question: how to show cloud deployment knowledge without deploying
Decision: a runbook doc with the architecture, a local container run that works today, eleven AWS steps that are documented and not executed, the Terraform plan, cost notes and a security checklist
Change: the Verity Cloud Runbook (AWS) doc. Pending items are marked in it: the S3 storage layer, API key authentication, the CI workflow and the Terraform files
27. Closing the project
Question: when to stop building
Decision: building stopped on 11 December 2026. The deployment pieces that were planned but not built stay listed as open items, and the journal was saved as a markdown file
Change: the old list of remaining work became a list of open items. The user story and timeline are to be assembled from this journal and the git history
Left open at project close
Deployment code that was planned but not built: the S3 storage layer, API key authentication, the CI workflow and the Terraform files
Evals, written up as a v3 requirement
The v2 backlog (retry tuning, per-chunk grading, claim-by-claim checking, hybrid search with a reranker, more approval gates, LangMem preferences) and the v3 resume chat
README and diagrams, UI polish and screenshots
User story and timeline, to be assembled from this journal and the git history
How this journal is kept

Entries 1 to 22 were backfilled from the conversation on 9 December 2026, and entries 23 to 27 were written on 11 December 2026 as the work finished. Each entry holds the question or problem, the options, the decision and why, and what changed. Dates are still to be filled in from git commits and tags.