from collections.abc import Callable

from standard_harness.tools.ci import ci_setup
from standard_harness.tools.commands import run_build, run_lint, run_sync, run_tests
from standard_harness.tools.docker import docker_build, docker_setup
from standard_harness.tools.files import (
    delete_file,
    list_files,
    make_dir,
    read_file,
    write_file,
)
from standard_harness.tools.git import git_commit, git_setup, git_status, git_switch
from standard_harness.tools.project import new_project

# tool list with name exactly as the model will use
TOOLS: dict[str, Callable[..., str]] = {
    "new_project": new_project,
    "list_files": list_files,
    "read_file": read_file,
    "make_dir": make_dir,
    "write_file": write_file,
    "run_tests": run_tests,
    "delete_file": delete_file,
    "run_lint": run_lint,
    "run_sync": run_sync,
    "run_build": run_build,
    "git_status": git_status,
    "git_switch": git_switch,
    "git_commit": git_commit,
    "git_setup": git_setup,
    "docker_build": docker_build,
    "docker_setup": docker_setup,
    "ci_setup": ci_setup,
}
