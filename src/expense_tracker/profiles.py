"""Bank profiles: describe how a given bank formats its CSV export.

Every bank exports statements differently (separator, date format, decimal
comma, a single signed amount column or separate debit/credit columns...).
A profile is a small YAML file that captures those differences so that the
importer itself stays generic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class BankProfile:
    name: str
    date_column: str
    date_format: str
    description_column: str
    delimiter: str = ","
    encoding: str = "utf-8"
    decimal_separator: str = "."
    thousands_separator: str = ""
    skip_rows: int = 0
    # Either a single signed amount column...
    amount_column: str | None = None
    # ...or separate debit (money out) and credit (money in) columns.
    debit_column: str | None = None
    credit_column: str | None = None
    invert_sign: bool = False

    def __post_init__(self) -> None:
        single = self.amount_column is not None
        split = self.debit_column is not None or self.credit_column is not None
        if single == split:
            raise ValueError(
                f"Profile '{self.name}': set either 'amount_column' or "
                "'debit_column'/'credit_column', not both or neither."
            )


def load_profile(path: str | Path) -> BankProfile:
    """Load a bank profile from a YAML file."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: profile must be a YAML mapping")
    return BankProfile(**data)


def find_profile(name_or_path: str, profiles_dir: str | Path = "profiles") -> BankProfile:
    """Resolve a profile given either a file path or a name inside ``profiles_dir``."""
    candidate = Path(name_or_path)
    if candidate.suffix in {".yml", ".yaml"} and candidate.exists():
        return load_profile(candidate)
    for ext in (".yaml", ".yml"):
        path = Path(profiles_dir) / f"{name_or_path}{ext}"
        if path.exists():
            return load_profile(path)
    raise FileNotFoundError(f"No bank profile named '{name_or_path}' in {profiles_dir}/")
