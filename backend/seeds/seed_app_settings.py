import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import asyncio

from sqlalchemy import select

from backend.api_v1.app_setting.app_setting_model import AppSetting
from backend.api_v1.setting_value_type.setting_value_type_model import SettingValueType
from backend.database.db_helper import db_helper

VALUE_TYPES = [
    {"key": "boolean", "name": "Boolean"},
    {"key": "integer", "name": "Integer"},
    {"key": "date", "name": "Date"},
    {"key": "json", "name": "JSON / config"},
]

APP_SETTINGS = [
    {
        "key": "people_review_edit_talent_status",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingPeopleReviewEditTalentStatus",
        "description_key": "settingPeopleReviewEditTalentStatusDesc",
    },
    {
        "key": "idp_min_missions",
        "value": 1,
        "value_type_key": "integer",
        "label_key": "settingIdpMinMissions",
        "description_key": "settingIdpMinMissionsDesc",
    },
    {
        "key": "idp_max_missions",
        "value": 5,
        "value_type_key": "integer",
        "label_key": "settingIdpMaxMissions",
        "description_key": "settingIdpMaxMissionsDesc",
        "user_overridable": True,
    },
    {
        "key": "idp_allow_full_competence_list",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingIdpAllowFullCompetenceList",
        "description_key": "settingIdpAllowFullCompetenceListDesc",
    },
    {
        "key": "pr_summary_min_options",
        "value": 2,
        "value_type_key": "integer",
        "label_key": "settingPrSummaryMinOptions",
        "description_key": "settingPrSummaryMinOptionsDesc",
        "visible_to_regular": True,
    },
    {
        "key": "idp_kpi_max_length",
        "value": 126,
        "value_type_key": "integer",
        "label_key": "settingIdpKpiMaxLength",
        "description_key": "settingIdpKpiMaxLengthDesc",
        "visible_to_regular": True,
    },
    {
        "key": "mission_max_duration_months",
        "value": 36,
        "value_type_key": "integer",
        "label_key": "settingMissionMaxDurationMonths",
        "description_key": "settingMissionMaxDurationMonthsDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "department_type_organigram_depth",
        "value": 3,
        "value_type_key": "integer",
        "label_key": "settingDepartmentTypeOrganigramDepth",
        "description_key": "settingDepartmentTypeOrganigramDepthDesc",
        "user_override_allowed": False,
    },
    {
        "key": "mission_max_kpis",
        "value": 2,
        "value_type_key": "integer",
        "label_key": "settingMissionMaxKpis",
        "description_key": "settingMissionMaxKpisDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "mission_max_active",
        "value": 5,
        "value_type_key": "integer",
        "label_key": "settingMissionMaxActive",
        "description_key": "settingMissionMaxActiveDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "mission_cards_per_row",
        "value": 2,
        "value_type_key": "integer",
        "label_key": "settingMissionCardsPerRow",
        "description_key": "settingMissionCardsPerRowDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "interview_max_interviewers",
        "value": 3,
        "value_type_key": "integer",
        "label_key": "settingInterviewMaxInterviewers",
        "description_key": "settingInterviewMaxInterviewersDesc",
        "user_override_allowed": False,
    },
    {
        "key": "plan_max_active_sessions",
        "value": 2,
        "value_type_key": "integer",
        "label_key": "settingPlanMaxActiveSessions",
        "description_key": "settingPlanMaxActiveSessionsDesc",
        "user_override_allowed": False,
    },
    {
        "key": "plan_max_pending_sessions",
        "value": 1,
        "value_type_key": "integer",
        "label_key": "settingPlanMaxPendingSessions",
        "description_key": "settingPlanMaxPendingSessionsDesc",
        "user_override_allowed": False,
    },
    {
        "key": "employee_photo_max_mb",
        "value": 8,
        "value_type_key": "integer",
        "label_key": "settingEmployeePhotoMaxMb",
        "description_key": "settingEmployeePhotoMaxMbDesc",
        "user_override_allowed": False,
    },
    {
        "key": "employee_photo_max_dimension",
        "value": 320,
        "value_type_key": "integer",
        "label_key": "settingEmployeePhotoMaxDimension",
        "description_key": "settingEmployeePhotoMaxDimensionDesc",
        "user_override_allowed": False,
    },
    {
        "key": "employee_photo_jpeg_quality",
        "value": 80,
        "value_type_key": "integer",
        "label_key": "settingEmployeePhotoJpegQuality",
        "description_key": "settingEmployeePhotoJpegQualityDesc",
        "user_override_allowed": False,
    },
    {
        "key": "people_review_summary_full_competence_list",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingPeopleReviewSummaryFullCompetenceList",
        "description_key": "settingPeopleReviewSummaryFullCompetenceListDesc",
        "user_override_allowed": False,
    },
    {
        "key": "employee_default_level_persist",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingEmployeeDefaultLevelPersist",
        "description_key": "settingEmployeeDefaultLevelPersistDesc",
    },
    {
        "key": "review_session_filter_by_department",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingReviewSessionFilterByDepartment",
        "description_key": "settingReviewSessionFilterByDepartmentDesc",
    },
    {
        "key": "employee_create_allow_talent_period",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingEmployeeCreateAllowTalentPeriod",
        "description_key": "settingEmployeeCreateAllowTalentPeriodDesc",
    },
    {
        "key": "review_session_filter_job_categories",
        "value": ["manager"],
        "value_type_key": "json",
        "label_key": "settingReviewSessionFilterJobCategories",
        "description_key": "settingReviewSessionFilterJobCategoriesDesc",
        "options_source": "job_categories",
        "user_override_allowed": False,
    },
    {
        "key": "review_session_filter_employee_statuses",
        "value": ["working"],
        "value_type_key": "json",
        "label_key": "settingReviewSessionFilterEmployeeStatuses",
        "description_key": "settingReviewSessionFilterEmployeeStatusesDesc",
        "options_source": "employee_statuses",
        "user_override_allowed": False,
    },
    {
        "key": "job_apply_category_on_create",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingJobApplyCategoryOnCreate",
        "description_key": "settingJobApplyCategoryOnCreateDesc",
    },
    {
        "key": "self_registration_enabled",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingSelfRegistrationEnabled",
        "description_key": "settingSelfRegistrationEnabledDesc",
        "user_override_allowed": False,
    },
    {
        "key": "employee_photos_enabled",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingEmployeePhotosEnabled",
        "description_key": "settingEmployeePhotosEnabledDesc",
    },
    {
        "key": "employee_photos_employees_menu",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosEmployeesMenu",
        "description_key": "settingEmployeePhotosEmployeesMenuDesc",
    },
    {
        "key": "employee_photos_people_review",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosPeopleReview",
        "description_key": "settingEmployeePhotosPeopleReviewDesc",
    },
    {
        "key": "employee_photos_review_comments",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosReviewComments",
        "description_key": "settingEmployeePhotosReviewCommentsDesc",
    },
    {
        "key": "employee_photos_presentation_session",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosPresentationSession",
        "description_key": "settingEmployeePhotosPresentationSessionDesc",
    },
    {
        "key": "employee_photos_presentation_individual",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosPresentationIndividual",
        "description_key": "settingEmployeePhotosPresentationIndividualDesc",
    },
    {
        "key": "employee_photos_presentation_pptx",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosPresentationPptx",
        "description_key": "settingEmployeePhotosPresentationPptxDesc",
    },
    {
        "key": "employee_photos_organigram",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "employee_photos_enabled",
        "label_key": "settingEmployeePhotosOrganigram",
        "description_key": "settingEmployeePhotosOrganigramDesc",
        "user_overridable": True,
    },
    {
        "key": "tempo_show_proposed_level_basic",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingTempoShowProposedLevelBasic",
        "description_key": "settingTempoShowProposedLevelBasicDesc",
        "user_overridable": True,
    },
    {
        "key": "tempo_show_proposed_level_same",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingTempoShowProposedLevelSame",
        "description_key": "settingTempoShowProposedLevelSameDesc",
        "user_overridable": True,
    },
    {
        "key": "training_module_enabled",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingTrainingModuleEnabled",
        "description_key": "settingTrainingModuleEnabledDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "recruitment_module_enabled",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingRecruitmentModuleEnabled",
        "description_key": "settingRecruitmentModuleEnabledDesc",
        "user_override_allowed": False,
    },
    {
        "key": "pipeline_drag_confirm",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingPipelineDragConfirm",
        "description_key": "settingPipelineDragConfirmDesc",
        "user_override_allowed": True,
    },
    {
        "key": "people_review_show_trainings",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingPeopleReviewShowTrainings",
        "description_key": "settingPeopleReviewShowTrainingsDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "training_module_delete_data_on_disable",
        "value": False,
        "value_type_key": "boolean",
        "parent_key": "training_module_enabled",
        "label_key": "settingTrainingModuleDeleteDataOnDisable",
        "description_key": "settingTrainingModuleDeleteDataOnDisableDesc",
        "user_override_allowed": False,
    },
    {
        "key": "people_review_prefetch_employees",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingPeopleReviewPrefetchEmployees",
        "description_key": "settingPeopleReviewPrefetchEmployeesDesc",
        "user_overridable": True,
        "visible_to_regular": True,
    },
    {
        "key": "people_review_prefetch_max_employees",
        "value": 5,
        "value_type_key": "integer",
        "label_key": "settingPeopleReviewPrefetchMaxEmployees",
        "description_key": "settingPeopleReviewPrefetchMaxEmployeesDesc",
        "user_override_allowed": False,
        "visible_to_regular": True,
    },
    {
        "key": "headcount_plan_enabled",
        "value": False,
        "value_type_key": "boolean",
        "label_key": "settingHeadcountPlanEnabled",
        "description_key": "settingHeadcountPlanEnabledDesc",
        "user_override_allowed": False,
    },
    {
        "key": "headcount_plan_fact_humans_only",
        "value": True,
        "value_type_key": "boolean",
        "parent_key": "headcount_plan_enabled",
        "label_key": "settingHeadcountPlanFactHumansOnly",
        "description_key": "settingHeadcountPlanFactHumansOnlyDesc",
        "user_override_allowed": False,
    },
    {
        "key": "employee_select_target",
        "value": 1,
        "value_type_key": "integer",
        "label_key": "settingEmployeeSelectTarget",
        "description_key": "settingEmployeeSelectTargetDesc",
        "options_source": "employee_select_target",
        "user_overridable": True,
    },
    {
        "key": "oversight_assign_max_levels_up",
        "value": 2,
        "value_type_key": "integer",
        "label_key": "settingOversightAssignMaxLevelsUp",
        "description_key": "settingOversightAssignMaxLevelsUpDesc",
        "user_override_allowed": False,
    },
    {
        "key": "people_review_section_order",
        "value": ["employee_data", "analysis", "competences"],
        "value_type_key": "json",
        "label_key": "settingPeopleReviewSectionOrder",
        "description_key": "settingPeopleReviewSectionOrderDesc",
        "user_overridable": True,
    },
    {
        "key": "default_menu",
        "value": 1,
        "value_type_key": "integer",
        "label_key": "settingDefaultMenu",
        "description_key": "settingDefaultMenuDesc",
        "user_overridable": True,
        "options_source": "menus",
    },
    {
        "key": "person_last_name_change_female_only",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingPersonLastNameChangeFemaleOnly",
        "description_key": "settingPersonLastNameChangeFemaleOnlyDesc",
        "user_override_allowed": False,
    },
    {
        "key": "surname_first_in_names",
        "value": True,
        "value_type_key": "boolean",
        "label_key": "settingSurnameFirstInNames",
        "description_key": "settingSurnameFirstInNamesDesc",
        "user_overridable": True,
    },
]


async def seed_app_settings():
    async with db_helper.session_factory() as session:
        type_by_key: dict[str, SettingValueType] = {}
        for vt in VALUE_TYPES:
            result = await session.execute(select(SettingValueType).where(SettingValueType.key == vt["key"]))
            existing = result.scalar_one_or_none()
            if not existing:
                existing = SettingValueType(key=vt["key"], name=vt["name"])
                session.add(existing)
                await session.flush()
                print(f"Seeded value type: {vt['key']}")
            type_by_key[vt["key"]] = existing

        for s in APP_SETTINGS:
            result = await session.execute(select(AppSetting).where(AppSetting.key == s["key"]))
            if result.scalar_one_or_none():
                print(f"App setting '{s['key']}' already seeded, skipping.")
                continue
            session.add(
                AppSetting(
                    key=s["key"],
                    value=s["value"],
                    value_type_id=type_by_key[s["value_type_key"]].id,
                    label_key=s["label_key"],
                    description_key=s["description_key"],
                    user_overridable=s.get("user_overridable", False),
                    options_source=s.get("options_source"),
                    user_override_allowed=s.get("user_override_allowed", True),
                    visible_to_all_groups=s.get("visible_to_all_groups", True),
                    visible_to_regular=s.get("visible_to_regular", False),
                )
            )
            print(f"Seeded app setting: {s['key']}")
        await session.flush()

        result = await session.execute(select(AppSetting.key, AppSetting.id))
        id_by_key = {row[0]: row[1] for row in result.all()}
        for s in APP_SETTINGS:
            parent_key = s.get("parent_key")
            if not parent_key:
                continue
            child = await session.scalar(select(AppSetting).where(AppSetting.key == s["key"]))
            parent_id = id_by_key.get(parent_key)
            if child is not None and parent_id and child.parent_id != parent_id:
                child.parent_id = parent_id
                print(f"Linked '{s['key']}' -> parent '{parent_key}'")

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_app_settings())
