"""Parse a bank CSV export into ``Transaction`` objects using a ``BankProfile``."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .models import Transaction
from .profiles import BankProfile


def parse_amount(raw: str, profile: BankProfile) -> Decimal:
    """Convert a localized number such as ``-1.234,56`` into a Decimal."""
    text = raw.strip().replace(" ", "").replace(" ", "")
    for symbol in ("€", "$", "£", "EUR"):
        text = text.replace(symbol, "")
    if not text:
        return Decimal("0")
    if profile.thousands_separator:
        text = text.replace(profile.thousands_separator, "")
    if profile.decimal_separator != ".":
        text = text.replace(profile.decimal_separator, ".")
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Cannot parse amount '{raw}'") from exc


def _row_amount(row: dict[str, str], profile: BankProfile) -> Decimal:
    if profile.amount_column:
        amount = parse_amount(row[profile.amount_column], profile)
    else:
        debit = parse_amount(row.get(profile.debit_column or "", "") or "", profile)
        credit = parse_amount(row.get(profile.credit_column or "", "") or "", profile)
        # Banks usually show debits as positive numbers in their own column.
        amount = credit - abs(debit)
    return -amount if profile.invert_sign else amount


def read_transactions(
    path: str | Path, profile: BankProfile, account: str
) -> Iterator[Transaction]:
    """Yield the transactions contained in ``path``.

    Rows without a date (totals, empty lines, footers) are skipped silently.
    """
    with open(path, newline="", encoding=profile.encoding) as handle:
        for _ in range(profile.skip_rows):
            next(handle, None)
        reader = csv.DictReader(handle, delimiter=profile.delimiter)
        for line_no, row in enumerate(reader, start=profile.skip_rows + 2):
            raw_date = (row.get(profile.date_column) or "").strip()
            if not raw_date:
                continue
            try:
                when = datetime.strptime(raw_date, profile.date_format).date()
            except ValueError as exc:
                raise ValueError(f"{path}:{line_no}: bad date '{raw_date}'") from exc
            yield Transaction(
                date=when,
                amount=_row_amount(row, profile),
                description=(row.get(profile.description_column) or "").strip(),
                account=account,
            )
