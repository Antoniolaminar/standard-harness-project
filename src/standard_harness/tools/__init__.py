from standard_harness.tools.files import list_files, read_file, make_dir, delete_file
from standard_harness.tools.commands import run_tests, run_lint, run_build
from standard_harness.tools.git import git_status, git_switch, git_commit, git_setup

# nome que o modelo usa (igual ao "name" no tools.json) -> função Python
TOOLS = {
    "list_files": list_files,
    "read_file": read_file,
    "make_dir": make_dir,
    "run_tests": run_tests,
    "delete_file" : delete_file,
    "run_lint": run_lint,
    "run_build": run_build,
    "git_status": git_status,
    "git_switch": git_switch,
    "git_commit": git_commit,
    "git_setup": git_setup,
}