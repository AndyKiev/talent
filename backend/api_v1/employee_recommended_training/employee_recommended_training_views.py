from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee_recommended_training.employee_recommended_training_dependencies import (
    get_employee_recommended_training_service,
)
from backend.api_v1.employee_recommended_training.employee_recommended_training_schema import (
    EmployeeRecommendedTraining as RecommendedTrainingSchema,
)
from backend.api_v1.employee_recommended_training.employee_recommended_training_schema import (
    EmployeeRecommendedTrainingCreate,
    EmployeeRecommendedTrainingList,
    EmployeeRecommendedTrainingReorder,
    EmployeeRecommendedTrainingUpdate,
    RecommendedTrainingStatusSchema,
)
from backend.api_v1.employee_recommended_training.employee_recommended_training_service import (
    EmployeeRecommendedTrainingService,
)
from backend.api_v1.employee_recommended_training_status.employee_recommended_training_status_model import (
    EmployeeRecommendedTrainingStatus,
)
from backend.api_v1.review_session_employee.people_review_access import (
    PeopleReviewScopedGuard,
)
from backend.database.db_helper import db_helper
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/employee_recommended_trainings",
    tags=["Employee Recommended Trainings"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get("/statuses", response_model=list[RecommendedTrainingStatusSchema])
async def get_recommended_training_statuses(
    session: AsyncSession = Depends(db_helper.session_getter),
):
    rows = (
        await session.execute(
            select(EmployeeRecommendedTrainingStatus).order_by(
                EmployeeRecommendedTrainingStatus.sort_order,
                EmployeeRecommendedTrainingStatus.id,
            )
        )
    ).scalars()
    return list(rows)


@router.get(
    "/employee/{employee_id}",
    response_model=EmployeeRecommendedTrainingList,
    dependencies=[PeopleReviewScopedGuard(OperationVerb.VIEW, EssenceName.EMPLOYEE_RECOMMENDED_TRAINING)],
)
async def get_employee_recommended_trainings(
    employee_id: int,
    service: Annotated[
        EmployeeRecommendedTrainingService,
        Depends(get_employee_recommended_training_service),
    ],
    include_inactive: bool = Query(False),
):
    return await service.get_for_employee(employee_id, include_inactive=include_inactive)


@router.post(
    "/employee/{employee_id}",
    response_model=MutationResponse[RecommendedTrainingSchema],
    status_code=status.HTTP_201_CREATED,
)
async def create_employee_recommended_training(
    employee_id: int,
    payload: EmployeeRecommendedTrainingCreate,
    service: Annotated[
        EmployeeRecommendedTrainingService,
        Depends(get_employee_recommended_training_service),
    ],
):
    return await service.create_for_employee(employee_id, payload)


@router.post(
    "/employee/{employee_id}/reorder",
    response_model=MutationResponse[None],
)
async def reorder_employee_recommended_trainings(
    employee_id: int,
    payload: EmployeeRecommendedTrainingReorder,
    service: Annotated[
        EmployeeRecommendedTrainingService,
        Depends(get_employee_recommended_training_service),
    ],
):
    return await service.reorder_for_employee(employee_id, payload.ordered_ids)


@router.patch("/{training_id}", response_model=MutationResponse[RecommendedTrainingSchema])
async def update_recommended_training(
    training_id: int,
    payload: EmployeeRecommendedTrainingUpdate,
    service: Annotated[
        EmployeeRecommendedTrainingService,
        Depends(get_employee_recommended_training_service),
    ],
):
    return await service.update_training(training_id, payload)


@router.delete("/{training_id}", status_code=status.HTTP_200_OK)
async def delete_recommended_training(
    training_id: int,
    service: Annotated[
        EmployeeRecommendedTrainingService,
        Depends(get_employee_recommended_training_service),
    ],
):
    await service.delete_training(training_id)
