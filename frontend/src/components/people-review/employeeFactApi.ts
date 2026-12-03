import { axiosInstance } from "../../api/axiosInstance";
import { BASE_URL } from "../../utils/eNums.ts";
import type { MutationResponse } from "../../types/mutationResponse";

const FACT_BASE = `${BASE_URL}/employee_facts`;
const FACT_TYPE_BASE = `${BASE_URL}/employee_fact_types`;

export interface EmployeeFactType {
    id: number;
    key: string;
    description: string;
    sort_order: number;
}

export const FACT_KEY_FACT = "fact";
export const FACT_KEY_IMPROVEMENT = "improvement";

export interface EmployeeFact {
    id: number;
    employee_id: number;
    employee_fact_type_id: number;
    employee_fact_type_key: string;
    text: string;
    review_session_employee_evaluation_id: number | null;
    sort_order: number;
}

export const fetchEmployeeFactTypes = async (): Promise<EmployeeFactType[]> => {
    const res = await axiosInstance.get<EmployeeFactType[]>(FACT_TYPE_BASE);
    return res.data ?? [];
};

export const fetchUnlinkedFacts = async (employeeId: number): Promise<EmployeeFact[]> => {
    const res = await axiosInstance.get<EmployeeFact[]>(`${FACT_BASE}/unlinked`, {
        params: { employee_id: employeeId },
    });
    return res.data ?? [];
};

export interface EmployeeFactCreate {
    employee_id: number;
    employee_fact_type_id: number;
    text: string;
    review_session_employee_evaluation_id?: number | null;
}

export const createEmployeeFact = async (payload: EmployeeFactCreate): Promise<MutationResponse<EmployeeFact>> => {
    const res = await axiosInstance.post<MutationResponse<EmployeeFact>>(FACT_BASE, payload);
    return res.data;
};

export interface EmployeeFactUpdate {
    text?: string;
    employee_fact_type_id?: number;
}

export const updateEmployeeFact = async (
    factId: number,
    payload: EmployeeFactUpdate,
): Promise<MutationResponse<EmployeeFact>> => {
    const res = await axiosInstance.patch<MutationResponse<EmployeeFact>>(`${FACT_BASE}/${factId}`, payload);
    return res.data;
};

export const deleteEmployeeFact = async (factId: number): Promise<MutationResponse<null>> => {
    const res = await axiosInstance.delete<MutationResponse<null>>(`${FACT_BASE}/${factId}`);
    return res.data;
};

export const linkEmployeeFact = async (
    factId: number,
    evaluationId: number,
    sortOrder?: number,
): Promise<MutationResponse<EmployeeFact>> => {
    const res = await axiosInstance.post<MutationResponse<EmployeeFact>>(`${FACT_BASE}/${factId}/link`, {
        review_session_employee_evaluation_id: evaluationId,
        sort_order: sortOrder ?? null,
    });
    return res.data;
};

export const unlinkEmployeeFact = async (factId: number): Promise<MutationResponse<EmployeeFact>> => {
    const res = await axiosInstance.post<MutationResponse<EmployeeFact>>(`${FACT_BASE}/${factId}/unlink`, {});
    return res.data;
};

export const reorderEmployeeFacts = async (
    evaluationId: number,
    typeId: number,
    factIds: number[],
): Promise<MutationResponse<EmployeeFact[]>> => {
    const res = await axiosInstance.post<MutationResponse<EmployeeFact[]>>(`${FACT_BASE}/reorder`, {
        review_session_employee_evaluation_id: evaluationId,
        employee_fact_type_id: typeId,
        employee_fact_ids: factIds,
    });
    return res.data;
};
