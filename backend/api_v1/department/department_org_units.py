from __future__ import annotations

from pydantic import BaseModel


TOP_ORG_UNIT_KEYS: frozenset[str] = frozenset({"board", "directorate", "store"})


class TopOrgUnit(BaseModel):
    id: int
    name: str


DepartmentIndex = dict[int, tuple[int | None, str, str]]


def resolve_top_org_unit(
    department_id: int,
    index: DepartmentIndex,
) -> TopOrgUnit | None:
    seen: set[int] = set()
    current: int | None = department_id
    while current is not None and current in index and current not in seen:
        seen.add(current)
        parent_id, name, key = index[current]
        if key in TOP_ORG_UNIT_KEYS:
            return TopOrgUnit(id=current, name=name)
        current = parent_id
    return None
