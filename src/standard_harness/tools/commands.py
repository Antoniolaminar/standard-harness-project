import shutil
import subprocess
import sys
from pathlib import Path

from standard_harness.config import WORKSPACE

SYNC_COMMANDS = {  # install the dependencies of each project type
    "pyproject.toml": [["uv", "sync"]],
    "package.json": [["npm", "install"]],
    "pom.xml": [["mvn", "-q", "dependency:resolve"]],
    "Cargo.toml": [["cargo", "fetch"]],
    "go.mod": [["go", "mod", "download"]],
}

BUILD_COMMANDS = {  # build the final artifact of each project type
    "pyproject.toml": [["uv", "build"]],  # dist/*.whl and dist/*.tar.gz
    "package.json": [["npm", "run", "build", "--if-present"]],
    "pom.xml": [["mvn", "-q", "package", "-DskipTests"]],  # target/*.jar
    "Cargo.toml": [["cargo", "build", "--release"]],  # target/release/
    "go.mod": [["go", "build", "./..."]],
}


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


def run_project_commands(
    project_path: str, commands_by_type: dict[str, list[list[str]]], action: str
) -> str:
    # find the project type by its marker file and run its commands
    # (shared by run_sync and run_build)
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    commands = next(
        (
            cmds
            for marker, cmds in commands_by_type.items()
            if (path / marker).is_file()
        ),
        None,
    )
    if commands is None:
        supported = ", ".join(commands_by_type)
        return f"{action} failed: unknown project type. Supported: {supported}."

    for command in commands:
        program = shutil.which(command[0])
        if program is None:
            return f"{action} failed: '{command[0]}' not installed."

        result = run_command([program, *command[1:]], path, timeout=300)

        if result.returncode != 0:
            errors = (result.stdout + result.stderr).splitlines()
            return "\n".join(
                [f"{action} failed in '{' '.join(command)}':", *errors[:10]]
            )

    return f"{action} OK"


def run_sync(project_path: str) -> str:
    # install all dependencies of the project
    return run_project_commands(project_path, SYNC_COMMANDS, "Sync")


def run_build(project_path: str) -> str:
    # build the final artifact of the project (package, jar, binary)
    return run_project_commands(project_path, BUILD_COMMANDS, "Build")
