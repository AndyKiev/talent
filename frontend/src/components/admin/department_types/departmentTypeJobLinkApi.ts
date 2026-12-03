import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums";
import type { MutationResponse } from "../../../types/mutationResponse";
export type { MutationResponse };

const BASE = `${BASE_URL}/department_type_job_links`;

export interface DepartmentTypeJobLink {
    id: number;
    department_type_id: number;
    job_id: number;
    is_active: boolean;
    created_at: string;
}

export interface JobWithLinkId {
    id: number;
    name: string;
    description: string | null;
    is_active: boolean;
    created_at: string;
    groups: string[];
    link_id: number;
    link_is_active: boolean;
}

export interface DepartmentTypeJobLinkCreate {
    department_type_id: number;
    job_id: number;
    is_active?: boolean;
}

export interface DepartmentTypeJobLinkUpdate {
    is_active: boolean;
}

export const fetchDepartmentTypeJobLinks = async (isActive?: boolean): Promise<DepartmentTypeJobLink[]> => {
    const params: Record<string, string> = {};
    if (isActive !== undefined) params.is_active = String(isActive);
    const res = await axiosInstance.get<DepartmentTypeJobLink[]>(BASE, { params });
    return res.data ?? [];
};

export const fetchDepartmentTypeJobLinksByJob = async (jobId: number): Promise<DepartmentTypeJobLink[]> => {
    const res = await axiosInstance.get<DepartmentTypeJobLink[]>(BASE, {
        params: { job_id: jobId },
    });
    return res.data ?? [];
};

export const fetchJobsByDepartmentType = async (
    departmentTypeId: number,
    isActive?: boolean,
): Promise<JobWithLinkId[]> => {
    const params: Record<string, string> = {};
    if (isActive !== undefined) params.is_active = String(isActive);
    const res = await axiosInstance.get<JobWithLinkId[]>(`${BASE}/by_department_type/${departmentTypeId}/jobs`, {
        params,
    });
    return res.data ?? [];
};

export const createDepartmentTypeJobLink = async (
    body: DepartmentTypeJobLinkCreate,
): Promise<MutationResponse<DepartmentTypeJobLink>> => {
    const res = await axiosInstance.post<MutationResponse<DepartmentTypeJobLink>>(BASE, body);
    return res.data;
};

export const updateDepartmentTypeJobLink = async ({
    linkId,
    data,
}: {
    linkId: number;
    data: DepartmentTypeJobLinkUpdate;
}): Promise<MutationResponse<DepartmentTypeJobLink>> => {
    const res = await axiosInstance.patch<MutationResponse<DepartmentTypeJobLink>>(`${BASE}/${linkId}`, data);
    return res.data;
};

export interface DepartmentTypeJobLinkBulkSyncResult {
    created: number;
    removed: number;
}

export const bulkSyncDepartmentTypeJobLinks = async (
    departmentTypeId: number,
    jobIds: number[],
): Promise<MutationResponse<DepartmentTypeJobLinkBulkSyncResult>> => {
    const res = await axiosInstance.post<MutationResponse<DepartmentTypeJobLinkBulkSyncResult>>(`${BASE}/bulk_sync`, {
        department_type_id: departmentTypeId,
        job_ids: jobIds,
    });
    return res.data;
};

export const deleteDepartmentTypeJobLink = async (linkId: number): Promise<MutationResponse<null>> => {
    const res = await axiosInstance.delete<MutationResponse<null>>(`${BASE}/${linkId}`);
    return res.data;
};
