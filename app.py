"""Vercel/ASGI entrypoint for Pavlodar Learn AI.

Vercel detects the FastAPI instance named ``app`` in this file.
For a local run without dependencies use ``python local_server.py``.
"""

from app.server import app

__all__ = ["app"]
