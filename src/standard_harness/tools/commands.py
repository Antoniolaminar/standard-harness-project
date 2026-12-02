import shutil
import subprocess
import sys
from pathlib import Path

from standard_harness.config import WORKSPACE

BUILD_COMMANDS = {  # all project types supported to build
    "pyproject.toml": [["uv", "sync"], [sys.executable, "-m", "compileall", "-q", "."]],
    "package.json": [["npm", "install"], ["npm", "run", "build", "--if-present"]],
    "pom.xml": [["mvn", "-q", "package", "-DskipTests"]],
    "Cargo.toml": [["cargo", "build"]],
    "go.mod": [["go", "build", "./..."]],
}
DEFAULT_COMMANDS = [[sys.executable, "-m", "compileall", "-q", "."]]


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
    # run tests of the project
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
    # run verification tools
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
    header = f"{len(problems)} problems ({len(ruff)} ruff, {len(mypy)} mypy)"
    return "\n".join([header, *problems])


def run_build(project_path: str) -> str:
    # install all dependencies needed for projects
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    commands = next(
        (cmds for marker, cmds in BUILD_COMMANDS.items() if (path / marker).is_file()),
        DEFAULT_COMMANDS,
    )

    for command in commands:
        program = shutil.which(command[0])
        if program is None:
            return f"Build failed: '{command[0]}' not installed."

        result = run_command([program, *command[1:]], path, timeout=300)

        if result.returncode != 0:
            errors = (result.stdout + result.stderr).splitlines()
            return "\n".join([f"Build failed in '{' '.join(command)}':", *errors[:10]])

    return "Build OK"
