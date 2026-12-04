import shutil
import subprocess
from pathlib import Path

import pytest

from standard_harness.tools import docker


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # replace the real workspace with an empty temporary folder
    monkeypatch.setattr(docker, "WORKSPACE", tmp_path.resolve())
    return tmp_path.resolve()


@pytest.fixture
def project(workspace: Path) -> Path:
    # an empty project folder (my_app) inside the fake workspace
    proj = workspace / "my_app"
    proj.mkdir()
    return proj


def test_docker_setup_python(project: Path) -> None:
    # a python project with src/my_app/__main__.py gets a Dockerfile that
    # runs the package with `python -m my_app`, and a .dockerignore
    (project / "pyproject.toml").write_text("[project]\nname='a'\n", encoding="utf-8")
    pkg = project / "src" / "my_app"
    pkg.mkdir(parents=True)
    (pkg / "__main__.py").write_text("", encoding="utf-8")

    result = docker.docker_setup("my_app")
    assert result == "Docker created for a python project: Dockerfile and .dockerignore"
    assert 'CMD ["uv", "run", "python", "-m", "my_app"]' in (
        project / "Dockerfile"
    ).read_text(encoding="utf-8")
    assert (project / ".dockerignore").is_file()


def test_docker_setup_not_python(project: Path) -> None:
    # other project types are not supported
    (project / "Cargo.toml").write_text('[package]\nname = "a"\n', encoding="utf-8")
    assert docker.docker_setup("my_app") == (
        "Error: only Python projects (with pyproject.toml) are supported."
    )
    assert not (project / "Dockerfile").exists()


def test_docker_setup_guards(project: Path) -> None:
    # paths outside the workspace and folders without pyproject.toml are refused
    assert docker.docker_setup("../outside").startswith("Error:")
    assert docker.docker_setup("my_app").startswith("Error: only Python projects")

    # an existing Dockerfile is never overwritten
    (project / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    assert docker.docker_setup("my_app").startswith("Docker already set up:")


def test_docker_build_guards(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # without a Dockerfile the build is refused
    assert docker.docker_build("my_app").startswith("Error: no Dockerfile")

    # with a Dockerfile but without docker installed, it returns an error
    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert docker.docker_build("my_app") == "Build failed: 'docker' not installed."


def test_docker_build_success(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a build that succeeds
    # the image name is cleaned: lowercase, invalid characters to '-'
    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(
        docker,
        "run_command",
        lambda cmd, cwd, timeout=0: subprocess.CompletedProcess(cmd, 0, "ok\n", ""),
    )

    assert (
        docker.docker_build("my_app", image_name="_Custom App!_")
        == "Docker build OK: image 'custom-app'"
    )


def test_docker_build_failure_and_timeout(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a failed build returns the docker error output
    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/docker")

    monkeypatch.setattr(
        docker,
        "run_command",
        lambda cmd, cwd, timeout=0: subprocess.CompletedProcess(cmd, 1, "", "boom\n"),
    )
    assert docker.docker_build("my_app") == "Docker build failed for 'my_app':\nboom"

    # a build that takes too long returns a timeout message instead of crashing
    def raise_timeout(cmd: list[str], cwd: Path, timeout: int = 0) -> None:
        raise subprocess.TimeoutExpired(cmd, timeout)

    monkeypatch.setattr(docker, "run_command", raise_timeout)
    assert docker.docker_build("my_app") == "Docker build timed out for 'my_app'."
