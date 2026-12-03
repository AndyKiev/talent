import { axiosInstance } from "../../api/axiosInstance";
import { BASE_URL } from "../../utils/eNums";
import type { SettingValue } from "../developer/settings/settingsApi";
import type { MutationResponse } from "../../types/mutationResponse";
export type { MutationResponse };

const USER_SETTINGS_BASE = `${BASE_URL}/user_settings`;

export interface EffectiveUserSetting {
    key: string;
    label_key: string | null;
    description_key: string | null;
    value_type_key: string | null;
    options_source: string | null;
    global_value: SettingValue;
    user_value: SettingValue;
    effective_value: SettingValue;
    has_override: boolean;
    min_value: number | null;
    max_value: number | null;
}

export const fetchEffectiveUserSettings = async (): Promise<EffectiveUserSetting[]> => {
    const res = await axiosInstance.get<EffectiveUserSetting[]>(`${USER_SETTINGS_BASE}/effective`);
    return res.data ?? [];
};

export const setUserSetting = async ({
    key,
    value,
}: {
    key: string;
    value: SettingValue;
}): Promise<MutationResponse<unknown>> => {
    const res = await axiosInstance.put<MutationResponse<unknown>>(`${USER_SETTINGS_BASE}/${key}`, { value });
    return res.data;
};

export const resetUserSetting = async (key: string): Promise<void> => {
    await axiosInstance.delete(`${USER_SETTINGS_BASE}/${key}`);
};
