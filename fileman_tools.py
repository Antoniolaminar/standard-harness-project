from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent #current directory
WORKSPACE = BASE_DIR / "workspace"

def list_files(dirpath: str = "") -> str:
    #read a file from workspace
    base = WORKSPACE / dirpath
    if not base.is_dir():
        return f"Error: '{dirpath}' dont exist."

    entries = []
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(WORKSPACE).as_posix()
        entries.append(rel + "/" if p.is_dir() else rel)

    return "\n".join(entries) or "(vazio)"


def read_file(filepath: str) -> str:
    #read a file from workspace
    path = WORKSPACE / filepath
    if not path.is_file(): # error in case it doesnt find the file
        return f"error: no file named {filepath}"
    return path.read_text(encoding="utf-8")

def make_dir(dirpath: str) -> str:
    #create a folder in the workspace (a new project or a folder inside a project)
    directory = (WORKSPACE / dirpath).resolve()

    directory.mkdir(parents=True, exist_ok=True)
    return f"Folder created: workspace/{directory.relative_to(WORKSPACE).as_posix()}"