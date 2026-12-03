from typing import Generic, TypeVar

from pydantic import BaseModel

DataT = TypeVar("DataT")


class MutationResponse(BaseModel, Generic[DataT]):
    detail: str
    data: DataT
