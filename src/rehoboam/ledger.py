"""Append-only SQLite event ledger.

Nothing in the prediction engine can rewrite a past observation. Corrections are
new events, so every forecast can be reproduced from the evidence available then.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Iterable

from rehoboam.domain import EvidenceEvent, utc_now


class EventLedger:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    id TEXT NOT NULL UNIQUE,
                    kind TEXT NOT NULL,
                    observed_at TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    facts_json TEXT NOT NULL
                )
                """
            )
            db.execute("CREATE INDEX IF NOT EXISTS events_kind_idx ON events(kind)")

    def append(
        self,
        kind: str,
        facts: dict[str, Any],
        *,
        observed_at: str | None = None,
        source: str = "user",
        confidence: float = 1.0,
        event_id: str | None = None,
    ) -> EvidenceEvent:
        event = EvidenceEvent(
            id=event_id or uuid.uuid4().hex,
            kind=str(kind).strip(),
            observed_at=observed_at or utc_now(),
            recorded_at=utc_now(),
            source=str(source).strip() or "user",
            facts=dict(facts),
            confidence=max(0.0, min(1.0, float(confidence))),
        )
        if not event.kind:
            raise ValueError("Event kind cannot be empty.")
        with self._connect() as db:
            db.execute(
                """
                INSERT INTO events(id, kind, observed_at, recorded_at, source, confidence, facts_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.id,
                    event.kind,
                    event.observed_at,
                    event.recorded_at,
                    event.source,
                    event.confidence,
                    json.dumps(event.facts, ensure_ascii=False, sort_keys=True),
                ),
            )
        return event

    def events(self, *, kinds: Iterable[str] | None = None) -> list[EvidenceEvent]:
        requested = tuple(str(kind) for kind in (kinds or ()))
        query = "SELECT * FROM events"
        params: tuple[Any, ...] = ()
        if requested:
            placeholders = ",".join("?" for _ in requested)
            query += f" WHERE kind IN ({placeholders})"
            params = requested
        query += " ORDER BY sequence ASC"
        with self._connect() as db:
            rows = db.execute(query, params).fetchall()
        return [
            EvidenceEvent(
                id=row["id"],
                kind=row["kind"],
                observed_at=row["observed_at"],
                recorded_at=row["recorded_at"],
                source=row["source"],
                confidence=float(row["confidence"]),
                facts=json.loads(row["facts_json"]),
            )
            for row in rows
        ]

    def count(self) -> int:
        with self._connect() as db:
            row = db.execute("SELECT COUNT(*) AS n FROM events").fetchone()
        return int(row["n"])

