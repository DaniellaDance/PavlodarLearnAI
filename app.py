"""Temporary diagnostic entrypoint: reports why app.server fails to import."""

import os
import traceback

from fastapi import FastAPI

try:
    from app.server import app  # noqa: F401
    _error = ""
except Exception:
    _error = traceback.format_exc()
    app = FastAPI()

    @app.get("/health")
    def health():
        return {
            "status": "import_failed",
            "error": _error,
            "cwd": os.getcwd(),
            "root_files": sorted(os.listdir("."))[:60],
            "prompts": os.path.isdir("prompts"),
            "data": os.path.isdir("data"),
            "web": os.path.isdir("web"),
            "app_pkg": sorted(os.listdir("app")) if os.path.isdir("app") else None,
        }

    @app.get("/{full_path:path}")
    def any_path(full_path: str = ""):
        return {"status": "import_failed", "error": _error}
