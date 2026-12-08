"""Verity: self-correcting agentic RAG for enterprise documents."""

from dotenv import find_dotenv, load_dotenv

# Export .env into the process environment so LangChain/LangSmith can see
# LANGSMITH_* variables. Real environment variables still win over .env.
load_dotenv(find_dotenv(usecwd=True))

__version__ = "0.1.0"
