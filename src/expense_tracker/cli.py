"""Command line interface: ``expenses import | report | list | recategorize``."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .importer import read_transactions
from .profiles import find_profile
from .report import monthly_summaries, plot_report
from .rules import categorize, load_rules
from .storage import Store

app = typer.Typer(add_completion=False, help="Local-first expense tracker for bank CSV exports.")
console = Console()

DbOpt = typer.Option(Path("expenses.db"), "--db", help="SQLite database file.")
RulesOpt = typer.Option(Path("rules.yaml"), "--rules", help="Categorization rules (YAML).")


@app.command("import")
def import_csv(
    files: list[Path] = typer.Argument(..., exists=True, help="CSV exports to import."),
    bank: str = typer.Option(..., "--bank", "-b", help="Profile name or path to a YAML file."),
    account: str = typer.Option(None, "--account", "-a", help="Account label (default: bank)."),
    profiles_dir: Path = typer.Option(Path("profiles"), help="Directory with bank profiles."),
    db: Path = DbOpt,
    rules: Path = RulesOpt,
) -> None:
    """Import one or more CSV files, categorizing and de-duplicating them."""
    profile = find_profile(bank, profiles_dir)
    rule_set = load_rules(rules) if rules.exists() else []
    label = account or profile.name
    with Store(db) as store:
        for path in files:
            txs = [categorize(t, rule_set) for t in read_transactions(path, profile, label)]
            inserted, skipped = store.add_many(txs)
            console.print(
                f"[bold]{path.name}[/]: {inserted} new, [dim]{skipped} duplicates skipped[/]"
            )


@app.command("list")
def list_cmd(
    month: str = typer.Option(None, "--month", "-m", help="Filter by month, e.g. 2026-03."),
    category: str = typer.Option(None, "--category", "-c"),
    db: Path = DbOpt,
) -> None:
    """Show stored transactions."""
    with Store(db) as store:
        txs = store.all(month)
    if category:
        txs = [t for t in txs if t.category.lower() == category.lower()]
    table = Table("Date", "Account", "Description", "Category", "Amount")
    for t in txs:
        color = "green" if t.amount >= 0 else "red"
        table.add_row(
            str(t.date), t.account, t.description, t.category, f"[{color}]{t.amount:,.2f}[/]"
        )
    console.print(table)


@app.command()
def report(
    db: Path = DbOpt,
    out: Path = typer.Option(Path("reports"), "--out", "-o", help="Where to write charts."),
    charts: bool = typer.Option(True, help="Also write PNG charts."),
) -> None:
    """Print a monthly summary and write charts."""
    with Store(db) as store:
        summaries = monthly_summaries(store.all())
    if not summaries:
        console.print("[yellow]No transactions yet. Run 'expenses import' first.[/]")
        raise typer.Exit(1)
    table = Table("Month", "Income", "Expenses", "Net", "Savings", "Top category")
    for s in summaries:
        top = next(iter(s.by_category.items()), ("-", 0))
        table.add_row(
            s.month,
            f"{s.income:,.2f}",
            f"{s.expenses:,.2f}",
            f"{s.net:,.2f}",
            f"{s.savings_rate:.0%}",
            f"{top[0]} ({top[1]:,.0f})",
        )
    console.print(table)
    if charts:
        for path in plot_report(summaries, out):
            console.print(f"Chart written to [cyan]{path}[/]")


@app.command()
def recategorize(db: Path = DbOpt, rules: Path = RulesOpt) -> None:
    """Re-apply the rules to every stored transaction (after editing rules.yaml)."""
    rule_set = load_rules(rules)
    with Store(db) as store:
        changed = store.recategorize(lambda t: categorize(t, rule_set))
    console.print(f"{changed} transactions re-categorized.")


if __name__ == "__main__":
    app()
