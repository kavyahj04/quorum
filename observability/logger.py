import uuid
from pathlib import Path

from observability.schema import StageLog

LOG_FILE = Path(__file__).resolve().parent.parent/"logs"/"runs.jsonl"

PRICES_PER_MILLION = {
    "gpt-4.1-mini" : (0.40, 1.60),
}

def new_run_id() -> str :
    return uuid.uuid4().hex[:8]

def cost_usd(model:str, tokens_in:int, tokens_out:int) -> float:
    price_in, price_out = PRICES_PER_MILLION.get(model, (0.0, 0.0))
    return round((tokens_in * price_in + tokens_out * price_out) / 1_000_000, 6)

def write_log(entry: StageLog) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(entry.model_dump_json() + "\n")
