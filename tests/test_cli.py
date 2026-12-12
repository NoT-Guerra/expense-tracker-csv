import sys
from pathlib import Path

from typer.testing import CliRunner

from expense_tracker.cli import app

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_sample_data import generate  # noqa: E402


def test_end_to_end(tmp_path):
    generate(2, tmp_path)
    db = tmp_path / "e.db"
    runner = CliRunner()
    common = [
        "--db",
        str(db),
        "--rules",
        str(ROOT / "rules.yaml"),
        "--profiles-dir",
        str(ROOT / "profiles"),
    ]
    res = runner.invoke(
        app, ["import", str(tmp_path / "demo_bank_it.csv"), "-b", "demo_bank_it", *common]
    )
    assert res.exit_code == 0, res.output
    # Importing the same file twice adds nothing
    res = runner.invoke(
        app, ["import", str(tmp_path / "demo_bank_it.csv"), "-b", "demo_bank_it", *common]
    )
    assert "0 new" in res.output

    res = runner.invoke(app, ["report", "--db", str(db), "--out", str(tmp_path / "rep")])
    assert res.exit_code == 0, res.output
    assert (tmp_path / "rep" / "cash_flow.png").exists()
