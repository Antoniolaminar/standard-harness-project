import shutil
import subprocess
import sys
from pathlib import Path

from standard_harness.config import WORKSPACE

SYNC_COMMAND = ["uv", "sync"]  # install the dependencies
BUILD_COMMAND = ["uv", "build"]


def run_command(
    command: list[str], path: Path, timeout: int = 120
) -> subprocess.CompletedProcess[str]:
    # run any command inside the project folder
    result = subprocess.run(
        command,
        cwd=path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return result


def run_tests(project_path: str) -> str:
    # run tests of the project using pytest
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    result = run_command(
        [sys.executable, "-m", "pytest", "-q", "-rfE", "--tb=no"], path, timeout=120
    )  # execute tests with minimum information about erros

    lines = result.stdout.splitlines()
    failures = [
        line for line in lines if line.startswith(("FAILED", "ERROR"))
    ]  # get all failures from output
    return "\n".join([lines[-1] if lines else "no output", *failures])


def run_lint(project_path: str) -> str:
    # run verification tools (ruff and mypy)
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    ruff_result = run_command(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            ".",
            "--fix",
            "--output-format=concise",
            "--quiet",
        ],
        path,
        timeout=120,
    )  # execute ruff

    run_command(
        [sys.executable, "-m", "ruff", "format", ".", "--quiet"],
        path,
        timeout=120,
    )  # format the code after the check

    mypy_result = run_command(
        [
            sys.executable,
            "-m",
            "mypy",
            ".",
            "--ignore-missing-imports",
            "--no-error-summary",
            "--no-color-output",
            "--no-pretty",
        ],
        path,
        timeout=120,
    )  # execute mypy

    ruff = ruff_result.stdout.splitlines()
    mypy = mypy_result.stdout.splitlines()

    problems = ruff + mypy
    if not problems:
        return "No problems with lint"
    # return how many problems of each verification tool
    header = f"{len(problems)} problems ({len(ruff)} ruff, {len(mypy)} mypy)"
    return "\n".join([header, *problems])


def run_uv(project_path: str, command: list[str], action: str) -> str:
    # run a uv command in a python project shared by run_sync and run_build
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."
    if not (path / "pyproject.toml").is_file():  # verify if its a python project
        return f"{action} failed: not a Python project (no pyproject.toml)."

    program = shutil.which(command[0])  # find the path of the program that will run
    if program is None:
        return f"{action} failed: '{command[0]}' not installed."

    result = run_command([program, *command[1:]], path, timeout=300)
    if result.returncode != 0:
        errors = (result.stdout + result.stderr).splitlines()
        return "\n".join([f"{action} failed in '{' '.join(command)}':", *errors[:10]])
    return f"{action} OK"


def run_sync(project_path: str) -> str:
    # install all dependencies of the project
    return run_uv(project_path, SYNC_COMMAND, "Sync")


def run_build(project_path: str) -> str:
    # build the python package of the project
    return run_uv(project_path, BUILD_COMMAND, "Build")
