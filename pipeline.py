import sys

from checker import check_finding
from config import load_settings
from researcher import research, revise

SETTINGS = load_settings()

def feedback_for(problems: list[str]) -> str:
    lines = "\n".join(f"-{p}" for p in problems)

    return(
        "Your finding failed these automatic checks:\n"
        f"{lines}\n"
        "Fix every problem. Re-read the code with read_file where needed, "
        "then return the corrected finding"
    )

def run(issue_id: str) -> bool:
    result = research(issue_id)

    for attempt in range(1, SETTINGS.max_attempts+1):
        finding = result.final_output
        problems = check_finding(SETTINGS.target_repo_path, finding)
        print(f"Attempt {attempt}: {len(finding.locations)} locations, {len(problems)} problems")

        if not problems:
            print("PASS")
            return True

        for problem in problems:
            print(" -", problem)
        if attempt < SETTINGS.max_attempts:
            result = revise(result, feedback_for(problems))
    
    print("FAIL")
    return False

if __name__ == "__main__":
    issue_id = sys.argv[1] if len(sys.argv) > 1 else "591"
    ok = run(issue_id)
    sys.exit(0 if ok else 1)