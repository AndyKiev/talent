from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

TargetMode = Literal["total", "by_status"]


class MatrixJobDef(BaseModel):
    id: str
    key: str
    name: str


class MatrixJobGroupConfig(BaseModel):
    target_mode: TargetMode
    fact_mode: TargetMode
    jobs: list[MatrixJobDef] = []


class MatrixJobGroupDef(BaseModel):
    id: str
    key: str
    name: str
    config: MatrixJobGroupConfig


class MatrixTalentStatus(BaseModel):
    id: str
    key: str
    name: str


class MatrixDepartment(BaseModel):
    id: str
    key: str
    name: str
    region_id: str | None = None
    region_key: str | None = None
    region_name: str | None = None


class MatrixRegion(BaseModel):
    id: str
    key: str
    name: str
    sort_order: int


class MatrixEssences(BaseModel):
    talent_statuses: list[MatrixTalentStatus] = []
    job_groups: list[MatrixJobGroupDef] = []
    departments: list[MatrixDepartment] = []
    regions: list[MatrixRegion] = []


class MatrixStatusValue(BaseModel):
    pa: int | None = None
    po: int | None = None


class MatrixJobGroupCell(BaseModel):
    target: object | None = None
    fact: object | None = None
    pct: float | None = None


class MatrixSummary(BaseModel):
    base_target: int | None = None
    object_target: int | None = None
    fact: int | None = None
    pct: float | None = None


class MatrixRow(BaseModel):
    department_id: str | None = None
    department_key: str | None = None
    org_unit_key: str | None = None
    region_id: str | None = None
    region_key: str | None = None
    region_name: str | None = None
    label: str | None = None
    job_groups: dict[str, MatrixJobGroupCell] = {}
    summary: MatrixSummary


class MatrixMeta(BaseModel):
    version: str = "1.0"
    plan_session_id: int
    description: str


class PlanMatrix(BaseModel):
    matrix_meta: MatrixMeta
    essences: MatrixEssences
    grand_totals: MatrixRow
    data: list[MatrixRow]
