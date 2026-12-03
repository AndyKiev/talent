import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.api_v1.employee.employee_repository import EmployeeRepository
from backend.api_v1.employee.employee_service import EmployeeService
from backend.database.db_helper import db_helper
from fastapi import HTTPException
from sqlalchemy import text

ADMIN_CODE = "UKR7101004"


async def main() -> None:
    deleted = 0
    blocked: list[tuple[str, str]] = []

    async with db_helper.session_factory() as session:
        boot = EmployeeService(repository=EmployeeRepository(session=session), session=session)
        admin = await boot.get_by_code(ADMIN_CODE)
        admin.is_bypass = True
        print(f"Actor: {admin.code} (id={admin.id}) - will NOT be deleted.")

        service = EmployeeService(repository=EmployeeRepository(session=session), user=admin, session=session)

        rows = (
            await session.execute(
                text("SELECT id, code FROM employees WHERE code <> :admin ORDER BY id"),
                {"admin": ADMIN_CODE},
            )
        ).all()

        if not rows:
            print("No employees to delete (only the admin remains).")
            return

        print(f"Deleting {len(rows)} employee(s)...")
        for r in rows:
            emp_id, code = r._mapping["id"], r._mapping["code"]
            try:
                await service.delete_user(emp_id, force=True)
                deleted += 1
                print(f"  - {code} (id={emp_id}) deleted")
            except HTTPException as exc:
                if exc.status_code == 200:
                    deleted += 1
                    print(f"  - {code} (id={emp_id}) deleted")
                else:
                    await session.rollback()
                    blocked.append((code, str(exc.detail)))
                    print(f"  ! {code} (id={emp_id}) blocked: {exc.detail}")
            except Exception as exc:  # noqa: BLE001 - keep going, report at end
                await session.rollback()
                detail = getattr(exc, "resolved_message", None) or str(exc)
                blocked.append((code, detail))
                print(f"  ! {code} (id={emp_id}) error: {detail}")

    print(f"\nDelete complete: removed {deleted} employee(s); {len(blocked)} blocked/failed.")
    if blocked:
        print("Blocked/failed (authored content about others, or other refs):")
        for code, detail in blocked:
            print(f"  ! {code}: {detail}")


if __name__ == "__main__":
    asyncio.run(main())
