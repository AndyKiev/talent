from enum import Enum

DATE_FORMAT = "DD.MM.YYYY"


class OperationTypes(Enum):
    LINK_USER_GROUP_TO_OPERATION = "link_user_group_to_operation"
    REMOVE_OPERATION_FROM_USER_GROUP = "remove_operation_from_user_group"
    SET_OPERATION_USER_GROUPS = "set_operation_user_groups"
    DELETE_OPERATION = "delete_operation"
    CREATE_OPERATION = "create_operation"
    MODIFY_OPERATION = "modify_operation"


class MoveDirection(str, Enum):
    UP = "up"
    DOWN = "down"
    TOP = "top"
    BOTTOM = "bottom"


class OperationVerb(str, Enum):
    VIEW = "view"
    CREATE = "create"
    COPY = "copy"
    MODIFY = "modify"
    DELETE = "delete"
    EXPORT = "export"
    APPROVE = "approve"
    APPLY = "apply"
    ASSIGN = "assign"
    LINK = "link"
    SYNC = "sync"
    REVERT = "revert"


class EssenceName(str, Enum):
    LANG = "lang"
    MSG_KEY = "msg_key"
    MSG = "msg"

    USER_GROUP = "user_group"
    USER_GROUP_TYPE = "user_group_type"
    OPERATION = "operation"
    ESSENCE = "essence"

    PERSON = "person"
    PERSON_EVENT = "person_event"
    EMPLOYEE = "employee"
    EMPLOYEE_STATUS = "employee_status"
    DEPARTMENT = "department"
    DEPARTMENT_TYPE = "department_type"
    DEPARTMENT_CATEGORY = "department_category"
    DEPARTMENT_JOB_TARGET = "department_job_target"
    JOB = "job"
    JOB_GROUP = "job_group"
    JOB_GROUP_TYPE = "job_group_type"

    EMPLOYEE_EVENT = "employee_event"
    EMPLOYEE_EVENT_TYPE = "employee_event_type"
    EMPLOYEE_EVENT_STATUS = "employee_event_status"
    EMPLOYEE_EVENT_DIRECTION_TYPE = "employee_event_direction_type"
    EMPLOYEE_EVENT_TYPE_DIRECTION = "employee_event_type_direction"

    TALENT_AUDIT = "talent_audit"
    TALENT_AUDIT_JOB = "talent_audit_job"
    TALENT_AUDIT_STATUS = "talent_audit_status"
    TALENT_PERIOD = "talent_period"
    TALENT_STATUS = "talent_status"
    TALENT_AUDIT_JOB_STATUS = "talent_audit_job_status"
    TALENT_AUDIT_INTERVIEW_STATUS = "talent_audit_interview_status"
    TALENT_AUDIT_INTERVIEW = "talent_audit_interview"

    HRM_SCOPE = "hrm_scope"
    REGION = "region"
    CHANGE_SESSION = "change_session"
    CHANGE_LOG = "change_log"

    PLAN_SESSION = "plan_session"
    PLAN_SESSION_STATUS = "plan_session_status"
    PLAN_SCOPE = "plan_scope"
    PLAN_SCOPE_DEFAULT = "plan_scope_default"
    PLAN_CATEGORY_DEFAULT = "plan_category_default"

    REVIEW_SESSION = "review_session"
    REVIEW_SESSION_STATUS = "review_session_status"

    EMPLOYEE_MISSION = "employee_mission"
    EMPLOYEE_MISSION_STATUS = "employee_mission_status"
    EMPLOYEE_MISSION_KPI = "employee_mission_kpi"
    EMPLOYEE_MISSION_DIMENSION_LINK = "employee_mission_dimension_link"
    EMPLOYEE_MISSION_COMMENT = "employee_mission_comment"
    EMPLOYEE_DEVELOPMENT_VISION = "employee_development_vision"
    EMPLOYEE_MISSION_HISTORY = "employee_mission_history"

    TRAINING_LINK_TYPE = "training_link_type"
    TRAINING_CATEGORY = "training_category"
    EMPLOYEE_TRAINING_STATUS = "employee_training_status"
    TRAINING_TYPE = "training_type"
    EMPLOYEE_TRAINING = "employee_training"
    EMPLOYEE_RECOMMENDED_TRAINING = "employee_recommended_training"
    EMPLOYEE_RECOMMENDED_TRAINING_STATUS = "employee_recommended_training_status"
    TESTING = "testing"

    DB_TABLE = "db_table"
    MENU = "menu"
    APP_SETTING = "app_setting"
    SETTING_VALUE_TYPE = "setting_value_type"

    PROCESS = "process"
    PROCESS_ROLE = "process_role"
    PROCESS_ROLE_HOLDER = "process_role_holder"

    LANGUAGE_LEVEL = "language_level"
    REVIEW_DIMENSION = "review_dimension"
    REVIEW_DIMENSION_CRITERION = "review_dimension_criterion"
    REVIEW_LEVEL = "review_level"
    REVIEW_LEVEL_REQUIREMENT = "review_level_requirement"

    RECRUITMENT_TASK = "recruitment_task"
    RECRUITMENT_TASK_STATUS = "recruitment_task_status"
    RECRUITMENT_DIMENSION = "recruitment_dimension"
    JOB_REQUIREMENT = "job_requirement"
    RECRUITMENT_CANDIDATE_SOURCE = "recruitment_candidate_source"
    RECRUITMENT_APPLICATION_STATUS = "recruitment_application_status"
    RECRUITMENT_CANDIDATE = "recruitment_candidate"
    RECRUITMENT_APPLICATION = "recruitment_application"
    RECRUITMENT_INTERVIEW = "recruitment_interview"
    RECRUITMENT_INTERVIEW_FEEDBACK = "recruitment_interview_feedback"


class PlanSessionStatusKey(str, Enum):
    PENDING = "pending"
    OPEN = "open"
    CLOSED = "closed"


class ReviewSessionStatusKey(str, Enum):
    PENDING = "pending"
    OPEN = "open"
    CLOSED = "closed"


PLAN_SESSION_ACTIVE_STATUS_KEYS = frozenset({PlanSessionStatusKey.PENDING.value, PlanSessionStatusKey.OPEN.value})

REVIEW_SESSION_ACTIVE_STATUS_KEYS = frozenset({ReviewSessionStatusKey.PENDING.value, ReviewSessionStatusKey.OPEN.value})


class PlanningJobGroupName(str, Enum):
    PLANNING = "planning"
