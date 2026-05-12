"""Local evolving knowledge store backed by SQLite."""

import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("data/brain.db")
DB_PATH.parent.mkdir(exist_ok=True)


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_knowledge_store() -> None:
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS call_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                lead_id TEXT,
                interested_model TEXT,
                outcome TEXT,
                temperature TEXT,
                notes TEXT,
                transcript TEXT
            )
            """
        )
        c.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS call_memory_fts
            USING fts5(notes, transcript, content='call_memory', content_rowid='id')
            """
        )
        c.execute(
            """
            CREATE TRIGGER IF NOT EXISTS call_memory_ai AFTER INSERT ON call_memory BEGIN
                INSERT INTO call_memory_fts(rowid, notes, transcript) VALUES (new.id, new.notes, new.transcript);
            END;
            """
        )


def add_memory(lead_id: str, analysis: dict, transcript: str, lead: dict | None = None) -> None:
    notes = (analysis or {}).get("notes", "")
    outcome = (analysis or {}).get("call_outcome", "")
    temperature = (analysis or {}).get("temperature", "")
    model = (lead or {}).get("interested_model", "")
    if not (notes or transcript):
        return
    with _conn() as c:
        c.execute(
            """
            INSERT INTO call_memory(created_at, lead_id, interested_model, outcome, temperature, notes, transcript)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                lead_id or "",
                model or "",
                outcome or "",
                temperature or "",
                (notes or "")[:1500],
                (transcript or "")[:5000],
            ),
        )


def get_memory_context(query: str, limit: int = 3) -> str:
    term = (query or "").strip()
    if not term:
        return ""
    with _conn() as c:
        rows = c.execute(
            """
            SELECT cm.notes, cm.outcome, cm.temperature
            FROM call_memory_fts f
            JOIN call_memory cm ON cm.id = f.rowid
            WHERE call_memory_fts MATCH ?
            ORDER BY cm.id DESC
            LIMIT ?
            """,
            (term, limit),
        ).fetchall()
    if not rows:
        return ""
    lines = ["=== LEARNINGS FROM PAST CALLS ==="]
    for r in rows:
        lines.append(
            f"- [{r['temperature']}/{r['outcome']}] {(r['notes'] or '').strip()[:220]}"
        )
    return "\n".join(lines)
