"""ctbodycomp._features must stay identical to the study code in scripts/2_measurement/extract.py."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _defs(path):
    tree = ast.parse(path.read_text())
    return {n.name: ast.dump(n) for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_functions_identical():
    pkg = _defs(ROOT / "src" / "ctbodycomp" / "_features.py")
    study = _defs(ROOT / "scripts" / "2_measurement" / "extract.py")
    for name, body in pkg.items():
        assert study[name] == body, name
