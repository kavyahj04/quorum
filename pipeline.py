import sys
import time

from agents import MaxTurnsExceeded

from checker import check_finding, fix_line_numbers
from config import load_settings
from findings import ResearchFinding
from observability.logger import cost_usd, new_run_id, write_log
from observability.schema import StageLog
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

def run(issue_id: str) -> ResearchFinding:
    run_id = new_run_id()
    result = None
    feedback = ""
    total_cost = 0.0

    for attempt in range(1, SETTINGS.max_attempts+1):
        started = time.perf_counter()
        fixed = 0
        try:
            result = research(issue_id) if result is None else revise(result, feedback)
            usage = result.context_wrapper.usage
            fixed = fix_line_numbers(SETTINGS.target_repo_path, result.final_output)
            problems = check_finding(SETTINGS.target_repo_path, result.final_output)
            outcome = "failure" if problems else "success"
        except MaxTurnsExceeded as e:
            # result keeps its old value, so the next attempt repeats this step.
            usage = e.run_data.context_wrapper.usage
            problems = [f"the agent used all {SETTINGS.max_turns} turns without an answer"]
            outcome = "error"
        seconds = time.perf_counter() - started

        cost = cost_usd(SETTINGS.model, usage.input_tokens, usage.output_tokens)
        total_cost += cost

        write_log(StageLog(
            run_id=run_id,
            issue=issue_id,
            stage="RESEARCHING",
            agent="Researcher",
            attempt=attempt,
            tokens_in=usage.input_tokens,
            tokens_out=usage.output_tokens,
            cost_usd=cost,
            duration_ms=int(seconds * 1000),
            outcome=outcome,
            lines_fixed = fixed
        ))
        print(f"Attempt {attempt}: {len(problems)} problems, {fixed} line numbers fixed, "
              f"{usage.input_tokens + usage.output_tokens} tokens, ${cost:.4f}, {seconds:.1f}s")

       
        if not problems:
            print(f"PASS (run {run_id}, total ${total_cost:.4f})")
            return result.final_output

        for problem in problems:
            print(" -", problem)

        if total_cost >= SETTINGS.cost_ceiling_usd:
            print(f"STOPPED: cost ceiling ${SETTINGS.cost_ceiling_usd} reached")
            return None
        if outcome != "error":
            feedback = feedback_for(problems)

    print(f"FAIL (run {run_id}, total ${total_cost:.4f})")
    return None

if __name__ == "__main__":
    issue_id = sys.argv[1] if len(sys.argv) > 1 else "591"
    ok = run(issue_id)
    sys.exit(0 if ok else 1)