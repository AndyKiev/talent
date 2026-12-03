import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { Alert, Box, CircularProgress } from "@mui/material";
import AppShell from "../layout/AppShell.tsx";
import { ReviewSessionsPage } from "./ReviewSessionsPage.tsx";
import { fetchMyScopes, fetchMyLatestOpenReview } from "./peopleReviewApi";
import { PEOPLE_REVIEW_MY_SCOPES_QK, PEOPLE_REVIEW_MY_LATEST_QK } from "../../utils/queryKeys";
import { useAuthStore } from "../../store/authStore";
import useString from "../../hooks/useString";
import { MGMT_GROUPS } from "./useOnlyMeMode";

function Centered({ children }: { children: React.ReactNode }) {
    return (
        <AppShell>
            <Box sx={{ display: "flex", justifyContent: "center", p: 6 }}>{children}</Box>
        </AppShell>
    );
}

export function PeopleReviewEntry() {
    const navigate = useNavigate();
    const getString = useString();
    const user = useAuthStore((s) => s.user);

    const inMgmtGroup = (user?.groups ?? []).some((g) => MGMT_GROUPS.includes(g.toLowerCase()));

    const {
        data: scopes,
        isLoading: scopesLoading,
        isError: scopesError,
    } = useQuery({
        queryKey: PEOPLE_REVIEW_MY_SCOPES_QK,
        queryFn: fetchMyScopes,
        staleTime: 60_000,
        enabled: !inMgmtGroup, // a group manager already stays on mgmt; skip the call
    });

    const hasAnyRole = (scopes?.roles ?? []).length > 0;
    const redirectCandidate = !!user && !inMgmtGroup && !!scopes && !hasAnyRole;

    const { data: latest, isLoading: latestLoading } = useQuery({
        queryKey: PEOPLE_REVIEW_MY_LATEST_QK,
        queryFn: fetchMyLatestOpenReview,
        enabled: redirectCandidate,
        staleTime: 30_000,
    });

    useEffect(() => {
        if (redirectCandidate && latest) {
            navigate({
                to: "/people_review/$sessionId/employee/$employeeId",
                params: {
                    sessionId: String(latest.session_id),
                    employeeId: String(latest.employee_id),
                },
                replace: true,
            });
        }
    }, [redirectCandidate, latest, navigate]);

    if (!user)
        return (
            <Centered>
                <CircularProgress />
            </Centered>
        );

    if (inMgmtGroup || hasAnyRole || scopesError) return <ReviewSessionsPage />;

    if (scopesLoading || !scopes || (redirectCandidate && (latestLoading || latest))) {
        return (
            <Centered>
                <CircularProgress />
            </Centered>
        );
    }

    return (
        <AppShell>
            <Box sx={{ p: { xs: 2, sm: 3 }, maxWidth: 720, mx: "auto" }}>
                <Alert severity="info">{getString("notListedInOpenSession")}</Alert>
            </Box>
        </AppShell>
    );
}
