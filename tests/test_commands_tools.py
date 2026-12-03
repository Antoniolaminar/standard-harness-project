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


def test_run_command(tmp_path: Path) -> None:
    result = commands.run_command([sys.executable, "-c", "print('hello')"], tmp_path)
    assert result.stdout == "hello\n"


def test_run_command_timeout(tmp_path: Path) -> None:
    with pytest.raises(subprocess.TimeoutExpired):
        commands.run_command(
            [sys.executable, "-c", "import time; time.sleep(5)"], tmp_path, timeout=1
        )


def test_run_tests_pass(project: Path) -> None:
    (project / "test_main.py").write_text(
        "def test_ok():\n assert 1 + 1 == 2\n", encoding="utf-8"
    )
    assert commands.run_tests("proj").startswith("1 passed")


def test_run_tests_fail(project: Path) -> None:
    (project / "test_main.py").write_text(
        "def test_bad():\n assert 1 == 2\n", encoding="utf-8"
    )
    assert commands.run_tests("proj").startswith("1 failed")


def test_run_lint(project: Path) -> None:
    assert commands.run_lint("proj") == "No problems with lint"


def test_run_lint_mypy_error(project: Path) -> None:
    (project / "src" / "bad.py").write_text('x: int = "not an int"\n', encoding="utf-8")
    assert commands.run_lint("proj").startswith("1 problems (0 ruff, 1 mypy)")


def test_run_sync_unknown_project(project: Path) -> None:
    # a folder without pyproject.toml, package.json, ... is not supported
    assert commands.run_sync("proj").startswith("Sync failed: unknown project type")


def test_run_sync(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a command that succeeds returns Sync OK
    # (README.md is used as marker and python as a fake install command)
    fake = {"README.md": [[sys.executable, "-c", "pass"]]}
    monkeypatch.setattr(commands, "SYNC_COMMANDS", fake)
    assert commands.run_sync("proj") == "Sync OK"


def test_run_sync_command_fails(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a command that fails returns Sync failed with the command
    fake = {"README.md": [[sys.executable, "-c", "raise SystemExit(1)"]]}
    monkeypatch.setattr(commands, "SYNC_COMMANDS", fake)
    assert commands.run_sync("proj").startswith("Sync failed in")


def test_run_sync_not_installed(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # rust project (cargo.toml) when cargo is not installed
    # returns an error without running anything
    (project / "Cargo.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(
        shutil, "which", lambda name: None
    )  # pretend no program is installed
    assert commands.run_sync("proj") == "Sync failed: 'cargo' not installed."


def test_run_build_unknown_project(project: Path) -> None:
    # a folder without pyproject.toml, package.json, ... is not supported
    assert commands.run_build("proj").startswith("Build failed: unknown project type")


def test_run_build(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a command that succeeds returns Build OK
    fake = {"README.md": [[sys.executable, "-c", "pass"]]}
    monkeypatch.setattr(commands, "BUILD_COMMANDS", fake)
    assert commands.run_build("proj") == "Build OK"


def test_run_build_command_fails(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a command that fails returns Build failed with the command
    fake = {"README.md": [[sys.executable, "-c", "raise SystemExit(1)"]]}
    monkeypatch.setattr(commands, "BUILD_COMMANDS", fake)
    assert commands.run_build("proj").startswith("Build failed in")
