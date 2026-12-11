"""F0: the repository must never be able to commit secrets or build output."""

import subprocess
from pathlib import Path

import pytest

import cellguard

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    "path",
    [".env", ".venv/x.py", "frontend/node_modules/a.js", "frontend/dist/index.html",
     "backend/__pycache__/a.pyc", "e2e/test-results/out.txt", ".coverage"],
)
def test_git_ignores_secrets_and_build_output(path: str) -> None:
    result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT, check=False)
    assert result.returncode == 0, f"{path} would be committed"


def test_package_declares_a_version() -> None:
    assert cellguard.__version__.count(".") == 2
