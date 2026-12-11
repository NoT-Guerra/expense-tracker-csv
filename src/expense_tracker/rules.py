"""Rule-based categorization.

Rules live in a YAML file and are evaluated top to bottom; the first match wins.

    rules:
      - category: Groceries
        match: ["esselunga", "conad", "coop"]
      - category: Salary
        match: ["stipendio", "salary"]
        min_amount: 0          # only positive movements

Patterns are case-insensitive regular expressions searched in the description.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path

import yaml

from .models import Transaction

UNCATEGORIZED = "Uncategorized"


@dataclass(frozen=True)
class Rule:
    category: str
    patterns: tuple[re.Pattern[str], ...]
    min_amount: Decimal | None = None
    max_amount: Decimal | None = None

    def matches(self, tx: Transaction) -> bool:
        if self.min_amount is not None and tx.amount < self.min_amount:
            return False
        if self.max_amount is not None and tx.amount > self.max_amount:
            return False
        return any(p.search(tx.description) for p in self.patterns)


def parse_rules(data: dict) -> list[Rule]:
    rules = []
    for i, item in enumerate(data.get("rules", [])):
        if "category" not in item or "match" not in item:
            raise ValueError(f"Rule #{i + 1} needs 'category' and 'match'")
        patterns = item["match"]
        if isinstance(patterns, str):
            patterns = [patterns]
        rules.append(
            Rule(
                category=item["category"],
                patterns=tuple(re.compile(p, re.IGNORECASE) for p in patterns),
                min_amount=_opt_decimal(item.get("min_amount")),
                max_amount=_opt_decimal(item.get("max_amount")),
            )
        )
    return rules


def load_rules(path: str | Path) -> list[Rule]:
    return parse_rules(yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {})


def categorize(tx: Transaction, rules: list[Rule]) -> Transaction:
    """Return a copy of ``tx`` with the category of the first matching rule."""
    for rule in rules:
        if rule.matches(tx):
            return replace(tx, category=rule.category)
    return replace(tx, category=UNCATEGORIZED)


def _opt_decimal(value: object) -> Decimal | None:
    return None if value is None else Decimal(str(value))
