from standard_harness.config import WORKSPACE

# generated folders (environments, caches, build output)
# that are not project code and would fill the model context
IGNORED_DIRS = {
    ".venv",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "target",
}


def list_files(dirpath: str = "") -> str:
    # list the files of the workspace or of a folder
    base = (WORKSPACE / dirpath).resolve()
    if not base.is_relative_to(WORKSPACE.resolve()) or not base.is_dir():
        return f"Error: '{dirpath}' dont exist."

    entries = []
    for root, dirs, filenames in base.walk():
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]  # skipping IGNORED_DIRS
        for name in dirs:
            entries.append(
                (root / name).relative_to(WORKSPACE.resolve()).as_posix() + "/"
            )
        for name in filenames:
            entries.append((root / name).relative_to(WORKSPACE.resolve()).as_posix())

    return "\n".join(sorted(entries)) or "(empty)"


def read_file(filepath: str) -> str:
    # read the content of a file
    path = (WORKSPACE / filepath).resolve()
    if (
        not path.is_relative_to(WORKSPACE.resolve()) or not path.is_file()
    ):  # error in case it doesnt find the file
        return f"error: no file named {filepath}"
    return path.read_text(encoding="utf-8")


def make_dir(dirpath: str) -> str:
    # create a folder in the workspace or a folder inside a project
    directory = (WORKSPACE / dirpath).resolve()
    if not directory.is_relative_to(WORKSPACE.resolve()):
        return f"Error: '{dirpath}' is outside the workspace."

    directory.mkdir(parents=True, exist_ok=True)
    rel = directory.relative_to(WORKSPACE.resolve()).as_posix()
    return f"Folder created: workspace/{rel}"


def delete_file(filepath: str) -> str:
    # delete one file entirely
    path = (WORKSPACE / filepath).resolve()
    if not path.is_relative_to(WORKSPACE.resolve()) or not path.is_file():
        return f"error: no file named '{filepath}'"
    path.unlink()
    return f"{filepath} deleted."


def write_file(filepath: str, content: str) -> str:
    # create or overwrite a file in the workspace with content
    file = (WORKSPACE / filepath).resolve()
    if not file.is_relative_to(WORKSPACE.resolve()):
        return f"Error: '{filepath}' is outside the workspace."
    if file.is_dir():
        return f"Error: '{filepath}' is a folder, not a file."
    rel = file.relative_to(WORKSPACE.resolve()).as_posix()

    existed = file.exists()
    file.parent.mkdir(parents=True, exist_ok=True)  # create missing folders
    with open(file, "w", encoding="utf-8") as f:  # overwrites if it exists
        f.write(content)
    return f"File {'overwritten' if existed else 'created'}: workspace/{rel}"
