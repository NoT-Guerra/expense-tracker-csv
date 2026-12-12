from datetime import date
from decimal import Decimal

from expense_tracker.models import Transaction
from expense_tracker.report import monthly_summaries, plot_report
from expense_tracker.storage import Store


def make(day: int, amount: str, desc: str, cat: str, month: int = 1) -> Transaction:
    return Transaction(date(2026, month, day), Decimal(amount), desc, "main", cat)


def test_duplicates_are_skipped(tmp_path):
    rows = [make(1, "-10", "Lidl", "Groceries"), make(2, "-5", "Bar", "Restaurants")]
    with Store(tmp_path / "t.db") as store:
        assert store.add_many(rows) == (2, 0)
        # Overlapping re-import, with different whitespace/case in the description
        again = [make(1, "-10", "  LIDL ", "Groceries"), make(3, "-7", "Coop", "Groceries")]
        assert store.add_many(again) == (1, 1)
        assert len(store.all()) == 3


def test_amounts_roundtrip_exactly(tmp_path):
    with Store(tmp_path / "t.db") as store:
        store.add_many([make(1, "-0.10", "a", "x"), make(1, "-0.20", "b", "x")])
        assert sum(t.amount for t in store.all()) == Decimal("-0.30")


def test_month_filter_and_recategorize(tmp_path):
    with Store(tmp_path / "t.db") as store:
        store.add_many(
            [
                make(1, "-10", "Lidl", "Uncategorized"),
                make(1, "-10", "Lidl", "Uncategorized", month=2),
            ]
        )
        assert len(store.all("2026-02")) == 1
        changed = store.recategorize(
            lambda t: Transaction(t.date, t.amount, t.description, t.account, "Groceries")
        )
        assert changed == 2
        assert {t.category for t in store.all()} == {"Groceries"}


def test_monthly_summary_ignores_transfers(tmp_path):
    txs = [
        make(27, "1700", "Salary", "Salary"),
        make(1, "-550", "Rent", "Rent"),
        make(5, "-50", "Lidl", "Groceries"),
        make(15, "-150", "Card repayment", "Transfer"),
        make(3, "-20", "Lidl", "Groceries", month=2),
    ]
    jan, feb = monthly_summaries(txs)
    assert jan.income == Decimal("1700")
    assert jan.expenses == Decimal("600")
    assert list(jan.by_category) == ["Rent", "Groceries"]
    assert round(jan.savings_rate, 3) == round(1100 / 1700, 3)
    assert feb.income == 0 and feb.savings_rate == 0.0

    written = plot_report([jan, feb], tmp_path / "out")
    assert all(p.exists() for p in written) and len(written) == 2
