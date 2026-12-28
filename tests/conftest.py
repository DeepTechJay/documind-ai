"""
conftest.py — pytest runs this FIRST, before any test file.

We point the app at a temporary, empty SQLite database, so tests never touch your real data,
and switch off LangSmith tracing (tests shouldn't send traces).
These must be set BEFORE any `app` module is imported, because the database engine
is created at import time.
"""

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp())
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["LANGSMITH_TRACING"] = "false"
os.environ.setdefault("JWT_SECRET", "test-secret")
