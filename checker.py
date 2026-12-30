from pathlib import Path

from config import load_settings
from findings import CodeLocation, ResearchFinding
from safety import UnsafePathError, safe_path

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


def first_difference(lines:list[str], claimed:list[str], cited_start:int) -> str:
    """Say where an excerpt first differs from the file.

    Compares at the cited line if that fits best, otherwise where the excerpt matches longest.
    """
    kept = [(n, line.strip()) for n, line in enumerate(lines, start=1) if line.strip()]

    def same_lines(i: int) -> list[bool]:
        return [text == want for (_, text), want in zip(kept[i:], claimed)]

    def matching_prefix(i: int) -> int:
        same = same_lines(i)
        return same.index(False) if False in same else len(same)

    best = max(range(len(kept)), key=matching_prefix, default=0)
    size = matching_prefix(best)
    cited = next((i for i, (n, _) in enumerate(kept) if n >= cited_start), None)
    if cited is not None and sum(same_lines(cited)) >= max(size, 1):
        best, size = cited, matching_prefix(cited)
    elif size == 0:
        return f"Its first line {claimed[0]!r} is not in the file. "

    if best + size >= len(kept):
        return f"It continues past the end of the file with {claimed[size]!r}. "
    n, text = kept[best + size]
    return f"First difference at line {n}: excerpt has {claimed[size]!r}, file has {text!r}. "


def fix_line_numbers(repo:Path, finding:ResearchFinding) -> int:
    """Set the real line numbers of each excerpt found exactly once. Returns how many changed.

    The code itself is never changed, so check_finding still rejects code that is not in the file.
    """
    fixed = 0
    for loc in finding.locations:
        try:
            target = safe_path(repo, loc.path)
        except UnsafePathError:
            continue
        if not target.is_file():
            continue
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        spots = locate(lines, loc.excerpt)
        if len(spots) == 1 and spots[0] != (loc.start_line, loc.end_line):
            loc.start_line, loc.end_line = spots[0]
            fixed += 1
    return fixed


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

    claimed = normalize(loc.excerpt.splitlines())
    if not claimed:
        return [f"{where}: the excerpt is empty. Copy the code you are citing."]

    # An invalid range never matches, so locate() can still find the real lines.
    in_range = 1 <= loc.start_line <= loc.end_line <= total
    real = normalize(lines[loc.start_line-1:loc.end_line]) if in_range else None
    matches = real == claimed
    # Every place the excerpt really is in the file, as (start, end).
    spots = [(loc.start_line, loc.end_line)] if matches else locate(lines, loc.excerpt)

    # Send one message per location, so the feedback never contradicts itself.
    if not spots:
        return [
            (f"{where}: this excerpt was not found anywhere in {loc.path}. "
             f"{first_difference(lines, claimed, loc.start_line)}"
             f"Copy at most {MAX_EXCERPT_LINES} lines exactly from read_file, without skipping any.")
        ]
    if len(spots) > 1:
        places = ", ".join(f"{s}-{e}" for s, e in spots[:3])
        return [
            (f"{where}: this excerpt appears {len(spots)} times in the file, at lines {places}. "
             f"Use the exact start and end of the one you mean, at most {MAX_EXCERPT_LINES} lines.")
        ]

    # Exactly one place, so start and end are the real line numbers.
    start, end = spots[0]
    span = end - start + 1
    if span > MAX_EXCERPT_LINES:
        return [
            (f"{where}: this code is at lines {start}-{end}, which is {span} lines. "
             f"The limit is {MAX_EXCERPT_LINES}. Choose a smaller block inside lines {start}-{end}: "
             f"only the part that handles the issue, without the signature and docstring. "
             f"start_line must be the first line of that smaller block, so do not keep {start} "
             f"and just cut the end.")
        ]
    if not matches:
        return [
            (f"{where}: wrong line numbers. This excerpt is actually at lines {start}-{end}. "
             f"Use start_line={start} and end_line={end}.")
        ]
    return []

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
        "wrong numbers":   make("tinydb/table.py", 3, 6, good_excerpt),
        "bad lines":       make("tinydb/table.py", 900, 950, good_excerpt),
        "too long":        make("tinydb/table.py", 1, 80, "\n".join(real_lines[0:80])),
        "invented code":   make("tinydb/table.py", 1, 4, "def hacked():\n    pass"),
        "empty excerpt":   make("tinydb/table.py", 1, 4, ""),
        "unsafe path":     make("../../.ssh/id_rsa", 1, 4, good_excerpt),
    }

    for name, finding in cases.items():
        problems = check_finding(repo, finding)
        status = "PASS" if not problems else "FAIL"
        print(f"{status:4} {name:14} {problems}")