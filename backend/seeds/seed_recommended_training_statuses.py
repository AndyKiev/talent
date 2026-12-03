import asyncio
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sqlalchemy import select

from backend.api_v1.employee_recommended_training_status.employee_recommended_training_status_model import (
    IN_PROCESS,
    PASSED,
    PLANNED,
    RECOMMENDED,
    EmployeeRecommendedTrainingStatus,
)
from backend.database.db_helper import db_helper

STATUSES = [
    (RECOMMENDED, "Recommended, not acted on yet", 10),
    (PLANNED, "The employee has scheduled it", 20),
    (IN_PROCESS, "Currently being taken", 30),
    (PASSED, "Completed", 40),
]


async def main() -> None:
    async with db_helper.session_factory() as session:
        existing = {k for (k,) in await session.execute(select(EmployeeRecommendedTrainingStatus.key))}
        added = 0
        for key, description, sort_order in STATUSES:
            if key in existing:
                print(f"  recommended training status '{key}' already seeded, skipping.")
                continue
            session.add(EmployeeRecommendedTrainingStatus(key=key, description=description, sort_order=sort_order))
            added += 1
            print(f"  seeded recommended training status '{key}'")
        await session.commit()
        print(f"done. new statuses: {added}")


if __name__ == "__main__":
    asyncio.run(main())
