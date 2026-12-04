from standard_harness.config import WORKSPACE
from standard_harness.tools.commands import run_command


def git_status(project_path: str) -> str:
    # run git status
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
    # run git switch to a new of existent branch
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    result = run_command(
        ["git", "switch", branch], path, timeout=30
    )  # switch to an existing branch
    if result.returncode != 0:
        result = run_command(
            ["git", "switch", "-c", branch], path, timeout=30
        )  # switch to a new branch

    if result.returncode != 0:
        return f"Git error: {result.stderr.strip()}"
    if not result.stdout.strip():
        return "The switch was successful"
    return result.stdout.strip()


def git_commit(project_path: str, commit_message: str) -> str:
    # run git add -A and commit the staged changes
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    add_result = run_command(["git", "add", "-A"], path, timeout=60)
    if add_result.returncode != 0:
        return f"Git error: {add_result.stderr.strip()}"

    commit_result = run_command(
        ["git", "commit", "-m", commit_message], path, timeout=60
    )
    if "nothing to commit" in commit_result.stdout:
        return "No changes to commit: working tree clean."
    if commit_result.returncode != 0:
        return f"Git error: {commit_result.stderr.strip()}"
    return commit_result.stdout.strip()


def git_setup(project_path: str) -> str:
    # create the repository and ask the user for name and email (only if missing)
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    done = []

    if not (path / ".git").is_dir():  # verify if it is already a git file
        init_result = run_command(["git", "init"], path, timeout=30)
        if init_result.returncode != 0:
            return f"Git error: {init_result.stderr.strip()}"
        done.append("repository created ")

    for key in [
        "user.name",
        "user.email",
    ]:  # verify if git name and email are already set up
        check = run_command(["git", "config", "--local", key], path, timeout=30)
        if check.returncode != 0:
            try:
                value = input(f"\n[git setup] {key}: ").strip()
            except EOFError:
                value = ""
            if not value:
                return f"Error: {key} is required to set up git."
            config_result = run_command(
                ["git", "config", "--local", key, value], path, timeout=30
            )
            if config_result.returncode != 0:
                return f"Git error: {config_result.stderr.strip()}"
            done.append(f"{key} set to '{value}'")

    if not done:
        return "Git already set up: nothing to do."
    return "Git setup: " + ", ".join(done) + "."
