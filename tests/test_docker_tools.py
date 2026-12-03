import shutil
import subprocess
from pathlib import Path

import pytest

from standard_harness.tools import docker


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(docker, "WORKSPACE", tmp_path.resolve())
    return tmp_path.resolve()


@pytest.fixture
def project(workspace: Path) -> Path:
    proj = workspace / "my_app"
    proj.mkdir()
    return proj


def test_docker_setup_python(project: Path) -> None:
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


def test_docker_setup_rust(project: Path) -> None:
    (project / "Cargo.toml").write_text(
        '[package]\nname = "my_bin"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    assert docker.docker_setup("my_app").startswith("Docker created for a rust project")
    assert 'CMD ["my_bin"]' in (project / "Dockerfile").read_text(encoding="utf-8")


def test_docker_setup_guards(project: Path) -> None:
    assert docker.docker_setup("../outside").startswith("Error:")
    assert docker.docker_setup("my_app").startswith("Error: unsupported project type.")

    (project / "package.json").write_text("{}", encoding="utf-8")
    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    assert docker.docker_setup("my_app").startswith("Docker already set up:")


def test_docker_build_guards(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert docker.docker_build("my_app").startswith("Error: no Dockerfile")

    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert docker.docker_build("my_app") == "Build failed: 'docker' not installed."


def test_docker_build_success(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    (project / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/docker")

    monkeypatch.setattr(
        docker,
        "run_command",
        lambda cmd, cwd, timeout=0: subprocess.CompletedProcess(cmd, 1, "", "boom\n"),
    )
    assert docker.docker_build("my_app") == "Docker build failed for 'my_app':\nboom"

    def raise_timeout(cmd: list[str], cwd: Path, timeout: int = 0) -> None:
        raise subprocess.TimeoutExpired(cmd, timeout)

    monkeypatch.setattr(docker, "run_command", raise_timeout)
    assert docker.docker_build("my_app") == "Docker build timed out for 'my_app'."
