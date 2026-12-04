from pathlib import Path

from standard_harness.config import WORKSPACE

PYTHON_CI_TEMPLATE = """\
name: CI

on:
  push:
  pull_request:

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
        with:
          enable-cache: true
      - run: uv sync
      - run: uv run ruff format --check .
      - run: uv run ruff check .
      - run: uv run mypy
      - run: uv run pytest
"""


def ci_setup(project_path: str) -> str:
    # create .github/workflows/ci.yml for a Python project
    workspace = WORKSPACE.resolve()
    path = (workspace / project_path.lstrip("/")).resolve()
    if not path.is_relative_to(workspace) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    if not (path / "pyproject.toml").is_file():
        return "Error: unsupported project type. Expected 'pyproject.toml'."

    workflow: Path = path / ".github" / "workflows" / "ci.yml"
    if workflow.exists():
        return "CI already set up: .github/workflows/ci.yml exists (not overwritten)."

    workflow.parent.mkdir(parents=True, exist_ok=True)
    workflow.write_text(PYTHON_CI_TEMPLATE, encoding="utf-8")
    return "CI created for a python project: .github/workflows/ci.yml"
