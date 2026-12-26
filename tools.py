from pathlib import Path
from agents import function_tool
from config import load_settings
from safety import BLOCKED_FOLDERS, UnsafePathError, safe_path

SETTINGS = load_settings()
MAX_ENTRIES = 200
MAX_LINES = 200
MAX_FILE_BYTES = 1_000_000

def list_dir(repo: Path, folder: str) -> list[str]:
    target = safe_path(repo, folder)
    if not target.is_dir():
        raise NotADirectoryError(f"Not a folder : {folder}")
    entries = []

    for p in sorted(target.iterdir()):
        if p.name in BLOCKED_FOLDERS or p.name.startswith(".env"):
            continue
        short = p.relative_to(repo).as_posix()
        entries.append(short+"/" if p.is_dir() else short)
    return entries


@function_tool
def list_files(folder:str) -> str:
    """ List the files and folders directly inside one folder of the repository.
    Folder names end with a slash. Use this to explore the repository step by step.

    Args:
        folder: Folder path relative to the repository root, like "tinydb". Use "" for the root.
    """

    try:
        entries = list_dir(SETTINGS.target_repo_path, folder)
    except(UnsafePathError, NotADirectoryError) as e:
        return f"Error : {e}"
    
    if not entries:
        return "(empty folder)"
    if len(entries) > MAX_ENTRIES:
        hidden = len(entries) - MAX_ENTRIES
        entries = entries[:MAX_ENTRIES] + [f"... and {hidden} more"] 
    return "\n".join(entries)

def read_lines(repo:Path, path:str, start:int, end:int) -> str:
    target = safe_path(repo, path)
    if not target.is_file():
        raise FileNotFoundError(f"Not a file: {path}")
    if target.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"File is too large to read: {path}")
    
    lines = target.read_text(encoding = "utf-8", errors="replace").splitlines()
    total = len(lines)
    if total == 0:
        return f"{path} is empty"
    start = max(start, 1)
    if start > total:
        raise ValueError(f"start_line {start} is past the end. {path} has {total} lines")
    end = min(end, total, start + MAX_LINES - 1)
    if end < start:
        raise ValueError(f"end_line must be at least start_line ({start}).")
    
    numbered = [f"{n:>5} | {lines[n-1]}" for n in range(start, end+1)]
    header = f"{path} (lines {start}-{end} of {total})"
    return header + "\n" + "\n".join(numbered)


@function_tool
def read_file(path:str, start_line: int, end_line:int) -> str:
    """ Read a range of lines from a file in the repository, with line numbers.
    Reads at most 200 lines per call.Use the line numbers when you cite code.

    Args:
        path: File path relative to the repository root, like "tinydb/table.py".
        start_line: First line to read, counting from 1.
        end_line: Last line to read, inclusive.
    """
    try:
        return read_lines(SETTINGS.target_repo_path, path, start_line, end_line)
    except(UnsafePathError, FileNotFoundError, ValueError) as e:
        return f"Error: {e}"
            
if __name__ == "__main__":
    repo = SETTINGS.target_repo_path

    # print("== root ==")
    # print("\n".join(list_dir(repo, "")))

    # print("\n== tinydb ==")
    # print("\n".join(list_dir(repo, "tinydb")))

    # print("\n== what the model sees about the tool ==")
    # print(list_files.name)
    # print(list_files.description)
    # print(list_files.params_json_schema)

    print("\n== read_lines ==")
    print(read_lines(repo, "tinydb/table.py", 1, 10))

    print("\n== the tools schema ==")
    print(read_file.params_json_schema)

    print("\n== expected errors ==")
    for args in [(".env", 1, 5), ("tinydb", 1, 5), ("tinydb/table.py", 99999, 100000)]:
        try:
            read_lines(repo, *args)
        except (UnsafePathError, FileNotFoundError, ValueError) as e:
            print("Error:", e)
