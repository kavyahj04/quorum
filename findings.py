from typing import Literal
from pydantic import BaseModel, Field

class CodeLocation(BaseModel):
    path : str = Field(description="File path relative to the repository root, like 'tinydb/table.py'.")
    start_line : int = Field(description="First line of the relevant code, counting from 1.")
    end_line: int = Field(description="Last line of the relevant code, inclusive.")
    excerpt: str = Field(description="The exact code from those lines, copied without changes.")
    why_relevant : str = Field(description="One or two sentences on how this code relates to the issue.")

class ResearchFinding(BaseModel):
    issue_id: str = Field(description="The issue id you investigated, like '591'.")
    summary: str = Field(description="The problem in plain words, in two or three sentences.")
    locations: list[CodeLocation] = Field(description="The code most related to the issue, most important first.")
    suspected_cause: str = Field(description="Your best explanation of what causes the bug, based on code you read.")
    confidence: Literal["low", "medium", "high"] = Field(description="How sure you are about the suspected cause.")


if __name__ == "__main__":
    import json

    example = ResearchFinding(
        issue_id = "591",
        summary = "Example Summary",
        locations = [
            CodeLocation(
                path = "tinydb/table.py",
                start_line = 249,
                end_line = 250,
                excerpt = "def search(self, cond: QueryLike) -> list[Document]: ",
                why_relevant= "Example reason"
            )
        ],
        suspected_cause = "Example cause",
        confidence = "medium"
    )

    print("== as JSON ==")
    print(example.model_dump_json(indent=2))

    print("\n== the schema the model will see ==")
    print(json.dumps(ResearchFinding.model_json_schema(), indent=2))

    print("\n== a bad value ==")
    try:
        ResearchFinding(**{**example.model_dump(), "confidence": "very high"})
    except Exception as e:
        print(type(e).__name__, "→", str(e).splitlines()[0])