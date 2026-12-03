from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer

from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_dependencies import (
    get_review_session_employee_dimension_type_service,
)
from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_schema import (
    ReviewSessionEmployeeDimensionType as RseDimensionTypeSchema,
)
from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_service import (
    ReviewSessionEmployeeDimensionTypeService,
)

router = APIRouter(
    prefix="/review_session_employee_dimension_types",
    tags=["Competence Summary Types"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get("", response_model=list[RseDimensionTypeSchema])
async def get_review_session_employee_dimension_types(
    service: Annotated[
        ReviewSessionEmployeeDimensionTypeService,
        Depends(get_review_session_employee_dimension_type_service),
    ],
):
    return await service.get_all(sort={"sort_order": "asc"})
