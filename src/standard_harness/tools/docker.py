import re
import shutil
import subprocess
from pathlib import Path

from standard_harness.config import WORKSPACE
from standard_harness.tools.commands import run_command

# Check that this image tag exists (and matches the projects Python version)
# before relying on it: registries change over time.
PYTHON_VERSION = "3.15"

DOCKERIGNORE = """\
.git
.venv
__pycache__
.pytest_cache
.mypy_cache
.ruff_cache
dist
.env
"""

# Dockerfile for python projects (pyproject.toml), installed with uv
DOCKERFILE = """\
FROM ghcr.io/astral-sh/uv:python{python_version}-trixie-slim
WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-install-project
COPY . .
RUN uv sync
CMD {cmd}
"""


def _python_cmd(path: Path) -> str:
    # run src/<package> if it has a __main__.py, otherwise just open python
    src = path / "src"
    if src.is_dir():
        for pkg in sorted(src.iterdir()):
            if (pkg / "__main__.py").is_file():
                return f'["uv", "run", "python", "-m", "{pkg.name}"]'
    return '["uv", "run", "python"]'


def _image_name(raw: str) -> str:
    name = re.sub(r"[^a-z0-9_.-]", "-", raw.lower()).strip("-._")
    return name or "project"


def docker_setup(project_path: str) -> str:
    # create a Dockerfile (and .dockerignore) for a python project
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    if not (path / "pyproject.toml").is_file():
        return "Error: only Python projects (with pyproject.toml) are supported."

    dockerfile = path / "Dockerfile"
    if dockerfile.exists():
        return "Docker already set up: Dockerfile exists (not overwritten)."

    content = DOCKERFILE.format(python_version=PYTHON_VERSION, cmd=_python_cmd(path))
    dockerfile.write_text(content, encoding="utf-8")

    ignore = path / ".dockerignore"
    if not ignore.exists():
        ignore.write_text(DOCKERIGNORE, encoding="utf-8")

    return "Docker created for a python project: Dockerfile and .dockerignore"


def docker_build(project_path: str, image_name: str = "") -> str:
    # build the projects image with docker build
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    if not (path / "Dockerfile").is_file():
        return "Error: no Dockerfile in the project. Run docker_setup first."

    program = shutil.which("docker")
    if program is None:
        return "Build failed: 'docker' not installed."

    name = _image_name(image_name or path.name)

    try:
        result = run_command([program, "build", "-t", name, "."], path, timeout=600)
    except subprocess.TimeoutExpired:
        return f"Docker build timed out for '{name}'."

    if result.returncode != 0:
        errors = (result.stdout + result.stderr).splitlines()
        return "\n".join([f"Docker build failed for '{name}':", *errors[-10:]])
    return f"Docker build OK: image '{name}'"
