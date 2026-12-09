"""Shared FastAPI dependencies."""

from fastapi import Request

from verity.Api.streaming import ActiveThreads


def get_graph(request: Request):
    return request.app.state.graph


def get_active_threads(request: Request) -> ActiveThreads:
    return request.app.state.active_threads
