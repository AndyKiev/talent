import { axiosInstance } from "../../../../api/axiosInstance";
import { BASE_URL } from "../../../../utils/eNums";
import { fetchOESLs, type OESL } from "../operation_essence_set_links/oeslApi";
import { fetchUserGroups, type UserGroup } from "../../../admin/user_groups/userGroupApi";

export { fetchOESLs, fetchUserGroups };
export type { OESL, UserGroup };

const BASE = `${BASE_URL}/permissions_set`;

export interface CurrentUser {
    groups: string[];
    is_bypass: boolean;
}

export const fetchCurrentUser = async (): Promise<CurrentUser> => {
    const res = await axiosInstance.get(`${BASE_URL}/jwt/users/me`);
    return {
        groups: res.data?.groups ?? [],
        is_bypass: Boolean(res.data?.is_bypass),
    };
};

export interface MatrixGroupGrants {
    user_group_id: number;
    user_group_name: string;
    operation_essence_set_link_ids: number[];
}

export interface MatrixExport {
    generated_at: string;
    groups: MatrixGroupGrants[];
}

export interface PermissionSyncSkip {
    operation: string;
    essences: string[];
    reason: string;
}

export interface PermissionSyncResult {
    total_required: number;
    created: number;
    existing: number;
    skipped: PermissionSyncSkip[];
}

export const syncPermissionsFromRoutes = async (): Promise<PermissionSyncResult> => {
    const res = await axiosInstance.post<PermissionSyncResult>(`${BASE}/sync_from_routes`);
    return res.data;
};

export const buildMatrixExport = (
    groups: { id: number; name: string }[],
    draft: Record<number, Set<number>>,
): MatrixExport => ({
    generated_at: new Date().toISOString(),
    groups: groups.map((g) => ({
        user_group_id: g.id,
        user_group_name: g.name,
        operation_essence_set_link_ids: Array.from(draft[g.id] ?? new Set<number>()).sort((a, b) => a - b),
    })),
});
