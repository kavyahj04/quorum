from pathlib import Path

BLOCKED_FOLDERS = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".DS_Store", ".coverage"}

class UnsafePathError(Exception):
    """Raised when a path is outside the repo or in a blocked place."""

def safe_path(repo_root:Path, user_path:str) -> Path :
    candidate = (repo_root/user_path).resolve()

    if not candidate.is_relative_to(repo_root):
        raise UnsafePathError(f"Outside the repo: {user_path}")
    
    inside = candidate.relative_to(repo_root)

    if any(part in BLOCKED_FOLDERS for part in inside.parts):
        raise UnsafePathError(f"Blocked folder: {user_path}")
    
    if candidate.name.startswith(".env"):
        raise UnsafePathError(f"Secret file: {user_path}")
    return candidate
    
if __name__ == "__main__":
    from config import load_settings

    root = load_settings().target_repo_path
    tests = [
        "tinydb/table.py",
        "tinydb/../tinydb/queries.py",
        "../../.ssh/id_rsa",
        "/etc/passwd",
        ".git/config",
        ".env",
    ]
    for t in tests:
        try:
            safe_path(root, t)
            print("OK      ", t)
        except UnsafePathError as e:
            print("Blocked ", e)