from typing import Literal

from pydantic import BaseModel

Stage = Literal[
    "RESEARCHING", "PLANNING", "TESTING",
    "IMPLEMENTING", "REVIEWING", "AWAITING_APPROVAL",
]

Outcome = Literal["success", "failure", "blocked", "error"]


class StageLog(BaseModel):
    run_id: str
    issue: str
    stage: Stage
    agent: str
    attempt: int
    tokens_in: int
    tokens_out: int
    cost_usd: float
    duration_ms: int
    outcome: Outcome
    lines_fixed: int = 0