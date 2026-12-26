from pathlib import Path
from agents import function_tool
from config import load_settings
from safety import BLOCKED_FOLDERS, UnsafePathError, safe_path

SETTINGS = load_settings()
MAX_ENTRIES = 200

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
        folder: Folder path relative t the repository root, like "tinydb". Use "" for the root.
    """

    try:
        entries = list_dir(SETTINGS.target_repo_path, folder)
    except(UnsafePathError, NotADirectoryError) as e:
        return f"Error : {e}"
    
    if not entries:
        return "(empty folder)"
    if len(entries) > MAX_ENTRIES:
        hidden = len(entries) - MAX_ENTRIES
        entries = entries[:MAX_ENTRIES] - [f"... and {hidden} more"] 
    return "\n".join(entries)
        
if __name__ == "__main__":
    repo = SETTINGS.target_repo_path

    print("== root ==")
    print("\n".join(list_dir(repo, "")))

    print("\n== tinydb ==")
    print("\n".join(list_dir(repo, "tinydb")))

    print("\n== what the model sees about the tool ==")
    print(list_files.name)
    print(list_files.description)
    print(list_files.params_json_schema)
    
