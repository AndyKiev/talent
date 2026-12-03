import { axiosInstance } from "../../api/axiosInstance";
import { BASE_URL } from "../../utils/eNums";

export interface OrganigramEmployee {
    id: number;
    code: string;
    name: string;
    is_pending: boolean;
    has_open_event: boolean;
}

export interface OrganigramJob {
    job_id: number;
    job_name: string;
    plan_qty: number;
    fact_qty: number;
    employees: OrganigramEmployee[];
}

export interface OrganigramNode {
    department_id: number;
    department_name: string;
    department_type_id: number | null;
    department_type_name: string | null;
    department_category_key: string | null;
    jobs: OrganigramJob[];
    children: OrganigramNode[];
}

export const fetchOrganigram = async (departmentId: number, isoDate: string): Promise<OrganigramNode> => {
    const res = await axiosInstance.get<OrganigramNode>(`${BASE_URL}/department_job_targets/organigram`, {
        params: { department_id: departmentId, on_date: isoDate },
    });
    return res.data;
};

export interface OrganigramMove {
    employeeId: number;
    employeeName: string;
    fromDeptId: number;
    fromDeptName: string;
    fromJobId: number;
    fromJobName: string;
    toDeptId: number | null;
    toDeptName: string | null;
    toDeptTypeId: number | null;
    toJobId: number | null;
    toJobName: string | null;
}

export const moveEventCode = (move: OrganigramMove): "PROMOTION" | "TRANSFER" =>
    move.toDeptId != null && move.toDeptId === move.fromDeptId ? "PROMOTION" : "TRANSFER";

export interface OrganigramEventChangeCreate {
    direction_type_id: number;
    new_job_id?: number | null;
    new_status_id?: number | null;
    new_department_id?: number | null;
}

export interface OrganigramEventCreate {
    event_type_id: number;
    status_id: number;
    effective_date: string;
    changes: OrganigramEventChangeCreate[];
}

export interface OrganigramEventCreated {
    detail: string;
}

export const createOrganigramEvent = async (
    employeeId: number,
    payload: OrganigramEventCreate,
): Promise<OrganigramEventCreated> => {
    const res = await axiosInstance.post<OrganigramEventCreated>(`${BASE_URL}/employees/${employeeId}/events`, payload);
    return res.data;
};

export interface OrganigramScopeDepartment {
    id: number;
    name: string;
    category_key: string | null;
    category_name: string | null;
}

export const fetchOrganigramScopeDepartments = async (): Promise<OrganigramScopeDepartment[]> => {
    const res = await axiosInstance.get<OrganigramScopeDepartment[]>(`${BASE_URL}/employees/scope_departments`);
    return res.data ?? [];
};

export interface OrganigramDepartmentNode {
    id: number;
    name: string;
    department_type_id: number;
    department_type: { id: number; name: string } | null;
    children: OrganigramDepartmentNode[];
}

export const fetchOrganigramDepartmentSubtree = async (id: number): Promise<OrganigramDepartmentNode> => {
    const res = await axiosInstance.get<OrganigramDepartmentNode>(`${BASE_URL}/departments/${id}`);
    return res.data;
};
