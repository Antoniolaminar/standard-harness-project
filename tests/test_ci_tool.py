from pathlib import Path

import pytest

from standard_harness.tools import ci


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    workspace = tmp_path.resolve()
    monkeypatch.setattr(ci, "WORKSPACE", workspace)
    proj = workspace / "my_app"
    proj.mkdir()
    return proj


def test_ci_setup_python(project: Path) -> None:
    (project / "pyproject.toml").write_text("[project]\nname='a'\n", encoding="utf-8")
    result = ci.ci_setup("my_app")
    assert result == "CI created for a python project: .github/workflows/ci.yml"
    workflow = (project / ".github" / "workflows" / "ci.yml").read_text(
        encoding="utf-8"
    )
    assert "uv run pytest" in workflow


def test_ci_setup_guards(project: Path) -> None:
    assert ci.ci_setup("../outside").startswith("Error:")
    assert ci.ci_setup("my_app").startswith("Error: unsupported project type.")

    (project / "pyproject.toml").write_text("[project]\nname='a'\n", encoding="utf-8")
    workflow = project / ".github" / "workflows" / "ci.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: Custom\n", encoding="utf-8")

    assert ci.ci_setup("my_app").startswith("CI already set up:")
    assert workflow.read_text(encoding="utf-8") == "name: Custom\n"
