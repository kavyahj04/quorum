"""Find older TinyDB issues whose merged fix changed both code and tests.

Writes candidates to benchmarks/dev_candidates.jsonl. A person then picks
about 10 of them for dev_issues.jsonl, using the 5 selection rules.
"""
import json
import re
import subprocess
from pathlib import Path

REPO = "msiemens/tinydb"
CUTOFF = "2026-08-01"  # dev issues must be older than the held-out ones
OUTPUT = Path(__file__).parent / "dev_candidates.jsonl"

# Matches "Fixes #123", "closes #45", "Resolved #7" and similar
FIX_PATTERN = re.compile(
    r"(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?)\s+#(\d+)", re.IGNORECASE
)


def merged_prs() -> list[dict]:
    result = subprocess.run(
        [
            "gh", "pr", "list",
            "--repo", REPO,
            "--state", "merged",
            "--limit", "500",
            "--json", "number,title,body,mergedAt,files",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def main() -> None:
    candidates = []

    for pr in merged_prs():
        if pr["mergedAt"] >= CUTOFF:
            continue

        issue_numbers = FIX_PATTERN.findall(pr["body"] or "")
        if not issue_numbers:
            continue

        paths = [f["path"] for f in pr["files"]]
        source_files = [p for p in paths if p.startswith("tinydb/")]
        test_files = [p for p in paths if p.startswith("tests/")]
        if not source_files or not test_files or len(source_files) > 3:
            continue

        issue = int(issue_numbers[0])
        candidates.append({
            "issue": issue,
            "issue_url": f"https://github.com/{REPO}/issues/{issue}",
            "fix_pr": pr["number"],
            "base_commit": None,
            "source_files": source_files,
            "test_files": test_files,
            "merged_at": pr["mergedAt"][:10],
        })

    with OUTPUT.open("w") as f:
        for c in candidates:
            f.write(json.dumps(c) + "\n")

    for c in candidates:
        print(f"#{c['issue']:<5} PR #{c['fix_pr']:<5} {c['merged_at']}  {c['source_files']}")
    print(f"\n{len(candidates)} candidates written to {OUTPUT.name}")


if __name__ == "__main__":
    main()
