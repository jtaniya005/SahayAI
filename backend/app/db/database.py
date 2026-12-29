"""Database persistence layer for SahayAI.

Supports:
- Supabase / PostgreSQL when DATABASE_URL is configured (via psycopg v3)
- Local SQLite (WAL mode) as a zero-config fallback for dev & unit tests
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Union

from app.core import config

_LOCK = threading.Lock()

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'citizen',
    citizen_group TEXT,
    domicile TEXT,
    course TEXT,
    income INTEGER,
    marks DOUBLE PRECISION,
    age INTEGER,
    gender TEXT,
    category TEXT,
    occupation TEXT,
    is_disabled INTEGER,
    land_acres DOUBLE PRECISION,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS schemes (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'published',
    data_json TEXT NOT NULL,
    reviewed_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    published_at TEXT
);

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    domain TEXT NOT NULL UNIQUE,
    label TEXT DEFAULT '',
    method TEXT NOT NULL DEFAULT 'manual',
    trust_level TEXT NOT NULL DEFAULT 'official',
    status TEXT NOT NULL DEFAULT 'active',
    last_checked TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS policy_changes (
    id TEXT PRIMARY KEY,
    scheme_id TEXT,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    source_url TEXT,
    raw_text TEXT,
    extracted_json TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    submitted_by TEXT,
    reviewed_by TEXT,
    review_note TEXT,
    created_at TEXT NOT NULL,
    reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id TEXT PRIMARY KEY,
    action TEXT NOT NULL,
    entity_type TEXT DEFAULT '',
    entity_id TEXT DEFAULT '',
    actor TEXT NOT NULL,
    details TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS check_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    profile_json TEXT NOT NULL,
    likely_count INTEGER NOT NULL DEFAULT 0,
    need_info_count INTEGER NOT NULL DEFAULT 0,
    unlikely_count INTEGER NOT NULL DEFAULT 0,
    total_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_checklists (
    user_id TEXT NOT NULL,
    doc_key TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    scheme_id TEXT NOT NULL DEFAULT '',
    checked INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, doc_key),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookmarks (
    user_id TEXT NOT NULL,
    scheme_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, scheme_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    role TEXT NOT NULL,
    status TEXT DEFAULT '',
    content TEXT NOT NULL,
    citations_json TEXT DEFAULT '[]',
    limitation TEXT DEFAULT '',
    provider TEXT DEFAULT '',
    lang TEXT DEFAULT 'hi',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS exams (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'published',
    data_json TEXT NOT NULL,
    reviewed_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    published_at TEXT
);
"""

INDEX_STATEMENTS = (
    "CREATE INDEX IF NOT EXISTS idx_schemes_status ON schemes (status)",
    "CREATE INDEX IF NOT EXISTS idx_exams_status ON exams (status)",
    "CREATE INDEX IF NOT EXISTS idx_policy_changes_status ON policy_changes (status)",
    "CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON audit_log (created_at)",
    "CREATE INDEX IF NOT EXISTS idx_check_history_user_id ON check_history (user_id)",
    "CREATE INDEX IF NOT EXISTS idx_chat_history_user_id ON chat_history (user_id)",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str = "") -> str:
    short = uuid.uuid4().hex[:12]
    return f"{prefix}_{short}" if prefix else short


def is_postgres() -> bool:
    url = config.DATABASE_URL.lower()
    return url.startswith("postgresql://") or url.startswith("postgres://")


def _normalized_pg_url() -> str:
    url = config.DATABASE_URL
    if url.lower().startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


def translate_placeholders(sql: str) -> str:
    """Convert SQLite '?' placeholders to psycopg '%s' outside single-quoted literals."""
    out: List[str] = []
    in_single = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            if in_single and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_single = not in_single
        elif ch == "%" and not in_single:
            out.append("%%")
        elif ch == "%" and in_single:
            out.append("%%")
        elif ch == "?" and not in_single:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class _PostgresCompatConn:
    """Thin wrapper giving psycopg connections a sqlite3-like execute() interface."""

    def __init__(self, raw_conn: Any) -> None:
        self._conn = raw_conn

    def execute(self, sql: str, params: Optional[Sequence[Any]] = None) -> Any:
        if params:
            return self._conn.execute(translate_placeholders(sql), tuple(params))
        return self._conn.execute(sql)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


def parse_json_value(raw: Any, default: Any = None) -> Any:
    """Safely parse a JSON text column or pass through an already-decoded JSONB value."""
    if raw is None or raw == "":
        return default
    if isinstance(raw, (dict, list)):
        return raw
    return json.loads(raw)


@contextmanager
def get_conn() -> Iterator[Union[sqlite3.Connection, _PostgresCompatConn]]:
    if is_postgres():
        import psycopg
        from psycopg.rows import dict_row

        raw_conn = psycopg.connect(_normalized_pg_url(), row_factory=dict_row, connect_timeout=10)
        conn = _PostgresCompatConn(raw_conn)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        return

    db_path = config.DATABASE_PATH
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with _LOCK, get_conn() as conn:
        if isinstance(conn, _PostgresCompatConn):
            for statement in SCHEMA_SQL.split(";"):
                stmt = statement.strip()
                if stmt:
                    conn.execute(stmt)
            for idx_stmt in INDEX_STATEMENTS:
                conn.execute(idx_stmt)
        else:
            conn.executescript(SCHEMA_SQL)
            for idx_stmt in INDEX_STATEMENTS:
                conn.execute(idx_stmt)


def log_audit(
    action: str,
    actor: str,
    entity_type: str = "",
    entity_id: str = "",
    details: str = "",
) -> None:
    with _LOCK, get_conn() as conn:
        conn.execute(
            """
            INSERT INTO audit_log (id, action, entity_type, entity_id, actor, details, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (new_id("aud"), action, entity_type, entity_id, actor, details, utc_now()),
        )


def row_to_public_user(row: Any) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "group": row["citizen_group"] or "",
        "profile": {
            "group": row["citizen_group"] or "",
            "domicile": row["domicile"] or "",
            "course": row["course"] or "",
            "income": row["income"] if row["income"] is not None else "",
            "marks": row["marks"] if row["marks"] is not None else "",
            "age": row["age"] if row["age"] is not None else "",
            "gender": row["gender"] or "",
            "category": row["category"] or "",
            "occupation": row["occupation"] or "",
            "is_disabled": bool(row["is_disabled"]) if row["is_disabled"] is not None else "",
            "land_acres": row["land_acres"] if row["land_acres"] is not None else "",
        },
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "isGuest": False,
    }


def list_db_schemes(status: Optional[str] = "published") -> List[Dict[str, Any]]:
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT id, status, data_json, reviewed_by, created_at, updated_at, published_at "
                "FROM schemes WHERE status = ? ORDER BY updated_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, status, data_json, reviewed_by, created_at, updated_at, published_at "
                "FROM schemes ORDER BY updated_at DESC"
            ).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        try:
            data = parse_json_value(r["data_json"])
            if not isinstance(data, dict):
                continue
        except (json.JSONDecodeError, TypeError):
            continue
        data["id"] = r["id"]
        data["_status"] = r["status"]
        data["_reviewed_by"] = r["reviewed_by"] or ""
        data["_updated_at"] = r["updated_at"]
        data["_published_at"] = r["published_at"]
        out.append(data)
    return out


def upsert_scheme(
    scheme: Dict[str, Any],
    status: str = "published",
    reviewed_by: str = "",
) -> Dict[str, Any]:
    now = utc_now()
    scheme_id = scheme["id"]
    clean = {k: v for k, v in scheme.items() if not k.startswith("_")}
    published_at = now if status == "published" else None
    with _LOCK, get_conn() as conn:
        existing = conn.execute(
            "SELECT id, published_at FROM schemes WHERE id = ?", (scheme_id,)
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE schemes
                SET status = ?, data_json = ?, reviewed_by = ?, updated_at = ?,
                    published_at = COALESCE(?, published_at)
                WHERE id = ?
                """,
                (status, json.dumps(clean, ensure_ascii=False), reviewed_by, now, published_at, scheme_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO schemes (id, status, data_json, reviewed_by, created_at, updated_at, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (scheme_id, status, json.dumps(clean, ensure_ascii=False), reviewed_by, now, now, published_at),
            )
    return clean


def list_db_exams(status: Optional[str] = "published") -> List[Dict[str, Any]]:
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT id, status, data_json, reviewed_by, created_at, updated_at, published_at "
                "FROM exams WHERE status = ? ORDER BY updated_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, status, data_json, reviewed_by, created_at, updated_at, published_at "
                "FROM exams ORDER BY updated_at DESC"
            ).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        try:
            data = parse_json_value(r["data_json"])
            if not isinstance(data, dict):
                continue
        except (json.JSONDecodeError, TypeError):
            continue
        data["id"] = r["id"]
        data["_status"] = r["status"]
        data["_reviewed_by"] = r["reviewed_by"] or ""
        data["_updated_at"] = r["updated_at"]
        data["_published_at"] = r["published_at"]
        out.append(data)
    return out


def upsert_exam(
    exam: Dict[str, Any],
    status: str = "published",
    reviewed_by: str = "",
) -> Dict[str, Any]:
    now = utc_now()
    exam_id = exam["id"]
    clean = {k: v for k, v in exam.items() if not k.startswith("_")}
    published_at = now if status == "published" else None
    with _LOCK, get_conn() as conn:
        existing = conn.execute("SELECT id, published_at FROM exams WHERE id = ?", (exam_id,)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE exams
                SET status = ?, data_json = ?, reviewed_by = ?, updated_at = ?,
                    published_at = COALESCE(?, published_at)
                WHERE id = ?
                """,
                (status, json.dumps(clean, ensure_ascii=False), reviewed_by, now, published_at, exam_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO exams (id, status, data_json, reviewed_by, created_at, updated_at, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (exam_id, status, json.dumps(clean, ensure_ascii=False), reviewed_by, now, now, published_at),
            )
    return clean
