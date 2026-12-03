import subprocess
import sys
from pathlib import Path

import pytest

from standard_harness.tools import commands, project


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # replace the real workspace with an empty temporary folder
    monkeypatch.setattr(project, "WORKSPACE", tmp_path.resolve())
    monkeypatch.setattr(commands, "WORKSPACE", tmp_path.resolve())
    return tmp_path.resolve()


def test_new_project_success_message(workspace: Path) -> None:
    # creating a project returns a success message
    assert project.new_project("calc").startswith("Project 'calc' created")


def test_new_project_creates_files(workspace: Path) -> None:
    # every file of the template is created, with __package__ replaced
    project.new_project("calc")
    created = workspace / "calc"
    for file in [
        "pyproject.toml",
        ".python-version",
        ".gitignore",
        ".pre-commit-config.yaml",
        ".github/workflows/ci.yml",
        "README.md",
        "src/calc/__init__.py",
        "src/calc/__main__.py",
        "src/calc/main.py",
        "tests/test_main.py",
    ]:
        assert (created / file).is_file(), file


def test_new_project_replaces_placeholders(workspace: Path) -> None:
    # {{name}} is replaced inside the files and __name__ in the folder names
    project.new_project("my_calc")
    created = workspace / "my_calc"
    assert 'name = "my_calc"' in (created / "pyproject.toml").read_text("utf-8")
    assert (created / "src" / "my_calc" / "main.py").is_file()
    test_file = (created / "tests" / "test_main.py").read_text("utf-8")
    assert "from my_calc.main import add" in test_file
    assert "{{" not in test_file


def test_new_project_runs_as_module(workspace: Path) -> None:
    # `python -m <name>` runs the __main__.py of the template
    project.new_project("calc")
    result = subprocess.run(
        [sys.executable, "-m", "calc"],
        cwd=workspace / "calc" / "src",
        capture_output=True,
        text=True,
    )
    assert result.stdout == "2 + 3 = 5\n"


def test_new_project_creates_lock(workspace: Path) -> None:
    # uv.lock is generated, so the CI can use 'uv sync --locked'
    project.new_project("calc")
    assert (workspace / "calc" / "uv.lock").is_file()


def test_new_project_already_exists(workspace: Path) -> None:
    # a project with the same name can't be created twice
    (workspace / "calc").mkdir()
    assert project.new_project("calc") == "Error: project 'calc' already exists."


@pytest.mark.parametrize(
    "bad_name", ["../evil", "My Project", "1calc", "", "calc/x", "my-calc"]
)
def test_new_project_invalid_name(workspace: Path, bad_name: str) -> None:
    # names with spaces, uppercase, '/', '-' or '..' are refused
    # and nothing is created
    assert project.new_project(bad_name).startswith("Error: invalid name")
    assert list(workspace.iterdir()) == []


def test_new_project_tests_pass(workspace: Path) -> None:
    # the example test of the template passes with run_tests
    project.new_project("calc")
    assert commands.run_tests("calc").startswith("1 passed")


def test_new_project_lint_clean(workspace: Path) -> None:
    # the template code has no ruff or mypy problems
    project.new_project("calc")
    assert commands.run_lint("calc") == "No problems with lint"


def test_new_project_creates_agents_md(workspace: Path) -> None:
    # any created project must have an AGENTS.md file
    project.new_project("demo")
    content = (workspace / "demo" / "AGENTS.md").read_text(encoding="utf-8")
    assert "uv run pytest" in content
    assert "{{name}}" not in content
