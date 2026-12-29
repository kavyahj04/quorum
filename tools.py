import json
import subprocess
from pathlib import Path

from agents import function_tool

from config import load_settings
from safety import BLOCKED_FOLDERS, UnsafePathError, safe_path

SETTINGS = load_settings()
MAX_ENTRIES = 200
MAX_LINES = 200
MAX_FILE_BYTES = 1_000_000
MAX_MATCHES = 50
UPSTREAM_REPO = "msiemens/tinydb"
PLANTED_DIR = Path(__file__).resolve().parent / "benchmarks" / "planted"
GH_TIMEOUT_SECONDS = 30
MAX_ISSUE_CHARS = 8000


def list_dir(repo: Path, folder: str) -> list[str]:
    target = safe_path(repo, folder)
    if not target.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")
    entries = []

    for p in sorted(target.iterdir()):
        if p.name in BLOCKED_FOLDERS or p.name.startswith(".env"):
            continue
        short = p.relative_to(repo).as_posix()
        entries.append(short+"/" if p.is_dir() else short)
    return entries

# TOOL 1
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
        return f"Error: {e}"
    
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

# TOOL 2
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


def search(repo:Path, pattern:str, folder:str) -> list[str]:
    if not pattern.strip():
        raise ValueError("pattern must not be empty")
    
    start = safe_path(repo, folder)

    if not start.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    matches = []

    for f in sorted(start.rglob("*")):
        inside = f.relative_to(repo)
        if any(part in BLOCKED_FOLDERS for part in inside.parts):
            continue
        if f.name.startswith(".env") or f.is_symlink() or not f.is_file():
            continue
        if f.stat().st_size > MAX_FILE_BYTES:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), start=1):
            if pattern in line:
                matches.append(f"{inside.as_posix()}:{n}: {line.strip()}")
    return matches

# TOOL 3
@function_tool
def search_code(pattern:str, folder:str) -> str:
    """Find lines that contain an exact piece of text, across the files of the repository.

    Each match is shown as path:line_number: line. The search is case-sensitive.
    Use read_file afterwards to see the code around a match.

    Args:
        pattern: The exact text to look for, like "def search" or "doc_id".
        folder: Folder to search in, relative to the repository root. Use "" for the whole repository.
    """
    try:
        matches = search(SETTINGS.target_repo_path, pattern, folder)
    except (UnsafePathError, NotADirectoryError, ValueError) as e:
        return f"Error: {e}"

    if not matches:
        return f"No matches for {pattern!r}"
    if len(matches) > MAX_MATCHES:
        hidden = len(matches) - MAX_MATCHES
        matches = matches[:MAX_MATCHES] + [f"... and {hidden} more. Try a smaller folder or a more specific pattern"]

    return "\n".join(matches)

def fetch_github_issue(number:int) -> str:
    result = subprocess.run(
        ["gh", "issue", "view", str(number), "--repo", UPSTREAM_REPO, "--json", "number,title,body,state"],
        capture_output=True,
        text=True,
        timeout=GH_TIMEOUT_SECONDS
    )

    if result.returncode != 0:
        raise LookupError(f"Could not fetch issue #{number}: {result.stderr.strip()}")
    
    data = json.loads(result.stdout)
    body = data["body"] or "(no description)"
    return f"Issue #{data['number']}: {data['title']}\nState: {data['state']}\n\n{body}"

def read_planted_issue(issue_id:str) -> str:
    name = issue_id.removeprefix("planted/")
    path = safe_path(PLANTED_DIR, name +".md")
    if not path.is_file():
        raise LookupError(f"No Planted issue named {name!r}.")
    return path.read_text(encoding="utf-8")

def fetch_issue(issue_id:str) -> str:
    issue_id = issue_id.strip()
    if issue_id.startswith("planted/"):
        return read_planted_issue(issue_id)
    if not issue_id.isdigit():
        raise ValueError(f"Issue id must be a number like '591' or 'planted/001', got {issue_id!r}.")
    return fetch_github_issue(int(issue_id))

# TOOL 4
@function_tool
def get_issue(issue_id: str) -> str:
    """Get the title and description of the issue to investigate.

    Args:
        issue_id: A TinyDB issue number like "591", or a planted issue like "planted/001".
    """

    try:
        text = fetch_issue(issue_id)
    except (ValueError, LookupError, UnsafePathError) as e:
        return f"Error: {e}"
    except subprocess.TimeoutExpired:
        return "Error: GitHub took too long to answer. Try again."
    if len(text) > MAX_ISSUE_CHARS:
        text = text[:MAX_ISSUE_CHARS] + "\n... (issue text cut)"
    return text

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

    # print("\n== read_lines ==")
    # print(read_lines(repo, "tinydb/table.py", 1, 10))

    # print("\n== the tools schema ==")
    # print(read_file.params_json_schema)

    # print("\n== expected errors ==")
    # for args in [(".env", 1, 5), ("tinydb", 1, 5), ("tinydb/table.py", 99999, 100000)]:
    #     try:
    #         read_lines(repo, *args)
    #     except (UnsafePathError, FileNotFoundError, ValueError) as e:
    #         print("Error:", e)

    # print("\n== search ==")
    # for m in search(repo, "def search", "tinydb"):
    #     print(m)

    # print("\n== search_code schema ==")
    # print(search_code.params_json_schema)

    # print("\n== expected errors ==")
    # for args in [("", ""), ("x", "../../"), ("x", "tinydb/table.py")]:
    #     try:
    #         search(repo, *args)
    #     except (UnsafePathError, NotADirectoryError, ValueError) as e:
    #         print("Error:", e) 
    print("== fetch_issue 591 ==")
    print(fetch_issue("591")[:500])

    print("\n== get_issue description ==")
    print(get_issue.description)
    print(get_issue.params_json_schema)

    print("\n== expected errors ==")
    for issue_id in ["#591", "99999999", "planted/001"]:
        try:
            fetch_issue(issue_id)
        except (ValueError, LookupError) as e:
            print("Error:", e)