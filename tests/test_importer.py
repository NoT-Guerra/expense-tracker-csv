from decimal import Decimal

import pytest

from expense_tracker.importer import parse_amount, read_transactions
from expense_tracker.profiles import BankProfile, find_profile


def test_parse_italian_amount(profiles_dir):
    profile = find_profile("demo_bank_it", profiles_dir)
    assert parse_amount("-1.234,56", profile) == Decimal("-1234.56")
    assert parse_amount("12,00 €", profile) == Decimal("12.00")


def test_read_italian_csv(tmp_path, profiles_dir):
    csv_file = tmp_path / "bank.csv"
    csv_file.write_text(
        "Data contabile;Data valuta;Descrizione;Importo\n"
        "01/02/2026;01/02/2026;ESSELUNGA CESENA;-45,30\n"
        ";;Saldo finale;1.000,00\n"
        "27/02/2026;27/02/2026;STIPENDIO ACME;1.700,00\n",
        encoding="utf-8",
    )
    txs = list(read_transactions(csv_file, find_profile("demo_bank_it", profiles_dir), "main"))
    assert len(txs) == 2  # the footer row without date is skipped
    assert txs[0].amount == Decimal("-45.30")
    assert txs[1].amount == Decimal("1700.00")
    assert txs[0].date.month == 2


def test_debit_credit_columns(tmp_path, profiles_dir):
    csv_file = tmp_path / "card.csv"
    csv_file.write_text(
        "Transaction Date,Merchant,Debit,Credit\n"
        "2026-03-04,Spotify AB,10.99,\n"
        "2026-03-15,Card repayment,,150.00\n",
        encoding="utf-8",
    )
    txs = list(read_transactions(csv_file, find_profile("demo_card_en", profiles_dir), "card"))
    assert [t.amount for t in txs] == [Decimal("-10.99"), Decimal("150.00")]


def test_profile_requires_exactly_one_amount_style():
    with pytest.raises(ValueError):
        BankProfile(name="x", date_column="d", date_format="%Y", description_column="x")
    with pytest.raises(ValueError):
        BankProfile(
            name="x",
            date_column="d",
            date_format="%Y",
            description_column="x",
            amount_column="a",
            debit_column="b",
        )


def test_bad_date_reports_line(tmp_path, profiles_dir):
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text("Data contabile;Data valuta;Descrizione;Importo\n2026-01-01;;x;1\n")
    with pytest.raises(ValueError, match="bad.csv:2"):
        list(read_transactions(csv_file, find_profile("demo_bank_it", profiles_dir), "main"))
