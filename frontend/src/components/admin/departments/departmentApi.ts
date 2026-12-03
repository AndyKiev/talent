import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums";
import type { MutationResponse } from "../../../types/mutationResponse";
export type { MutationResponse };

const BASE = `${BASE_URL}/departments`;

export interface DepartmentCategory {
    id: number;
    name: string;
    key: string | null;
}

export interface DepartmentType {
    id: number;
    name: string;
}

export interface DepartmentFlat {
    id: number;
    name: string;
    is_active: boolean;
    parent_id: number | null;
    department_category_id: number;
    department_type_id: number;
    department_category: DepartmentCategory | null;
    department_type: DepartmentType | null;
    created_at: string;
}

export interface ExpectedParentType {
    id: number;
    name: string;
}

export interface DepartmentNode extends DepartmentFlat {
    matches_type_structure: boolean;
    expected_parent_types: ExpectedParentType[];
    children: DepartmentNode[];
}

export interface DepartmentMoveCheck {
    department_id: number;
    parent_id: number;
    matches_type_structure: boolean;
}

export interface DepartmentCreate {
    name: string;
    is_active: boolean;
    parent_id: number | null;
    department_category_id: number;
    department_type_id: number;
}

export interface DepartmentUpdate {
    name?: string;
    is_active?: boolean;
    parent_id?: number | null;
    department_category_id?: number;
    department_type_id?: number;
}

export interface DepartmentSubtreeGenerateResult {
    detail: string;
    root_id: number;
    created_count: number;
    created: DepartmentFlat[];
}

export const fetchDepartmentTree = async (): Promise<DepartmentNode[]> => {
    const res = await axiosInstance.get<DepartmentNode[]>(`${BASE}/tree`);
    return res.data ?? [];
};

export const fetchRootDepartments = async (): Promise<DepartmentFlat[]> => {
    const res = await axiosInstance.get<DepartmentFlat[]>(`${BASE}/roots`);
    return res.data ?? [];
};

export const fetchDepartmentsFlat = async (): Promise<DepartmentFlat[]> => {
    const res = await axiosInstance.get<DepartmentFlat[]>(BASE);
    return res.data ?? [];
};

export const fetchDepartmentById = async (id: number): Promise<DepartmentNode> => {
    const res = await axiosInstance.get<DepartmentNode>(`${BASE}/${id}`);
    return res.data;
};

export const createDepartment = async (body: DepartmentCreate): Promise<MutationResponse<DepartmentNode>> => {
    const res = await axiosInstance.post<MutationResponse<DepartmentNode>>(BASE, body);
    return res.data;
};

export const updateDepartment = async ({
    id,
    data,
}: {
    id: number;
    data: DepartmentUpdate;
}): Promise<MutationResponse<DepartmentNode>> => {
    const res = await axiosInstance.patch<MutationResponse<DepartmentNode>>(`${BASE}/${id}`, data);
    return res.data;
};

export const deleteDepartment = async (id: number): Promise<MutationResponse<null>> => {
    const res = await axiosInstance.delete<MutationResponse<null>>(`${BASE}/${id}`);
    return res.data;
};

export const generateDepartmentSubtree = async (id: number): Promise<DepartmentSubtreeGenerateResult> => {
    const res = await axiosInstance.post<DepartmentSubtreeGenerateResult>(`${BASE}/${id}/generate_subtree`);
    return res.data;
};

export const checkDepartmentMove = async (id: number, parentId: number): Promise<DepartmentMoveCheck> => {
    const res = await axiosInstance.get<DepartmentMoveCheck>(`${BASE}/${id}/move_check`, {
        params: { parent_id: parentId },
    });
    return res.data;
};

export const fetchDepartmentTypes = async (): Promise<DepartmentType[]> => {
    const res = await axiosInstance.get<DepartmentType[]>(`${BASE_URL}/admin/department_types`);
    return res.data ?? [];
};

export const fetchChildrenByParentType = async (parentTypeId: number): Promise<DepartmentType[]> => {
    const res = await axiosInstance.get<DepartmentType[]>(
        `${BASE_URL}/admin/department_types/${parentTypeId}/children`,
    );
    return res.data ?? [];
};

export const fetchDepartmentTypeChildMap = async (): Promise<Record<number, number[]>> => {
    const res = await axiosInstance.get<Record<number, number[]>>(
        `${BASE_URL}/admin/department_type_parental_links/child_map`,
    );
    return res.data ?? {};
};
