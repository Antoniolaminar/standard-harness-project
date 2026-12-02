import subprocess
import sys

import pytest

from standard_harness.tools import files

@pytest.fixture
def workspace(tmp_path, monkeypatch):
    #replace the real workspace with an empty temporary folder
    monkeypatch.setattr(files, "WORKSPACE", tmp_path)
    return tmp_path

@pytest.fixture
def project(workspace):
    #create a small fake project (proj/src/main.py and proj/README.md) inside the fake workspace
    fake_project = workspace / "proj"
    (fake_project / "src").mkdir(parents=True)
    (fake_project / "src" / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (fake_project / "README.md").write_text("# Proj\n", encoding="utf-8")
    return fake_project


def test_list_files(project):
    assert files.list_files() == "proj/\nproj/README.md\nproj/src/\nproj/src/main.py"

def test_list_files_empty(workspace):
    assert files.list_files() == "(empty)"

def test_read_file(project):
    assert files.read_file("proj/src/main.py") == "print('hello')\n"

def test_read_file_dont_exist(workspace):
    assert files.read_file("proj/src/test.py") == "error: no file named proj/src/test.py"

def test_make_dir_confirmation_message(workspace):
    assert files.make_dir("proj") == "Folder created: workspace/proj"

def test_make_dir(workspace):
    files.make_dir("proj/src")
    assert files.list_files() == "proj/\nproj/src/"