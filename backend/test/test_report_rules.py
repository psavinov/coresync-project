"""Versioned report rules (I-02.05)."""
import ast
from pathlib import Path

from report import rules

SRC = Path(__file__).resolve().parents[1] / "src"
ENGINE_FILES = [SRC / "controller" / "report_controller.py", *(p for p in (SRC / "report").glob("*.py") if p.name != "rules.py")]


def test_rules_are_versioned_and_listed():
    assert rules.ALGORITHM_VERSION == "3.0"
    data = rules.as_dict()
    assert data["ALIGNED_BAND"] == 0.05 and data["STALE_AFTER_DAYS"] == 30 and data["DUE_SOON_DAYS"] == 14
    assert "as_dict" not in data and all(name.isupper() for name in data)


def test_no_magic_numbers_in_engine_code():
    """Only 0 and 1 (counting, empty checks) may appear as literals in comparisons and arithmetic."""
    offenders = []
    for path in ENGINE_FILES:
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, (ast.Compare, ast.BinOp)):
                for child in ast.walk(node):
                    if isinstance(child, ast.Constant) and isinstance(child.value, (int, float)) \
                            and not isinstance(child.value, bool) and child.value not in (0, 1):
                        offenders.append(f"{path.name}:{child.lineno} {child.value}")
    assert offenders == []
