from pathlib import Path

from config import load_settings
from findings import CodeLocation, ResearchFinding
from safety import safe_path, UnsafePathError

SETTINGS = load_settings()
MAX_EXCERPT_LINES = 30

def normalize(text_lines: list[str]) -> list[str] :
    return [line.strip() for line in text_lines if line.strip()]

def locate(lines:list[str], excerpt:str) -> list[tuple[int, int]]:
    wanted = normalize(excerpt.splitlines())
    if not wanted:
        return []
    
    kept = [(n, line.strip()) for n, line in enumerate(lines, start=1) if line.strip()]
    texts = [text for _, text in kept]
    size = len(wanted)

    spots = []
    for i in range(len(texts)-size + 1):
        if texts[i : i + size] == wanted:
            spots.append((kept[i][0], kept[i + size - 1][0]))
    return spots


def check_location(repo:Path, loc:CodeLocation) -> list[str]:
    where = f"{loc.path}:{loc.start_line}-{loc.end_line}"

    try:
        target = safe_path(repo, loc.path)
    except UnsafePathError as e:
        return [f"{where}: {e}"]
    if not target.is_file():
        return [f"{where}: file does not exist"]

    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    total = len(lines)

    if not (1 <= loc.start_line <= loc.end_line <= total):
        return [f"{where}: invalid line range, the file has {total} lines"]
    
    problems = []
    span = loc.end_line - loc.start_line + 1

    if span > MAX_EXCERPT_LINES:
        problems.append(f"{where}: cites {span} lines, the limit is {MAX_EXCERPT_LINES}")
    
    real = normalize(lines[loc.start_line-1:loc.end_line])
    claimed = normalize(loc.excerpt.splitlines())
    if claimed != real:
        spots = locate(lines, loc.excerpt)
        if len(spots) == 1:
            start, end = spots[0]
            problems.append(
                f"{where}: wrong line numbers. This excerpt is actually at lines {start}-{end}. "
                f"Use start_line={start} and end_line={end}."
            )
        elif len(spots) > 1:
            problems.append(
                f"{where}: this excerpt appears {len(spots)} times in the file, at {spots[:3]}. "
                f"Add more lines so it is unique."
            )
        else:
            problems.append(
                f"{where}: this excerpt was not found anywhere in {loc.path}. "
                f"Copy the code exactly from read_file."
            )
    return problems
    
def check_finding(repo:Path, finding:ResearchFinding) -> list[str]:
    if not finding.locations:
        return ["the finding cites no coding locations"]
    problems = []
    for loc in finding.locations:
        problems.extend(check_location(repo, loc))
    return problems

if __name__ == "__main__":
    repo = SETTINGS.target_repo_path
    real_lines = (repo / "tinydb" / "table.py").read_text(encoding="utf-8").splitlines()
    def make(path, start, end, excerpt):
        return ResearchFinding(
            issue_id="test",
            summary="test",
            locations=[CodeLocation(path=path, start_line=start, end_line=end,
                                    excerpt=excerpt, why_relevant="test")],
            suspected_cause="test",
            confidence="low",
        )
    good_excerpt = "\n".join(real_lines[0:4])
    cases = {
        "honest":          make("tinydb/table.py", 1, 4, good_excerpt),
        "fake file":       make("tinydb/fake.py", 1, 4, good_excerpt),
        "bad lines":       make("tinydb/table.py", 900, 950, good_excerpt),
        "too long":        make("tinydb/table.py", 1, 80, "\n".join(real_lines[0:80])),
        "invented code":   make("tinydb/table.py", 1, 4, "def hacked():\n    pass"),
        "unsafe path":     make("../../.ssh/id_rsa", 1, 4, good_excerpt),
    }

    for name, finding in cases.items():
        problems = check_finding(repo, finding)
        status = "PASS" if not problems else "FAIL"
        print(f"{status:4} {name:14} {problems}")