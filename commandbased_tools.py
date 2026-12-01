import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent #current directory
WORKSPACE = BASE_DIR / "workspace"

def run_command(command: list[str], path: Path, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    #run any command inside the project folder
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
    #run tests of the project
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    result = run_command([sys.executable, "-m", "pytest", "-q", "-rfE", "--tb=no"], path, timeout=120) #execute tests with minimum information about erros

    lines = result.stdout.splitlines()
    failures = [l for l in lines if l.startswith(("FAILED", "ERROR"))] #get all failures from output
    return "\n".join([lines[-1] if lines else "no output", *failures])

def run_lint(project_path: str) -> str:
    #run verification tools
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    ruff_result = run_command([sys.executable, "-m", "ruff", "check", ".", "--fix", "--output-format=concise", "--quiet"], path, timeout=120) #execute ruff

    mypy_result = run_command([sys.executable, "-m", "mypy", ".", "--ignore-missing-imports", "--no-error-summary", "--no-color-output", "--no-pretty"], path, timeout=120) #execute mypy


    ruff = ruff_result.stdout.splitlines()
    mypy = mypy_result.stdout.splitlines()

    problems = ruff + mypy
    if not problems:
        return "No problems with lint"
    header = f"{len(problems)} problems ({len(ruff)} ruff, {len(mypy)} mypy)"
    return "\n".join([header, *problems])

BUILD_COMMANDS = { #all project types supported to build
    "pyproject.toml": [["uv", "sync"], [sys.executable, "-m", "compileall", "-q", "."]],
    "package.json":   [["npm", "install"], ["npm", "run", "build", "--if-present"]],
    "pom.xml":        [["mvn", "-q", "package", "-DskipTests"]],
    "Cargo.toml":     [["cargo", "build"]],
    "go.mod":         [["go", "build", "./..."]],
}
DEFAULT_COMMANDS = [[sys.executable, "-m", "compileall", "-q", "."]]

def run_build(project_path: str) -> str:
    #install all dependencies needed for projects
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
            return f"Build falhou: '{command[0]}' não está instalado."

        result = run_command([program, *command[1:]], path, timeout=300)

        if result.returncode != 0:
            errors = (result.stdout + result.stderr).splitlines()
            return "\n".join([f"Build falhou em '{' '.join(command)}':", *errors[:10]])

    return "Build OK"


#git tools

def git_status(project_path: str) -> str:
    #run git status
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."
    
    result = run_command(["git", "status", "--short"], path, timeout=30)

    if result.returncode != 0:
        return f"Git error: {result.stderr.strip()}"
    if not result.stdout.strip():
        return "No changes: working tree clean."
    return result.stdout.strip()

def git_switch(project_path: str, branch: str) -> str:
    #run git status
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."
        
    result = run_command(["git", "switch", branch], path, timeout=30) #switch to an existing branch
    if result.returncode != 0:
        result = run_command(["git", "switch", "-c", branch], path, timeout=30) #switch to a new branch

    if result.returncode != 0:
        return f"Git error: {result.stderr.strip()}"
    if not result.stdout.strip():
        return "The switch was successful"
    return result.stdout.strip()

def git_commit(project_path: str, commit_message: str) -> str:
    #run git add and commit
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."
    
    add_result = run_command(["git", "add", "-A"], path, timeout=60)
    if add_result.returncode != 0:
        return f"Git error: {add_result.stderr.strip()}"

    commit_result = run_command(["git", "commit", "-m", commit_message], path, timeout=60)
    if "nothing to commit" in commit_result.stdout:
        return "No changes to commit: working tree clean."
    if commit_result.returncode != 0:
        return f"Git error: {commit_result.stderr.strip()}"

    if not commit_result.stdout.strip():
        return "Commit was successful"
    return commit_result.stdout.strip()

def git_setup(project_path: str) -> str:
    #create the repository and ask the user for name and email (only if missing)
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    done = []

    if not (path / ".git").is_dir(): #verify if it is already a git file
        init_result = run_command(["git", "init"], path, timeout=30)
        if init_result.returncode != 0:
            return f"Git error: {init_result.stderr.strip()}"
        done.append("repository created")

    for key in ["user.name", "user.email"]: #verify if git name and email are already set up
        check = run_command(["git", "config", "--local", key], path, timeout=30)
        if check.returncode != 0:
            try:
                value = input(f"\n[git setup] {key}: ").strip()
            except EOFError:
                value = ""
            if not value:
                return f"Error: {key} is required to set up git."
            config_result = run_command(["git", "config", "--local", key, value], path, timeout=30)
            if config_result.returncode != 0:
                return f"Git error: {config_result.stderr.strip()}"
            done.append(f"{key} set to '{value}'")

    if not done:
        return "Git already set up: nothing to do."
    return "Git setup: " .join(done) + "."