"""Monthly aggregation and charts."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .models import Transaction


@dataclass
class MonthSummary:
    month: str
    income: Decimal
    expenses: Decimal  # positive number
    by_category: dict[str, Decimal]  # expenses per category, positive numbers

    @property
    def net(self) -> Decimal:
        return self.income - self.expenses

    @property
    def savings_rate(self) -> float:
        return float(self.net / self.income) if self.income else 0.0


def monthly_summaries(txs: list[Transaction]) -> list[MonthSummary]:
    """Group transactions by calendar month."""
    buckets: dict[str, list[Transaction]] = defaultdict(list)
    for tx in txs:
        buckets[tx.date.strftime("%Y-%m")].append(tx)

    result = []
    for month in sorted(buckets):
        income = Decimal(0)
        expenses = Decimal(0)
        by_cat: dict[str, Decimal] = defaultdict(Decimal)
        for tx in buckets[month]:
            if tx.category == "Transfer":
                continue  # moving money between own accounts is neither income nor spend
            if tx.amount >= 0:
                income += tx.amount
            else:
                expenses += -tx.amount
                by_cat[tx.category] += -tx.amount
        result.append(
            MonthSummary(
                month,
                income,
                expenses,
                dict(sorted(by_cat.items(), key=lambda kv: kv[1], reverse=True)),
            )
        )
    return result


def plot_report(summaries: list[MonthSummary], out_dir: str | Path) -> list[Path]:
    """Write two PNG charts (monthly cash flow + category breakdown) to ``out_dir``."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    months = [s.month for s in summaries]
    written = []

    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = range(len(months))
    ax.bar(
        [i - 0.2 for i in x],
        [float(s.income) for s in summaries],
        0.4,
        label="Income",
        color="#2a9d8f",
    )
    ax.bar(
        [i + 0.2 for i in x],
        [float(s.expenses) for s in summaries],
        0.4,
        label="Expenses",
        color="#e76f51",
    )
    ax.plot(list(x), [float(s.net) for s in summaries], color="#264653", marker="o", label="Net")
    ax.set_xticks(list(x), months, rotation=45, ha="right")
    ax.set_ylabel("EUR")
    ax.set_title("Monthly cash flow")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    path = out / "cash_flow.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    written.append(path)

    totals: dict[str, Decimal] = defaultdict(Decimal)
    for s in summaries:
        for cat, value in s.by_category.items():
            totals[cat] += value
    if totals:
        cats = sorted(totals, key=lambda c: totals[c])
        fig, ax = plt.subplots(figsize=(8, 0.45 * len(cats) + 1.2))
        ax.barh(cats, [float(totals[c]) for c in cats], color="#457b9d")
        ax.set_xlabel("EUR")
        ax.set_title("Spending by category (whole period)")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        path = out / "by_category.png"
        fig.savefig(path, dpi=120)
        plt.close(fig)
        written.append(path)
    return written
