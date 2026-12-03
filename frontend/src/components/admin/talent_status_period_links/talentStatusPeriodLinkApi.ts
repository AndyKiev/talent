import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums";
import type { TalentPeriod } from "../talent_periods/talentPeriodApi";
import type { MutationResponse } from "../../../types/mutationResponse";
export type { MutationResponse };
import { createCrudApi } from "../../../api/createCrudApi";

const BASE = `${BASE_URL}/talent_status_period_links`;

export interface TalentStatusEmbedded {
    id: number;
    key: string;
    name: string;
    description: string | null;
    is_active: boolean;
    created_at: string;
}

export interface TalentStatusPeriodLink {
    id: number;
    talent_period_id: number;
    talent_status_id: number;
    is_active: boolean;
    created_by: number | null;
    created_at: string;
    talent_period: TalentPeriod | null;
    talent_status: TalentStatusEmbedded | null;
}

export interface TalentStatusPeriodLinkWithLabel extends TalentStatusPeriodLink {
    label: string;
}

export interface TalentStatusPeriodLinkCreate {
    talent_period_id: number;
    talent_status_id: number;
    is_active: boolean;
}

export interface TalentStatusPeriodLinkUpdate {
    is_active?: boolean;
}

const crud = createCrudApi<TalentStatusPeriodLink, TalentStatusPeriodLinkCreate, TalentStatusPeriodLinkUpdate>(BASE);

export const fetchTalentStatusPeriodLinks = crud.fetchList;

export const fetchActivePairs = async (is_active?: boolean): Promise<TalentStatusPeriodLinkWithLabel[]> => {
    const params = is_active !== undefined ? { is_active } : {};
    const res = await axiosInstance.get<TalentStatusPeriodLinkWithLabel[]>(`${BASE}/active_pairs`, { params });
    return res.data ?? [];
};

export const createTalentStatusPeriodLink = crud.create;

export const updateTalentStatusPeriodLink = crud.update;

export const deleteTalentStatusPeriodLink = crud.remove;
