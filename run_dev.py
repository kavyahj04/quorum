import json
from pathlib import Path
import subprocess
import sys

from config import load_settings
from pipeline import run

SETTINGS = load_settings()
REPO = SETTINGS.target_repo_path
DEV_FILE = Path(__file__).resolve().parent/"benchmarks"/"dev_candidates.jsonl"
UPSTREAM_REPO = "msiemens/tinydb"

def sh(*args:str) -> str:
    result = subprocess.run(args, capture_output=True, text=True, check=True, timeout=60)
    return result.stdout.strip()

def git(*args: str) -> str:
    return sh("git", "-C", str(REPO), *args)

def base_commit(item: dict) -> str:
    data = json.loads(sh("gh", "pr", "view", str(item["fix_pr"]), "--repo", UPSTREAM_REPO,
                         "--json", "mergeCommit"))
    merge = (data.get("mergeCommit") or {}).get("oid")
    if merge:
        try:
            return git("rev-parse", "--verify", f"{merge}^")
        except subprocess.CalledProcessError:
            pass
    # Old PRs were often merged by hand, so their merge commit is not on master.
    # Fall back to the last master commit before the merge date.
    return git("rev-list", "-1", f"--before={item['merged_at']}", "master")

def load_dev_issues() -> list[dict]:
    lines = DEV_FILE.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]

def main() -> int:
    if git("status", "--porcelain", "--untracked-files=no"):
        print("TinyDB has uncommitted changes. Commit or stash them first.")
        return 1
    original = git("rev-parse", "--abbrev-ref", "HEAD")

    rows = []
    try:
        for item in load_dev_issues():
            issue, pr = str(item["issue"]), item["fix_pr"]
            try:
                base = base_commit(item)
                git("switch", "--detach", base)
            except subprocess.CalledProcessError as e:
                print(f"\n=== issue {issue}: could not prepare its code, skipped ({e.stderr.strip()}) ===")
                continue
            print(f"\n=== issue {issue} at {base[:8]} (before PR #{pr}) ===")

            finding = run(issue)
            fix_files = {f for f in item["source_files"] if f.startswith("tinydb/")}
            cited = {loc.path for loc in finding.locations} if finding else set()
            rows.append({
                "issue": issue,
                "passed": finding is not None,
                "relevant": bool(cited & fix_files),
                "cited": sorted(cited),
                "fix_files": sorted(fix_files),
            })
    finally:
        git("switch", original)
        print(f"\nTinyDB is back on {original}.")        
    print("\n=== summary ===")
    for row in rows:
        print(f"{row['issue']:>4}  checker: {'PASS' if row['passed'] else 'FAIL'}  "
              f"relevant: {'yes' if row['relevant'] else 'no'}  "
              f"cited {row['cited']}  fix changed {row['fix_files']}")
    return 0 if all(row["passed"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())