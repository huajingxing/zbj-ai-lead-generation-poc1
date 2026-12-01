"""SQLite persistence for channel records and their reviewed source observations."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime


_SCHEMA = """
CREATE TABLE IF NOT EXISTS dataset (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    kind TEXT NOT NULL CHECK (kind IN ('observed', 'synthetic'))
);
CREATE TABLE IF NOT EXISTS leads (
    lead_id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    source_record_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    enterprise_name TEXT,
    location TEXT,
    budget_min TEXT,
    budget_max TEXT,
    published_at TEXT,
    url TEXT NOT NULL,
    discovered_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'discovered',
    UNIQUE (source, source_record_id)
);
CREATE TABLE IF NOT EXISTS evidence (
    evidence_id INTEGER PRIMARY KEY,
    lead_id INTEGER NOT NULL REFERENCES leads(lead_id),
    source_url TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE (lead_id, source_url, payload)
);
"""


@contextmanager
def open_database(path, kind):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(_SCHEMA)
        with connection:
            connection.execute("INSERT OR IGNORE INTO dataset VALUES (1, ?)", (kind,))
            existing = connection.execute("SELECT kind FROM dataset").fetchone()[0]
            if existing != kind:
                raise ValueError(f"Selected database contains {existing} records")
            yield connection
    finally:
        connection.close()


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def save_lead(connection, record, row):
    saved_at = now()
    lead_id = connection.execute(
        """
        INSERT INTO leads (
            source, source_record_id, title, description, enterprise_name,
            location, budget_min, budget_max, published_at, url, discovered_at
        ) VALUES (
            :source, :source_record_id, :title, :description, :enterprise_name,
            :location, :budget_min, :budget_max, :published_at, :url, :discovered_at
        )
        ON CONFLICT (source, source_record_id) DO UPDATE SET
            title = excluded.title,
            description = coalesce(excluded.description, leads.description),
            enterprise_name = coalesce(excluded.enterprise_name, leads.enterprise_name),
            location = coalesce(excluded.location, leads.location),
            budget_min = excluded.budget_min,
            budget_max = excluded.budget_max,
            published_at = coalesce(excluded.published_at, leads.published_at),
            url = excluded.url
        RETURNING lead_id
        """,
        {**record, "discovered_at": saved_at},
    ).fetchone()[0]
    connection.execute(
        """INSERT INTO evidence (lead_id, source_url, captured_at, payload)
        VALUES (?, ?, ?, ?) ON CONFLICT (lead_id, source_url, payload) DO NOTHING""",
        (lead_id, record["url"], saved_at, json.dumps(row, ensure_ascii=False, sort_keys=True)),
    )
    return lead_id
