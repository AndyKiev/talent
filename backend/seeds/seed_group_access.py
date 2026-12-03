import asyncio

from sqlalchemy import select

from backend.api_v1.operation.operation_model import Operation
from backend.api_v1.permission_manifest.permission_manifest_service import (
    PermissionManifestService,
)
from backend.api_v1.user_group.user_group_model import UserGroup
from backend.database.db_helper import db_helper
from backend.main import app
from backend.seeds.access_graph import AccessGraph

HR_ESSENCES = [
    "review_dimension",
    "review_dimension_criterion",
    "review_level",
    "review_level_requirement",
    "language_level",
    "department_job_target",
    "recruitment_task",
    "recruitment_task_status",
    "recruitment_dimension",
    "job_requirement",
    "recruitment_candidate_source",
    "candidate",
    "recruitment_application",
    "interview",
    "recruitment_interview_feedback",
    "person_event",
]
HR_VIEW_ONLY_ESSENCES = [
    "department",
    "recruitment_application_status",
    "employee_mission",
    "employee_mission_kpi",
    "employee_mission_history",
]
HR_VERBS = ["view", "create", "modify", "delete"]
HR_GROUPS = ["HRM", "HRS"]

INTERVIEWER_GRANTS: dict[str, list[str]] = {
    "interview": ["view"],
    "candidate": ["view"],
    "recruitment_application": ["view"],
    "recruitment_application_status": ["view"],
    "recruitment_interview_feedback": ["view", "create"],
}


async def main():
    async with db_helper.session_factory() as s:
        groups = {n: i for n, i in (await s.execute(select(UserGroup.name, UserGroup.id)))}
        ops = {n: i for n, i in (await s.execute(select(Operation.name, Operation.id)))}
        acc = AccessGraph(s)
        await acc.load()

        manifest = await PermissionManifestService(s).build(app)
        admin_id = groups["admin"]
        admin_added = 0
        for perm in manifest["permissions"]:
            op_id = ops.get(perm["operation"])
            if not op_id:
                raise SystemExit(f"operation {perm['operation']!r} missing")
            eids = [await acc.essence_id(n) for n in perm["essences"]]
            set_id = await acc.set_id(eids)
            oesl_id = await acc.oesl_id(op_id, set_id)
            admin_added += acc.grant(admin_id, oesl_id)
        print(f"admin: +{admin_added} grants (now full access, {len(manifest['permissions'])} perms)")

        for gname in HR_GROUPS:
            group_id = groups.get(gname)
            if not group_id:
                print(f"  (group {gname} not found, skipped)")
                continue
            added = 0
            for ename in HR_ESSENCES:
                set_id = await acc.set_id([await acc.essence_id(ename)])
                for verb in HR_VERBS:
                    oesl_id = await acc.oesl_id(ops[verb], set_id)
                    added += acc.grant(group_id, oesl_id)
            for ename in HR_VIEW_ONLY_ESSENCES:
                set_id = await acc.set_id([await acc.essence_id(ename)])
                oesl_id = await acc.oesl_id(ops["view"], set_id)
                added += acc.grant(group_id, oesl_id)
            print(f"{gname}: +{added} grants (review-setup + language, CRUD)")

        interviewer_id = next(
            (i for name, i in groups.items() if name and name.lower() == "interviewer"),
            None,
        )
        if interviewer_id:
            added = 0
            for ename, verbs in INTERVIEWER_GRANTS.items():
                set_id = await acc.set_id([await acc.essence_id(ename)])
                for verb in verbs:
                    oesl_id = await acc.oesl_id(ops[verb], set_id)
                    added += acc.grant(interviewer_id, oesl_id)
            print(f"Interviewer: +{added} grants (interviews view + feedback)")
        else:
            print("  (group Interviewer not found, skipped - run the Phase B migration)")

        await s.commit()
        print("done.")


if __name__ == "__main__":
    asyncio.run(main())
