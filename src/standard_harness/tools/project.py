import re
import shutil
from pathlib import Path

from standard_harness.config import WORKSPACE
from standard_harness.tools.commands import run_command

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "python"


def new_project(name: str) -> str:
    # create a new python project in the workspace from the template
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):  # ensure the name is valid
        return (
            f"Error: invalid name '{name}'. Use lowercase letters, numbers "
            "and '_', starting with a letter."
        )

    target = WORKSPACE.resolve() / name
    if target.exists():
        return f"Error: project '{name}' already exists."

    # copy every template file
    # replacing {{name}} inside the files and __name__
    for source in TEMPLATE.rglob("*.tmpl"):
        relative = source.relative_to(TEMPLATE).as_posix().removesuffix(".tmpl")
        destination = target / relative.replace("__name__", name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        name_replace = source.read_text(encoding="utf-8").replace("{{name}}", name)
        destination.write_text(name_replace, encoding="utf-8")

    # generate uv.lock so the CI (uv sync --locked) installs the same versions
    uv = shutil.which("uv")
    if uv is None:
        return f"Project '{name}' created, but uv.lock was not generated (no uv)."
    result = run_command([uv, "lock", "--quiet"], target, timeout=300)
    if result.returncode != 0:
        error = (result.stderr or result.stdout).strip().splitlines()[:5]
        return "\n".join([f"Project '{name}' created, but 'uv lock' failed:", *error])

    return f"Project '{name}' created."
