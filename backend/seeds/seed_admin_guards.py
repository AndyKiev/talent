import asyncio

from sqlalchemy import select

from backend.api_v1.operation.operation_model import Operation
from backend.api_v1.user_group.user_group_model import UserGroup
from backend.database.db_helper import db_helper
from backend.seeds.access_graph import AccessGraph

SPEC: dict[str, list[str]] = {
    "setting_value_type": ["view", "create", "modify", "delete"],
    "process": ["view", "create", "modify", "delete"],
    "process_role": ["view", "create", "modify", "delete"],
    "process_role_holder": ["view", "create", "modify", "delete", "link"],
    "app_setting": ["create", "modify", "delete"],
    "language_level": ["create", "modify", "delete"],
    "review_dimension": ["create", "modify", "delete"],
    "review_dimension_criterion": ["create", "modify", "delete"],
    "review_level": ["create", "modify", "delete"],
    "review_level_requirement": ["create", "modify", "delete"],
    "employee_mission": ["view", "create", "modify", "delete"],
    "employee_mission_status": ["view", "create", "modify", "delete"],
    "employee_mission_kpi": ["view", "create", "modify", "delete"],
    "employee_mission_dimension_link": ["view", "create", "modify", "delete", "link"],
    "employee_mission_comment": ["view", "create", "modify", "delete"],
    "employee_development_vision": ["view", "create", "modify", "delete"],
    "employee_mission_history": ["view"],
    "employee_recommended_training": ["view", "create", "modify", "delete"],
    "employee_recommended_training_status": ["view"],
    "testing": ["view", "create"],
}

TARGET_GROUP = "admin"


async def main():
    async with db_helper.session_factory() as s:
        group_id = (await s.execute(select(UserGroup.id).where(UserGroup.name == TARGET_GROUP))).scalar_one_or_none()
        if not group_id:
            raise SystemExit(f"user group {TARGET_GROUP!r} not found")

        ops = {n: i for n, i in (await s.execute(select(Operation.name, Operation.id)))}
        acc = AccessGraph(s)
        await acc.load()

        granted = 0
        for essence_name, verbs in SPEC.items():
            essence_id = await acc.essence_id(essence_name)
            set_id = await acc.set_id([essence_id])
            for verb in verbs:
                op_id = ops.get(verb)
                if not op_id:
                    raise SystemExit(f"operation {verb!r} missing from operations table")
                oesl_id = await acc.oesl_id(op_id, set_id)
                if acc.grant(group_id, oesl_id):
                    granted += 1
                    print(f"  grant {TARGET_GROUP}: ({verb}, {{{essence_name}}})")
        await s.commit()
        print(f"done. new grants added: {granted}")


if __name__ == "__main__":
    asyncio.run(main())
