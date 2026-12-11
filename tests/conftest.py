from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def profiles_dir() -> Path:
    return ROOT / "profiles"


@pytest.fixture
def rules_path() -> Path:
    return ROOT / "rules.yaml"
