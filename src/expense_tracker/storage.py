"""SQLite persistence with duplicate detection."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from pathlib import Path

from .models import Transaction

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    fingerprint TEXT    NOT NULL UNIQUE,
    date        TEXT    NOT NULL,
    amount_cents INTEGER NOT NULL,
    description TEXT    NOT NULL,
    account     TEXT    NOT NULL,
    category    TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tx_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_tx_category ON transactions(category);
"""


class Store:
    """Thin wrapper around a SQLite database of transactions.

    Amounts are stored as integer cents to avoid floating point drift.
    """

    def __init__(self, path: str | Path = "expenses.db") -> None:
        self.conn = sqlite3.connect(str(path))
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def add_many(self, txs: Iterable[Transaction]) -> tuple[int, int]:
        """Insert transactions, skipping duplicates. Returns (inserted, skipped)."""
        inserted = skipped = 0
        with self.conn:
            for tx in txs:
                cur = self.conn.execute(
                    "INSERT OR IGNORE INTO transactions "
                    "(fingerprint, date, amount_cents, description, account, category) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        tx.fingerprint,
                        tx.date.isoformat(),
                        int((tx.amount * 100).to_integral_value()),
                        tx.description,
                        tx.account,
                        tx.category,
                    ),
                )
                if cur.rowcount:
                    inserted += 1
                else:
                    skipped += 1
        return inserted, skipped

    def all(self, month: str | None = None) -> list[Transaction]:
        """Return every transaction, optionally filtered by month (``YYYY-MM``)."""
        query = "SELECT date, amount_cents, description, account, category FROM transactions"
        params: tuple = ()
        if month:
            query += " WHERE substr(date, 1, 7) = ?"
            params = (month,)
        query += " ORDER BY date, id"
        return [
            Transaction(
                date=date.fromisoformat(d),
                amount=Decimal(cents) / 100,
                description=desc,
                account=acc,
                category=cat,
            )
            for d, cents, desc, acc, cat in self.conn.execute(query, params)
        ]

    def recategorize(self, categorize_fn) -> int:
        """Apply ``categorize_fn`` to every stored row; returns how many changed."""
        changed = 0
        with self.conn:
            for tx in self.all():
                new = categorize_fn(tx)
                if new.category != tx.category:
                    self.conn.execute(
                        "UPDATE transactions SET category = ? WHERE fingerprint = ?",
                        (new.category, tx.fingerprint),
                    )
                    changed += 1
        return changed
