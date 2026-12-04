import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from standard_harness.tools import commands


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # replace the real workspace with an empty temporary folder
    monkeypatch.setattr(commands, "WORKSPACE", tmp_path.resolve())
    return tmp_path.resolve()


@pytest.fixture
def project(workspace: Path) -> Path:
    # create a small fake project (proj/src/main.py and proj/README.md)
    # inside the fake workspace
    fake_project = workspace / "proj"
    (fake_project / "src").mkdir(parents=True)
    (fake_project / "src" / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (fake_project / "README.md").write_text("# Proj\n", encoding="utf-8")
    return fake_project


@pytest.fixture
def python_project(project: Path) -> Path:
    # initialize the fake project as a python project (with pyproject.toml)
    (project / "pyproject.toml").write_text("", encoding="utf-8")
    return project


def test_run_command(tmp_path: Path) -> None:
    # run_command runs a command in the folder and captures its output as text
    result = commands.run_command([sys.executable, "-c", "print('hello')"], tmp_path)
    assert result.stdout == "hello\n"


def test_run_command_timeout(tmp_path: Path) -> None:
    # run_command timeout
    with pytest.raises(subprocess.TimeoutExpired):
        commands.run_command(
            [sys.executable, "-c", "import time; time.sleep(5)"], tmp_path, timeout=1
        )


def test_run_tests_pass(project: Path) -> None:
    # create a test that pass
    (project / "test_main.py").write_text(
        "def test_ok():\n assert 1 + 1 == 2\n", encoding="utf-8"
    )
    assert commands.run_tests("proj").startswith("1 passed")


def test_run_tests_fail(project: Path) -> None:
    # one test fail
    (project / "test_main.py").write_text(
        "def test_bad():\n assert 1 == 2\n", encoding="utf-8"
    )
    assert commands.run_tests("proj").startswith("1 failed")


def test_run_lint(project: Path) -> None:
    # lint run with no problems
    assert commands.run_lint("proj") == "No problems with lint"


def test_run_lint_formats_code(project: Path) -> None:
    # badly formatted code is fixed by ruff format
    bad = project / "src" / "calc.py"
    bad.write_text("def a() -> int:\n    return 1\ndef b() -> int:\n    return 2\n")
    commands.run_lint("proj")
    assert bad.read_text() == (
        "def a() -> int:\n    return 1\n\n\ndef b() -> int:\n    return 2\n"
    )


def test_run_lint_mypy_error(project: Path) -> None:
    #  mypy error
    (project / "src" / "bad.py").write_text('x: int = "not an int"\n', encoding="utf-8")
    assert commands.run_lint("proj").startswith("1 problems (0 ruff, 1 mypy)")


def test_run_sync_not_python(project: Path) -> None:
    # a folder without pyproject.toml is not supported
    assert commands.run_sync("proj") == (
        "Sync failed: not a Python project (no pyproject.toml)."
    )


def test_run_sync(python_project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a command that succeeds returns Sync OK
    monkeypatch.setattr(commands, "SYNC_COMMAND", [sys.executable, "-c", "pass"])
    assert commands.run_sync("proj") == "Sync OK"


def test_run_sync_command_fails(
    python_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a command that fails returns Sync failed with the command
    fake = [sys.executable, "-c", "raise SystemExit(1)"]
    monkeypatch.setattr(commands, "SYNC_COMMAND", fake)
    assert commands.run_sync("proj").startswith("Sync failed in")


def test_run_sync_not_installed(
    python_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # python project when uv is not installed
    monkeypatch.setattr(
        shutil, "which", lambda name: None
    )  # pretend no program is installed
    assert commands.run_sync("proj") == "Sync failed: 'uv' not installed."


def test_run_build_not_python(project: Path) -> None:
    # a folder without pyproject.toml is not supported
    assert commands.run_build("proj") == (
        "Build failed: not a Python project (no pyproject.toml)."
    )


def test_run_build(python_project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a command that succeeds returns Build OK
    monkeypatch.setattr(commands, "BUILD_COMMAND", [sys.executable, "-c", "pass"])
    assert commands.run_build("proj") == "Build OK"


def test_run_build_command_fails(
    python_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a command that fails returns Build failed with the command
    fake = [sys.executable, "-c", "raise SystemExit(1)"]
    monkeypatch.setattr(commands, "BUILD_COMMAND", fake)
    assert commands.run_build("proj").startswith("Build failed in")
