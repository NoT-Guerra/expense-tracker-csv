from datetime import date
from decimal import Decimal

from expense_tracker.models import Transaction
from expense_tracker.rules import categorize, load_rules, parse_rules


def tx(desc: str, amount: str) -> Transaction:
    return Transaction(date(2026, 1, 1), Decimal(amount), desc, "main")


def test_first_match_wins(rules_path):
    rules = load_rules(rules_path)
    assert categorize(tx("ESSELUNGA CESENA", "-30"), rules).category == "Groceries"
    assert categorize(tx("Spotify AB", "-10.99"), rules).category == "Subscriptions"
    assert categorize(tx("Something unknown", "-1"), rules).category == "Uncategorized"


def test_amount_bounds():
    rules = parse_rules({"rules": [{"category": "Salary", "match": "acme", "min_amount": 0}]})
    assert categorize(tx("ACME payroll", "1500"), rules).category == "Salary"
    # A refund to ACME is not salary
    assert categorize(tx("ACME payroll", "-20"), rules).category == "Uncategorized"


def test_category_does_not_change_fingerprint(rules_path):
    original = tx("LIDL", "-12.50")
    assert categorize(original, load_rules(rules_path)).fingerprint == original.fingerprint
