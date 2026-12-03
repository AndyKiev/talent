import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums";
import type { AdCheckVerdict } from "./adCheckVerdict";

const BASE = `${BASE_URL}/ad_check`;

export interface AdCheckAvailability {
    available: boolean;
}

export interface AdCheckRequest {
    code: string;
    password: string;
}

export interface AdCheckReport {
    available: boolean;
    code: string;
    verdict: AdCheckVerdict;
    found: boolean;
    dn: string | null;
    sam_account_name: string | null;
    user_principal_name: string | null;
    employee_id: string | null;
    enabled: boolean | null;
    locked: boolean | null;
    account_expires_at: string | null;
    account_expired: boolean | null;
    password_last_set: string | null;
    password_expires_at: string | null;
    password_never_expires: boolean | null;
    password_expired: boolean | null;
    must_change_password: boolean | null;
    bad_password_count: number | null;
    bad_password_time: string | null;
    last_logon: string | null;
    employee_exists: boolean;
    employee_is_active: boolean | null;
    similar_employee_codes: string[];
}

export const fetchAdCheckAvailability = async (): Promise<AdCheckAvailability> => {
    const { data } = await axiosInstance.get<AdCheckAvailability>(`${BASE}/availability`);
    return data;
};

export const checkAdAccount = async (payload: AdCheckRequest): Promise<AdCheckReport> => {
    const { data } = await axiosInstance.post<AdCheckReport>(BASE, payload);
    return data;
};
