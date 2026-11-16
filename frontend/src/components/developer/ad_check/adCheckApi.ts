// src/components/developer/ad_check/adCheckApi.ts
import { axiosInstance } from '../../../api/axiosInstance';
import { BASE_URL } from '../../../utils/eNums';
import type { AdCheckVerdict } from './adCheckVerdict';

const BASE = `${BASE_URL}/ad_check`;

export interface AdCheckAvailability {
    available: boolean;
}

export interface AdCheckRequest {
    code: string;
    /** The caller's own directory password - sent once, never stored. */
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
    /** No exact row: employee codes that look like it (stray space, other case, Cyrillic). */
    similar_employee_codes: string[];
}

// False on a machine that runs on the dev bypass (no directory to ask).
export const fetchAdCheckAvailability = async (): Promise<AdCheckAvailability> => {
    const { data } = await axiosInstance.get<AdCheckAvailability>(`${BASE}/availability`);
    return data;
};

// POST on purpose: the password travels in the body, never in a URL.
export const checkAdAccount = async (payload: AdCheckRequest): Promise<AdCheckReport> => {
    const { data } = await axiosInstance.post<AdCheckReport>(BASE, payload);
    return data;
};
