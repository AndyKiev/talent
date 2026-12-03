from datetime import date

from pydantic import BaseModel, ConfigDict


class EvaluationInRSE(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    dimension_id: int
    score: int | None = None


class RseDimensionItem(BaseModel):
    review_session_employee_dimension_type_id: int
    review_session_employee_dimension_type_key: str
    dimension_id: int
    dimension_key: str
    dimension_name: str
    dimension_color: str
    sort_order: int = 0
    comments: list[str] = []


class RseDimensionInput(BaseModel):
    review_session_employee_dimension_type_id: int
    dimension_id: int
    comments: list[str] = []


class RseDimensionsUpdate(BaseModel):
    items: list[RseDimensionInput] = []


class RseResultItem(BaseModel):
    id: int
    text: str
    sort_order: int = 0


class RseResultInput(BaseModel):
    text: str


class RseResultsUpdate(BaseModel):
    items: list[RseResultInput] = []


class RseFeedbackItem(BaseModel):
    review_session_employee_feedback_type_id: int
    review_session_employee_feedback_type_key: str
    text: str


class RseFeedbackInput(BaseModel):
    review_session_employee_feedback_type_id: int
    text: str = ""


class RseFeedbacksUpdate(BaseModel):
    items: list[RseFeedbackInput] = []


class ReviewSessionEmployeeBase(BaseModel):
    session_id: int
    employee_id: int


class ReviewSessionEmployeeCreate(ReviewSessionEmployeeBase):
    pass


class ReviewSessionEmployeeUpdate(BaseModel):
    status: str | None = None


class ReviewSessionEmployeeFieldsUpdate(BaseModel):
    summary_full_competence_list: bool | None = None


class ReviewSessionEmployee(ReviewSessionEmployeeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    review_session_employee_status_id: int
    status: str
    employee_name: str = ""
    employee_code: str = ""
    session_name: str = ""
    session_status: str = "open"
    current_level_id: int | None = None
    birth_date: date | None = None
    hire_date: date | None = None
    job_assigned_date: date | None = None
    sex: str | None = None
    marital_status: str | None = None
    job_name: str | None = None
    main_department_name: str | None = None
    feedbacks: list[RseFeedbackItem] = []
    results: list[RseResultItem] = []
    dimensions: list[RseDimensionItem] = []
    summary_full_competence_list: bool = False
    evaluations: list[EvaluationInRSE] = []


class ReviewSessionEmployeeList(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: int
    employee_id: int
    review_session_employee_status_id: int
    status: str
    employee_name: str = ""
    employee_code: str = ""
    scored_count: int = 0
    facts_count: int = 0
    total_dimensions: int = 0
    queue_position: int | None = None


class ReviewSessionEmployeeReorder(BaseModel):
    session_id: int
    ordered_ids: list[int]
