from pydantic import BaseModel, ConfigDict, Field

from backend.api_v1.employee_fact.employee_fact_schema import (
    EmployeeFact as EmployeeFactSchema,
)
from backend.api_v1.review_session_criterion.review_session_criterion_schema import (
    FrozenCriterionSchema,
)
from backend.api_v1.review_session_employee_evaluation.review_session_employee_evaluation_constants import (
    MAX_GRADE,
)


class CriterionScoreSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    criterion_index: int
    score: int


class CriterionScoreInput(BaseModel):
    criterion_index: int = Field(..., ge=0)
    score: int = Field(..., ge=1, le=MAX_GRADE)


class EvaluationBase(BaseModel):
    review_session_employee_id: int
    dimension_id: int


class EvaluationUpdate(BaseModel):
    score: int | None = Field(None, ge=0, le=MAX_GRADE)


class Evaluation(EvaluationBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    score: int | None = None
    mean_score: float | None = None
    facts: list[EmployeeFactSchema] = []
    improvements: list[EmployeeFactSchema] = []
    criterion_scores: list[CriterionScoreSchema] = []
    criteria: list[FrozenCriterionSchema] = []
    dimension_name: str = ""
    dimension_key: str = ""
    dimension_description: str | None = None
    dimension_is_active: bool = True
    dimension_color: str = "#1565C0"
    dimension_sort_order: int = 0


class EvaluationBulkUpdate(BaseModel):
    id: int
    criterion_scores: list[CriterionScoreInput] | None = None


class EvaluationFlipCompetence(BaseModel):
    criterion_index: int = Field(..., ge=0)
    new_score: int = Field(..., ge=1, le=MAX_GRADE)
    leaving_type_id: int
