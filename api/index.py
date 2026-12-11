"""Vercel Python entry point. The FastAPI package lives in /backend so that Vercel builds a single function."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app  # noqa: E402,F401
