import re
import shutil
import subprocess
import tomllib
from pathlib import Path

from standard_harness.config import WORKSPACE
from standard_harness.tools.commands import run_command

# Check that these image tags exist (and match the project's Python version)
# before relying on them: registries change over time.
PYTHON_VERSION = "3.15"

DOCKERIGNORE = """\
.git
.venv
__pycache__
node_modules
target
.env
"""

TEMPLATES = {
    "python": """\
FROM ghcr.io/astral-sh/uv:python{python_version}-trixie-slim
WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-install-project
COPY . .
RUN uv sync
CMD {cmd}
""",
    "node": """\
FROM node:lts-slim
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
CMD ["npm", "start"]
""",
    "rust": """\
FROM rust:1-slim AS build
WORKDIR /app
COPY . .
RUN cargo build --release

FROM debian:bookworm-slim
COPY --from=build /app/target/release/{bin} /usr/local/bin/{bin}
CMD ["{bin}"]
""",
    "go": """\
FROM golang:1-bookworm AS build
WORKDIR /app
COPY go.mod go.sum* ./
RUN go mod download
COPY . .
RUN go build -o /out/app .

FROM debian:bookworm-slim
COPY --from=build /out/app /usr/local/bin/app
CMD ["app"]
""",
    "maven": """\
FROM maven:3-eclipse-temurin-21 AS build
WORKDIR /app
COPY . .
RUN mvn -q package -DskipTests

FROM eclipse-temurin:21-jre
COPY --from=build /app/target/*.jar /app/app.jar
CMD ["java", "-jar", "/app/app.jar"]
""",
}

# same marker files as BUILD_COMMANDS in commands.py and MARKERS in ci.py
MARKERS = [
    ("pyproject.toml", "python"),
    ("package.json", "node"),
    ("Cargo.toml", "rust"),
    ("go.mod", "go"),
    ("pom.xml", "maven"),
]


def _python_cmd(path: Path) -> str:
    # run src/<package> if it has a __main__.py, otherwise just open python
    src = path / "src"
    if src.is_dir():
        for pkg in sorted(src.iterdir()):
            if (pkg / "__main__.py").is_file():
                return f'["uv", "run", "python", "-m", "{pkg.name}"]'
    return '["uv", "run", "python"]'


def _rust_bin(path: Path) -> str | None:
    try:
        data = tomllib.loads((path / "Cargo.toml").read_text(encoding="utf-8"))
        return str(data["package"]["name"])
    except KeyError, tomllib.TOMLDecodeError:
        return None


def _image_name(raw: str) -> str:
    name = re.sub(r"[^a-z0-9_.-]", "-", raw.lower()).strip("-._")
    return name or "project"


def docker_setup(project_path: str) -> str:
    # create a Dockerfile (and .dockerignore) for a project, based on its type
    path = (WORKSPACE / project_path).resolve()
    if not path.is_relative_to(WORKSPACE) or not path.is_dir():
        return f"Error: '{project_path}' is not a project folder in the workspace."

    kind = next((k for marker, k in MARKERS if (path / marker).is_file()), None)
    if kind is None:
        supported = ", ".join(m for m, _ in MARKERS)
        return f"Error: unsupported project type. Supported markers: {supported}."

    dockerfile = path / "Dockerfile"
    if dockerfile.exists():
        return "Docker already set up: Dockerfile exists (not overwritten)."

    values = {"python_version": PYTHON_VERSION, "cmd": "", "bin": ""}
    if kind == "python":
        values["cmd"] = _python_cmd(path)
    if kind == "rust":
        bin_name = _rust_bin(path)
        if bin_name is None:
            return "Error: could not read the package name from Cargo.toml."
        values["bin"] = bin_name

    dockerfile.write_text(TEMPLATES[kind].format(**values), encoding="utf-8")

    ignore = path / ".dockerignore"
    if not ignore.exists():
        ignore.write_text(DOCKERIGNORE, encoding="utf-8")

    return f"Docker created for a {kind} project: Dockerfile and .dockerignore"


def docker_build(project_path: str, image_name: str = "") -> str:
    # build the project's image with `docker build`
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
        return f"Docker build failed due to timeout for '{name}"

    if result.returncode != 0:
        errors = (result.stdout + result.stderr).splitlines()
        return "\n".join([f"Docker build failed for '{name}':", *errors[-10:]])
    return f"Docker build OK: image '{name}'"
