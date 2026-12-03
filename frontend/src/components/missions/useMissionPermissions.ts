import { useQuery } from "@tanstack/react-query";
import { fetchMyScopes } from "../people-review/peopleReviewApi";
import { useAuthStore } from "../../store/authStore";
import { PEOPLE_REVIEW_MY_SCOPES_QK } from "../../utils/queryKeys";

const HISTORY_GROUPS = ["admin", "HRM", "HRS"];

export interface MissionPermissions {
    canManage: boolean;
    canAuthor: boolean;
    canViewHistory: boolean;
    oversightModeOff: boolean;
}

export function useMissionPermissions(employeeId: number | undefined): MissionPermissions {
    const user = useAuthStore((s) => s.user);

    const { data: scopes } = useQuery({
        queryKey: PEOPLE_REVIEW_MY_SCOPES_QK,
        queryFn: fetchMyScopes,
        staleTime: 5 * 60 * 1000,
    });

    const groups = user?.groups ?? [];
    const isAdminLike = groups.includes("admin") || !!user?.can_access_test;

    const activeRoleId = scopes?.active.process_role_id ?? null;
    const activeRole = scopes?.roles.find((r) => r.process_role_id === activeRoleId) ?? null;
    const isOversightActive = activeRole?.link_target === "employee";
    const holdsOversightRole = (scopes?.roles ?? []).some((r) => r.link_target === "employee");

    const isSelf = employeeId != null && employeeId === user?.id;

    return {
        canManage: isAdminLike || (isOversightActive && !isSelf),
        canAuthor: isAdminLike || isSelf,
        canViewHistory: isAdminLike || groups.some((g) => HISTORY_GROUPS.includes(g)),
        oversightModeOff: !isAdminLike && holdsOversightRole && !isOversightActive && !isSelf,
    };
}
