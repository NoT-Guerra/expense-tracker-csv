"""Core data model."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Transaction:
    """A single bank movement. Negative amounts are expenses, positive are income."""

    date: date
    amount: Decimal
    description: str
    account: str
    category: str = field(default="Uncategorized", compare=False)

    @property
    def fingerprint(self) -> str:
        """Stable hash used to detect duplicates across overlapping imports.

        Two rows are considered the same movement when they share account, date,
        amount and normalized description. The category is deliberately excluded
        so that re-categorizing never creates duplicates.
        """
        normalized = " ".join(self.description.lower().split())
        key = f"{self.account}|{self.date.isoformat()}|{self.amount:.2f}|{normalized}"
        return hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]
