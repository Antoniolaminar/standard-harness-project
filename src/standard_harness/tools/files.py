from standard_harness.config import WORKSPACE


def list_files(dirpath: str = "") -> str:
    # read a file from workspace
    base = (WORKSPACE / dirpath).resolve()
    if not base.is_relative_to(WORKSPACE.resolve()) or not base.is_dir():
        return f"Error: '{dirpath}' dont exist."

    entries = []
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(WORKSPACE.resolve()).as_posix()
        entries.append(rel + "/" if p.is_dir() else rel)

    return "\n".join(entries) or "(empty)"


def read_file(filepath: str) -> str:
    # read a file from workspace
    path = (WORKSPACE / filepath).resolve()
    if (
        not path.is_relative_to(WORKSPACE.resolve()) or not path.is_file()
    ):  # error in case it doesnt find the file
        return f"error: no file named {filepath}"
    return path.read_text(encoding="utf-8")


def make_dir(dirpath: str) -> str:
    # create a folder in the workspace (a new project or a folder inside a project)
    directory = (WORKSPACE / dirpath).resolve()
    if not directory.is_relative_to(WORKSPACE.resolve()):
        return f"Error: '{dirpath}' is outside the workspace."

    directory.mkdir(parents=True, exist_ok=True)
    rel = directory.relative_to(WORKSPACE.resolve()).as_posix()
    return f"Folder created: workspace/{rel}"


def delete_file(filepath: str) -> str:
    path = (WORKSPACE / filepath).resolve()
    if not path.is_relative_to(WORKSPACE.resolve()) or not path.is_file():
        return f"error: no file named '{filepath}'"
    path.unlink()
    return f"{filepath} deleted."
