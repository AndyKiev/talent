import PeopleIcon from "@mui/icons-material/People";
import RateReviewIcon from "@mui/icons-material/RateReview";
import SchoolIcon from "@mui/icons-material/School";
import PersonSearchIcon from "@mui/icons-material/PersonSearch";
import AdminPanelSettingsIcon from "@mui/icons-material/AdminPanelSettings";
import TuneIcon from "@mui/icons-material/Tune";
import type { ElementType } from "react";
import type { AppSetting } from "./settingsApi";

export interface SettingsGroup {
    key: string;
    labelKey: string;
    descriptionKey: string;
    Icon: ElementType;
    color: string;
}

export const SETTINGS_GROUPS: SettingsGroup[] = [
    {
        key: "employees",
        labelKey: "settingsGroupEmployees",
        descriptionKey: "settingsGroupEmployeesDesc",
        Icon: PeopleIcon,
        color: "#0ea5e9",
    },
    {
        key: "people_review",
        labelKey: "settingsGroupPeopleReview",
        descriptionKey: "settingsGroupPeopleReviewDesc",
        Icon: RateReviewIcon,
        color: "#1e87e9",
    },
    {
        key: "training",
        labelKey: "settingsGroupTraining",
        descriptionKey: "settingsGroupTrainingDesc",
        Icon: SchoolIcon,
        color: "#f65c6b",
    },
    {
        key: "recruitment",
        labelKey: "settingsGroupRecruitment",
        descriptionKey: "settingsGroupRecruitmentDesc",
        Icon: PersonSearchIcon,
        color: "#e97a1e",
    },
    {
        key: "admin",
        labelKey: "settingsGroupAdmin",
        descriptionKey: "settingsGroupAdminDesc",
        Icon: AdminPanelSettingsIcon,
        color: "#8b5cf6",
    },
    {
        key: "general",
        labelKey: "settingsGroupGeneral",
        descriptionKey: "settingsGroupGeneralDesc",
        Icon: TuneIcon,
        color: "#10b981",
    },
];

export const GENERAL_GROUP_KEY = "general";

const GROUP_KEYS = new Set(SETTINGS_GROUPS.map((g) => g.key));

export const SETTINGS_GROUP_BY_KEY: Record<string, SettingsGroup> = Object.fromEntries(
    SETTINGS_GROUPS.map((g) => [g.key, g]),
);

export const SURNAME_FIRST_KEY = "surname_first_in_names";

export const SETTING_GROUP_BY_KEY: Record<string, string> = {
    employee_default_level_persist: "employees",
    employee_create_allow_talent_period: "employees",
    employee_photos_enabled: "employees",
    headcount_plan_enabled: "employees",
    employee_select_target: "employees",
    mission_max_duration_months: "employees",
    mission_max_kpis: "employees",
    mission_max_active: "employees",
    mission_cards_per_row: "employees",
    people_review_edit_talent_status: "people_review",
    idp_min_missions: "people_review",
    idp_max_missions: "people_review",
    idp_allow_full_competence_list: "people_review",
    pr_summary_min_options: "people_review",
    idp_kpi_max_length: "people_review",
    people_review_summary_full_competence_list: "people_review",
    review_session_filter_by_department: "people_review",
    review_session_filter_job_categories: "people_review",
    review_session_filter_employee_statuses: "people_review",
    tempo_show_proposed_level_basic: "people_review",
    tempo_show_proposed_level_same: "people_review",
    people_review_prefetch_employees: "people_review",
    people_review_prefetch_max_employees: "people_review",
    people_review_show_trainings: "people_review",
    oversight_assign_max_levels_up: "people_review",
    people_review_section_order: "people_review",
    training_module_enabled: "training",
    recruitment_module_enabled: "recruitment",
    pipeline_drag_confirm: "recruitment",
    interview_max_interviewers: "recruitment",
    job_apply_category_on_create: "admin",
    plan_max_active_sessions: "admin",
    plan_max_pending_sessions: "admin",
    employee_photo_max_mb: "admin",
    employee_photo_max_dimension: "admin",
    employee_photo_jpeg_quality: "admin",
    department_type_organigram_depth: "admin",
    self_registration_enabled: "general",
    default_menu: "general",
    surname_first_in_names: "general",
    person_last_name_change_female_only: "admin",
};

export function groupForKey(key: string): string {
    const g = SETTING_GROUP_BY_KEY[key];
    return g && GROUP_KEYS.has(g) ? g : GENERAL_GROUP_KEY;
}

export function groupForSetting(setting: AppSetting, byId: Map<number, AppSetting>): string {
    if (setting.parent_id != null) {
        const parent = byId.get(setting.parent_id);
        if (parent) return groupForSetting(parent, byId);
    }
    const key = SETTING_GROUP_BY_KEY[setting.key];
    return key && GROUP_KEYS.has(key) ? key : GENERAL_GROUP_KEY;
}
