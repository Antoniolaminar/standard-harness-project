from collections.abc import Callable

from standard_harness.tools.commands import run_build, run_lint, run_tests
from standard_harness.tools.files import delete_file, list_files, make_dir, read_file
from standard_harness.tools.git import git_commit, git_setup, git_status, git_switch

# name exactly as the model will use
TOOLS: dict[str, Callable[..., str]] = {
    "list_files": list_files,
    "read_file": read_file,
    "make_dir": make_dir,
    "run_tests": run_tests,
    "delete_file": delete_file,
    "run_lint": run_lint,
    "run_build": run_build,
    "git_status": git_status,
    "git_switch": git_switch,
    "git_commit": git_commit,
    "git_setup": git_setup,
}
