import { useQuery } from "@tanstack/react-query";
import { fetchMyScopes } from "./peopleReviewApi";
import { PEOPLE_REVIEW_MY_SCOPES_QK } from "../../utils/queryKeys";
import { useAuthStore } from "../../store/authStore";

export const MGMT_GROUPS = ["admin", "hrm", "hrs", "dev"];

export function useOnlyMeMode(): boolean {
    const user = useAuthStore((s) => s.user);

    const inMgmtGroup = (user?.groups ?? []).some((g) => MGMT_GROUPS.includes(g.toLowerCase()));

    const { data: scopes } = useQuery({
        queryKey: PEOPLE_REVIEW_MY_SCOPES_QK,
        queryFn: fetchMyScopes,
        staleTime: 60_000,
        enabled: !!user && !inMgmtGroup,
    });

    const hasAnyRole = (scopes?.roles ?? []).length > 0;

    return !!user && !inMgmtGroup && !!scopes && !hasAnyRole;
}
