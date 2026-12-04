import subprocess
import sys
from pathlib import Path

import pytest

from standard_harness.tools import git


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # replace the real workspace with an empty temporary folder
    monkeypatch.setattr(git, "WORKSPACE", tmp_path.resolve())
    return tmp_path.resolve()


@pytest.fixture
def project(workspace: Path) -> Path:
    # create a small fake git project (proj/src/main.py and proj/README.md)
    # inside the fake workspace
    fake_project = workspace / "proj"
    (fake_project / "src").mkdir(parents=True)
    (fake_project / "src" / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (fake_project / "README.md").write_text("#Proj\n", encoding="utf-8")
    return fake_project


@pytest.fixture
def git_project(project: Path) -> Path:
    # create a git project with initial commit
    def run(*args: str) -> None:
        subprocess.run(["git", *args], cwd=project, check=True, capture_output=True)

    run("init", "-b", "main")
    run("config", "user.email", "test@test.com")
    run("config", "user.name", "Test")
    run("add", "-A")
    run("commit", "-m", "creation")
    return project


def fake_input(monkeypatch: pytest.MonkeyPatch, *answers: str) -> None:
    # simulate user input
    inputs = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))


def test_git_status_clean(git_project: Path) -> None:
    # no changes in project
    assert git.git_status("proj") == "No changes: working tree clean."


def test_git_status_fail(project: Path) -> None:
    # git status fail
    assert (git.git_status("proj")).startswith("Git error:")


def test_git_status_changes(git_project: Path) -> None:
    # git status change after changing project
    (git_project / "README.md").write_text("#test\n", encoding="utf-8")
    assert git.git_status("proj") == "M README.md"


def test_git_switch_pass(git_project: Path) -> None:
    # switch was successful
    assert git.git_switch("proj", "test_branch") == "The switch was successful"


def test_git_switch_fail(project: Path) -> None:
    # error when switching
    assert git.git_switch("proj", "test_branch").startswith("Git error:")


def test_git_commit_clean(git_project: Path) -> None:
    # nothing to commit
    assert (
        git.git_commit("proj", "commit message")
        == "No changes to commit: working tree clean."
    )


def test_git_commit_fail_toadd(project: Path) -> None:
    # error when commiting
    assert git.git_commit("proj", "commit message").startswith("Git error:")


def test_git_commit_pass(git_project: Path) -> None:
    # commit was successful
    (git_project / "README.md").write_text("#test\n", encoding="utf-8")
    assert git.git_commit("proj", "commit message").startswith("[main ")


def test_git_commit_really_commits(git_project: Path) -> None:
    # commit really commited to git
    (git_project / "README.md").write_text("#test\n", encoding="utf-8")
    git.git_commit("proj", "update readme")
    assert (
        subprocess.run(
            ["git", "log", "-1", "--format=%s"],
            cwd=git_project,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        == "update readme"
    )


def test_git_setup_already_exist(git_project: Path) -> None:
    # trying to setup an already setup project
    assert git.git_setup("proj") == "Git already set up: nothing to do."


def test_git_setup_new_repo(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # setup of a new repository
    fake_input(monkeypatch, "test", "test@test.com")
    assert git.git_setup("proj") == (
        "Git setup: repository created , "
        "user.name set to 'test', "
        "user.email set to 'test@test.com'."
    )
    assert (project / ".git").is_dir()
    assert (
        subprocess.run(
            ["git", "config", "--local", "user.name"],
            cwd=project,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        == "test"
    )


def test_git_setup_repo_without_config(
    # name and email already setup
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    subprocess.run(["git", "init"], cwd=project, check=True, capture_output=True)
    fake_input(monkeypatch, "test", "test@test.com")
    assert git.git_setup("proj") == (
        "Git setup: user.name set to 'test', user.email set to 'test@test.com'."
    )


def test_git_setup_name_missing(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # only name missing on setup
    subprocess.run(["git", "init"], cwd=project, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "--local", "user.email", "test@test.com"],
        cwd=project,
        check=True,
    )
    fake_input(monkeypatch, "test")
    assert git.git_setup("proj") == "Git setup: user.name set to 'test'."


def test_git_setup_email_missing(
    # only email missing on setup
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    subprocess.run(["git", "init"], cwd=project, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "--local", "user.name", "test"], cwd=project, check=True
    )
    fake_input(monkeypatch, "test@test.com")
    assert git.git_setup("proj") == "Git setup: user.email set to 'test@test.com'."


def test_git_setup_empty_name(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # trying to setup with empty name
    fake_input(monkeypatch, "", "test@test.com")
    assert git.git_setup("proj") == "Error: user.name is required to set up git."


def test_git_setup_empty_email(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # trying to setup with empty email
    fake_input(monkeypatch, "test", "")
    assert git.git_setup("proj") == "Error: user.email is required to set up git."


def test_git_setup_init_fails(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # init fail
    def fake_run_command(
        cmd: list[str], cwd: Path, timeout: int = 30
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(sys.executable, 1, stdout="", stderr="fail")

    monkeypatch.setattr(git, "run_command", fake_run_command)
    assert git.git_setup("proj") == "Git error: fail"
