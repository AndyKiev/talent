import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums.ts";
import type { MutationResponse } from "../../../types/mutationResponse";

const BASE = `${BASE_URL}/employee_recommended_trainings`;

export interface RecommendedTrainingStatus {
    id: number;
    key: string;
    description: string;
    sort_order: number;
}

export interface RecommendedTraining {
    id: number;
    employee_id: number;
    employee_recommended_training_status_id: number;
    status_key: string;
    status_description: string;
    description: string;
    is_active: boolean;
    sort_order: number;
    created_at: string;
}

export interface RecommendedTrainingPermissions {
    can_write: boolean;
    can_delete: boolean;
}

export interface RecommendedTrainingList {
    items: RecommendedTraining[];
    permissions: RecommendedTrainingPermissions;
}

export interface RecommendedTrainingCreate {
    description: string;
    employee_recommended_training_status_id?: number | null;
}

export interface RecommendedTrainingUpdate {
    description?: string;
    employee_recommended_training_status_id?: number;
    is_active?: boolean;
}

export const fetchRecommendedTrainingStatuses = async (): Promise<RecommendedTrainingStatus[]> => {
    const res = await axiosInstance.get<RecommendedTrainingStatus[]>(`${BASE}/statuses`);
    return res.data ?? [];
};

export const fetchRecommendedTrainings = async (
    employeeId: number,
    includeInactive = false,
): Promise<RecommendedTrainingList> => {
    const res = await axiosInstance.get<RecommendedTrainingList>(`${BASE}/employee/${employeeId}`, {
        params: { include_inactive: includeInactive },
    });
    return res.data;
};

export const createRecommendedTraining = async (
    employeeId: number,
    body: RecommendedTrainingCreate,
): Promise<MutationResponse<RecommendedTraining>> => {
    const res = await axiosInstance.post<MutationResponse<RecommendedTraining>>(`${BASE}/employee/${employeeId}`, body);
    return res.data;
};

export const updateRecommendedTraining = async (
    trainingId: number,
    body: RecommendedTrainingUpdate,
): Promise<MutationResponse<RecommendedTraining>> => {
    const res = await axiosInstance.patch<MutationResponse<RecommendedTraining>>(`${BASE}/${trainingId}`, body);
    return res.data;
};

export const deleteRecommendedTraining = async (trainingId: number): Promise<void> => {
    await axiosInstance.delete(`${BASE}/${trainingId}`);
};

export const reorderRecommendedTrainings = async (employeeId: number, orderedIds: number[]): Promise<void> => {
    await axiosInstance.post(`${BASE}/employee/${employeeId}/reorder`, {
        ordered_ids: orderedIds,
    });
};
