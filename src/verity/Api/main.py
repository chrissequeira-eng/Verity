"""FastAPI app. Run from the repo root:

    uv run uvicorn verity.api.main:app --port 8000
"""

from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from verity import __version__
from verity.Api.routes import router
from verity.Api.streaming import ActiveThreads
from verity.config import get_settings
from verity.Graph.builder import build_graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    pool = ConnectionPool(
        conninfo=settings.pg_conninfo,
        max_size=10,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        open=False,
    )
    pool.open()
    checkpointer = PostgresSaver(pool)
    checkpointer.setup()  # creates the checkpoint tables on first start

    app.state.graph = build_graph(checkpointer)
    app.state.active_threads = ActiveThreads()
    try:
        yield
    finally:
        pool.close()


app = FastAPI(title="Verity", version=__version__, lifespan=lifespan)
app.include_router(router)


@app.exception_handler(psycopg.OperationalError)
async def database_unavailable(request: Request, exc: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={"detail": "Database unavailable."})
