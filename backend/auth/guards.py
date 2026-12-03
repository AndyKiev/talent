from typing import TYPE_CHECKING

from fastapi import Depends, params

from backend.auth.jwt_auth import has_access_set

if TYPE_CHECKING:
    from backend.utils.enums import EssenceName, OperationVerb


def Guard(
    operation: "str | OperationVerb",
    *essences: "str | EssenceName",
) -> params.Depends:
    return Depends(has_access_set(operation, *essences))
