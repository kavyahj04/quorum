import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen = True)
class Settings:
    target_repo_path: Path
    model : str
    max_turns: int
    max_attempts : int
    cost_ceiling_usd : float
    sandbox_timeout_seconds : int

def load_settings() -> Settings :
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is missing from .env")
    
    repo_text = os.getenv("TARGET_REPO_PATH")
    if not repo_text:
        raise RuntimeError("TARGET_REPO_PATH is missing from .env")
    
    repo = Path(repo_text).expanduser().resolve()
    if not repo.is_dir():
        raise RuntimeError(f"TARGET_REPO_PATH is not a folder: {repo}")

    return Settings(
        target_repo_path=repo,
        model=os.getenv("QUORUM_MODEL", "gpt-4.1-mini"),
        max_turns=int(os.getenv("MAX_TURNS", "20")),
        max_attempts=int(os.getenv("MAX_ATTEMPTS", "3")),
        cost_ceiling_usd=float(os.getenv("COST_CEILING_USD", "2.00")),
        sandbox_timeout_seconds=int(os.getenv("SANDBOX_TIMEOUT_SECONDS", "120")),
    )

if __name__ == "__main__":      
    print(load_settings())