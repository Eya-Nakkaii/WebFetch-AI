from pydantic import BaseModel, ConfigDict, Field


class ResearchPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sub_questions: list[str] = Field(
        description="Up to 2 focused sub-questions that together help answer the main question."
    )


class VerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    score: float = Field(ge=0, le=1)
    issues: list[str]
