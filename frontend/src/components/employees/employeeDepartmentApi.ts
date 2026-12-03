import { axiosInstance } from "../../api/axiosInstance";
import { BASE_URL } from "../../utils/eNums";
import type { TopOrgUnit } from "./employeeApi";
import type { MutationResponse } from "../../types/mutationResponse";
export type { MutationResponse };

const base = (employeeId: number) => `${BASE_URL}/employees/${employeeId}/departments`;
const respBase = (employeeId: number) => `${BASE_URL}/employees/${employeeId}/responsibility_departments`;

export interface DepartmentFlat {
    id: number;
    name: string;
    department_type_id: number;
    department_category_id: number;
    department_type: { id: number; name: string } | null;
    department_category: { id: number; name: string } | null;
}

export interface EmployeeDepartment {
    id: number;
    employee_id: number;
    created_at: string;
    department_id?: number;
    department?: DepartmentFlat | null;
    top_department?: TopOrgUnit | null;
    department_type_id?: number;
    department_type?: { id: number; name: string } | null;
}

export interface EmployeeDepartmentCreate {
    department_id: number;
}

export interface EmployeeResponsibilityDepartmentCreate {
    department_type_id: number;
}

export const fetchEmployeeDepartments = async (employeeId: number): Promise<EmployeeDepartment[]> => {
    const res = await axiosInstance.get<EmployeeDepartment[]>(base(employeeId));
    return res.data ?? [];
};

export const createEmployeeDepartment = async (
    employeeId: number,
    body: EmployeeDepartmentCreate,
): Promise<MutationResponse<EmployeeDepartment>> => {
    const res = await axiosInstance.post<MutationResponse<EmployeeDepartment>>(base(employeeId), body);
    return res.data;
};

export const deleteEmployeeDepartment = async (employeeId: number, linkId: number): Promise<{ detail: string }> => {
    const res = await axiosInstance.delete<{ detail: string }>(`${base(employeeId)}/${linkId}`);
    return res.data;
};

export const fetchEmployeeResponsibilityDepartments = async (employeeId: number): Promise<EmployeeDepartment[]> => {
    const res = await axiosInstance.get<EmployeeDepartment[]>(respBase(employeeId));
    return res.data ?? [];
};

export const createEmployeeResponsibilityDepartment = async (
    employeeId: number,
    body: EmployeeResponsibilityDepartmentCreate,
): Promise<MutationResponse<EmployeeDepartment>> => {
    const res = await axiosInstance.post<MutationResponse<EmployeeDepartment>>(respBase(employeeId), body);
    return res.data;
};

export const deleteEmployeeResponsibilityDepartment = async (
    employeeId: number,
    linkId: number,
): Promise<{ detail: string }> => {
    const res = await axiosInstance.delete<{ detail: string }>(`${respBase(employeeId)}/${linkId}`);
    return res.data;
};
