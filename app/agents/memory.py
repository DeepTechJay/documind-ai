"""
memory.py — the checkpointer: LangGraph's "save game" system.

Simple idea:
    After EVERY step of a graph, LangGraph saves the whole state (the shared notebook)
    into this checkpointer, under a `thread_id` (like a conversation ID / save-slot name).

    That gives us 2 superpowers:
      1. MEMORY: run the chat graph again with the same thread_id -> it remembers the old messages.
      2. PAUSE & RESUME: a graph can stop in the middle (human approval), and continue
         later — even after the server restarts — because its state is saved on disk.

We use SqliteSaver (a single file: storage/checkpoints.db). In a bigger production
system you would swap in PostgresSaver — same idea, one line different.
"""

import sqlite3
from functools import lru_cache

from langgraph.checkpoint.sqlite import SqliteSaver

from app.config import STORAGE_DIR


@lru_cache
def get_checkpointer() -> SqliteSaver:
    # check_same_thread=False: the web server may use the connection from different threads.
    conn = sqlite3.connect(STORAGE_DIR / "checkpoints.db", check_same_thread=False)
    return SqliteSaver(conn)
