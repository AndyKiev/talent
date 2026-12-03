import TuneIcon from "@mui/icons-material/Tune";
import WorkIcon from "@mui/icons-material/Work";
import GroupIcon from "@mui/icons-material/Group";
import CategoryIcon from "@mui/icons-material/Category";
import ApartmentIcon from "@mui/icons-material/Apartment";
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import EditCalendarIcon from "@mui/icons-material/EditCalendar";
import TimelineIcon from "@mui/icons-material/Timeline";
import LinkIcon from "@mui/icons-material/Link";
import EventNoteIcon from "@mui/icons-material/EventNote";
import SwapHorizIcon from "@mui/icons-material/SwapHoriz";
import FlagIcon from "@mui/icons-material/Flag";
import WorkspacesIcon from "@mui/icons-material/Workspaces";
import LabelIcon from "@mui/icons-material/Label";
import FactCheckIcon from "@mui/icons-material/FactCheck";
import PlaylistAddCheckIcon from "@mui/icons-material/PlaylistAddCheck";
import RuleFolderIcon from "@mui/icons-material/RuleFolder";
import RateReviewIcon from "@mui/icons-material/RateReview";
import SupervisorAccountIcon from "@mui/icons-material/SupervisorAccount";
import SchoolIcon from "@mui/icons-material/School";
import PersonSearchIcon from "@mui/icons-material/PersonSearch";

import PersonIcon from "@mui/icons-material/Person";

import type { RawEssenceConfig } from "../../types/essence";

export const ESSENCES: RawEssenceConfig[] = [
    {
        parent: "admin",
        key: "persons",
        labelKey: "persons",
        descriptionKey: "personsDesc",
        Icon: PersonIcon,
        color: "#0ea5e9",
    },

    {
        parent: "admin",
        key: "talent",
        labelKey: "talent",
        descriptionKey: "talentDesc",
        Icon: TuneIcon,
        color: "#f50ba3",
        isGroup: true,
        groupKey: "talent",
    },
    {
        parent: "admin",
        key: "status_period_links",
        labelKey: "talentStatusPeriodLinks",
        descriptionKey: "talentStatusPeriodLinksDesc",
        Icon: LinkIcon,
        color: "#f33145",
        parentGroup: "talent",
    },
    {
        parent: "admin",
        key: "periods",
        labelKey: "talentPeriods",
        descriptionKey: "talentPeriodsDesc",
        Icon: TimelineIcon,
        color: "#0ea5e9",
        parentGroup: "talent",
    },
    {
        parent: "admin",
        key: "statuses",
        labelKey: "talentStatuses",
        descriptionKey: "talentStatusesDesc",
        Icon: TuneIcon,
        color: "#6366f1",
        parentGroup: "talent",
    },

    {
        parent: "admin",
        key: "jobs_group",
        labelKey: "jobs",
        descriptionKey: "jobsGroupDesc",
        Icon: WorkIcon,
        color: "#10b981",
        isGroup: true,
        groupKey: "jobs_group",
    },
    {
        parent: "admin",
        key: "jobs",
        labelKey: "jobs",
        descriptionKey: "jobsDesc",
        Icon: WorkIcon,
        color: "#10b981",
        parentGroup: "jobs_group",
    },
    {
        parent: "admin",
        key: "job_groups",
        labelKey: "jobGroups",
        descriptionKey: "jobGroupsDesc",
        Icon: WorkspacesIcon,
        color: "#0ea5e9",
        parentGroup: "jobs_group",
    },
    {
        parent: "admin",
        key: "job_group_types",
        labelKey: "jobGroupTypes",
        descriptionKey: "jobGroupTypesDesc",
        Icon: LabelIcon,
        color: "#0284c7",
        parentGroup: "jobs_group",
    },

    {
        parent: "admin",
        key: "user_groups_group",
        labelKey: "userGroups",
        descriptionKey: "userGroupsGroupDesc",
        Icon: GroupIcon,
        color: "#8b5cf6",
        isGroup: true,
        groupKey: "user_groups_group",
    },
    {
        parent: "admin",
        key: "user_groups",
        labelKey: "userGroups",
        descriptionKey: "userGroupsDesc",
        Icon: GroupIcon,
        color: "#8b5cf6",
        parentGroup: "user_groups_group",
    },
    {
        parent: "admin",
        key: "user_group_types",
        labelKey: "userGroupTypes",
        descriptionKey: "userGroupTypesDesc",
        Icon: CategoryIcon,
        color: "#f59e0b",
        parentGroup: "user_groups_group",
    },

    {
        parent: "admin",
        key: "departments_group",
        labelKey: "departments",
        descriptionKey: "departmentsGroupDesc",
        Icon: ApartmentIcon,
        color: "#f4d93f",
        isGroup: true,
        groupKey: "departments_group",
    },
    {
        parent: "admin",
        key: "structure",
        labelKey: "structure",
        descriptionKey: "structureDesc",
        Icon: AccountTreeIcon,
        color: "#14b8a6",
        parentGroup: "departments_group",
    },
    {
        parent: "admin",
        key: "department_types",
        labelKey: "departmentTypes",
        descriptionKey: "departmentTypesDesc",
        Icon: AccountTreeIcon,
        color: "#14b8a6",
        parentGroup: "departments_group",
    },
    {
        parent: "admin",
        key: "department_categories",
        labelKey: "departmentCategories",
        descriptionKey: "departmentCategoriesDesc",
        Icon: ApartmentIcon,
        color: "#f43f5e",
        parentGroup: "departments_group",
    },

    {
        parent: "admin",
        key: "people_review",
        labelKey: "peopleReview",
        descriptionKey: "peopleReviewDesc",
        Icon: RateReviewIcon,
        color: "#1e87e9",
        isGroup: true,
        groupKey: "people_review",
    },
    {
        parent: "admin",
        key: "reviewers",
        labelKey: "peopleReviewRoles",
        descriptionKey: "peopleReviewRolesDesc",
        Icon: SupervisorAccountIcon,
        color: "#1de141",
        parentGroup: "people_review",
    },
    {
        parent: "admin",
        key: "review_setup",
        labelKey: "reviewSetup",
        descriptionKey: "reviewSetupDesc",
        Icon: RateReviewIcon,
        color: "#e9e61e",
        parentGroup: "people_review",
    },

    {
        parent: "admin",
        key: "employee_events",
        labelKey: "employeeEvents",
        descriptionKey: "employeeEventsDesc",
        Icon: EventNoteIcon,
        color: "#ab0ee9",
        isGroup: true,
        groupKey: "employee_events",
    },
    {
        parent: "admin",
        key: "employee_event_types",
        labelKey: "employeeEventTypes",
        descriptionKey: "employeeEventTypesDesc",
        Icon: EditCalendarIcon,
        color: "#32b814",
        parentGroup: "employee_events",
    },
    {
        parent: "admin",
        key: "employee_event_direction_types",
        labelKey: "employeeEventDirectionTypes",
        descriptionKey: "employeeEventDirectionTypesDesc",
        Icon: SwapHorizIcon,
        color: "#f97316",
        parentGroup: "employee_events",
    },
    {
        parent: "admin",
        key: "employee_event_statuses",
        labelKey: "employeeEventStatuses",
        descriptionKey: "employeeEventStatusesDesc",
        Icon: FlagIcon,
        color: "#f59e0b",
        parentGroup: "employee_events",
    },
    {
        parent: "admin",
        key: "planning_setup",
        labelKey: "planningSetup",
        descriptionKey: "planningSetupDesc",
        Icon: FactCheckIcon,
        color: "#5ee90e",
        isGroup: true,
        groupKey: "planning_setup",
    },
    {
        parent: "admin",
        key: "plan_session_status",
        labelKey: "planSessionStatuses",
        descriptionKey: "planSessionStatusesDesc",
        Icon: TuneIcon,
        color: "#6366f1",
        parentGroup: "planning_setup",
    },
    {
        parent: "admin",
        key: "plan_category_defaults",
        labelKey: "planCategoryDefaults",
        descriptionKey: "planCategoryDefaultsDesc",
        Icon: PlaylistAddCheckIcon,
        color: "#f43f5e",
        parentGroup: "planning_setup",
    },
    {
        parent: "admin",
        key: "plan_scope_defaults",
        labelKey: "planScopeDefaults",
        descriptionKey: "planScopeDefaultsDesc",
        Icon: RuleFolderIcon,
        color: "#10b981",
        parentGroup: "planning_setup",
    },

    {
        parent: "admin",
        key: "training",
        labelKey: "training",
        descriptionKey: "trainingGroupDesc",
        Icon: SchoolIcon,
        color: "#f65c6b",
        isGroup: true,
        groupKey: "training",
    },
    {
        parent: "admin",
        key: "categories",
        labelKey: "trainingCategories",
        descriptionKey: "trainingCategoriesDesc",
        Icon: CategoryIcon,
        color: "#f59e0b",
        parentGroup: "training",
    },
    {
        parent: "admin",
        key: "statuses",
        labelKey: "employeeTrainingStatuses",
        descriptionKey: "employeeTrainingStatusesDesc",
        Icon: FlagIcon,
        color: "#6366f1",
        parentGroup: "training",
    },

    {
        parent: "admin",
        key: "recruitment",
        labelKey: "recruitment",
        descriptionKey: "recruitmentGroupDesc",
        Icon: PersonSearchIcon,
        color: "#e97a1e",
        isGroup: true,
        groupKey: "recruitment",
    },
    {
        parent: "admin",
        key: "recruitment_dimensions",
        labelKey: "recruitmentDimensions",
        descriptionKey: "recruitmentDimensionsDesc",
        Icon: CategoryIcon,
        color: "#f59e0b",
        parentGroup: "recruitment",
    },
    {
        parent: "admin",
        key: "recruitment_candidate_sources",
        labelKey: "candidateSources",
        descriptionKey: "candidateSourcesDesc",
        Icon: CategoryIcon,
        color: "#f59e0b",
        parentGroup: "recruitment",
    },

    {
        parent: "admin",
        key: "testing",
        labelKey: "testing",
        descriptionKey: "testingDesc",
        Icon: FactCheckIcon,
        color: "#8b5cf6",
    },
];
