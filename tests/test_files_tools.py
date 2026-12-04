from pathlib import Path

import pytest

from standard_harness.tools import files


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # replace the real workspace with an empty temporary folder
    monkeypatch.setattr(files, "WORKSPACE", tmp_path)
    return tmp_path


@pytest.fixture
def project(workspace: Path) -> Path:
    # create a small fake project (proj/src/main.py and proj/README.md)
    # inside the fake workspace
    fake_project = workspace / "proj"
    (fake_project / "src").mkdir(parents=True)
    (fake_project / "src" / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (fake_project / "README.md").write_text("# Proj\n", encoding="utf-8")
    return fake_project


def test_list_files(project: Path) -> None:
    # listed all files needed
    assert files.list_files() == "proj/\nproj/README.md\nproj/src/\nproj/src/main.py"


def test_list_files_skips_generated_folders(project: Path) -> None:
    # skip files that are not part of the project
    for folder in [".venv/lib", "__pycache__", ".git", "src/.mypy_cache"]:
        (project / folder).mkdir(parents=True)
        (project / folder / "x.py").write_text("", encoding="utf-8")
    assert files.list_files() == "proj/\nproj/README.md\nproj/src/\nproj/src/main.py"


def test_list_files_empty(workspace: Path) -> None:
    # list files when empty
    assert files.list_files() == "(empty)"


def test_read_file(project: Path) -> None:
    # read file works
    assert files.read_file("proj/src/main.py") == "print('hello')\n"


def test_read_file_dont_exist(workspace: Path) -> None:
    # file dont exist
    assert (
        files.read_file("proj/src/test.py") == "error: no file named proj/src/test.py"
    )


def test_make_dir_confirmation_message(workspace: Path) -> None:
    # folder confirmation works
    assert files.make_dir("proj") == "Folder created: workspace/proj"


def test_make_dir(workspace: Path) -> None:
    # folder really is created
    files.make_dir("proj/src")
    assert files.list_files() == "proj/\nproj/src/"


def test_write_file_creates_file_and_folders(workspace: Path) -> None:
    # a new file is created, with the missing folders
    result = files.write_file("proj/src/calc/utils.py", "x = 'ação'\n")
    assert result == "File created: workspace/proj/src/calc/utils.py"
    assert (workspace / "proj/src/calc/utils.py").read_text("utf-8") == "x = 'ação'\n"


def test_write_file_overwrites(project: Path) -> None:
    # an existing file is replaced by the new content
    result = files.write_file("proj/src/main.py", "print('bye')\n")
    assert result == "File overwritten: workspace/proj/src/main.py"
    assert (project / "src" / "main.py").read_text("utf-8") == "print('bye')\n"


def test_write_file_folder(project: Path) -> None:
    # a folder cant be written as a file
    assert (
        files.write_file("proj/src", "x")
        == "Error: 'proj/src' is a folder, not a file."
    )


@pytest.mark.parametrize("bad_path", ["../evil.py", "proj/../../evil.py"])
def test_write_file_outside_workspace(workspace: Path, bad_path: str) -> None:
    # paths outside the workspace are refused and nothing is written
    assert files.write_file(bad_path, "x").endswith("is outside the workspace.")
    assert not (workspace.parent / "evil.py").exists()
