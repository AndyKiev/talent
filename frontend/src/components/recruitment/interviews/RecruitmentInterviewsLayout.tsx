import { Box } from "@mui/material";
import { Navigate, Outlet } from "@tanstack/react-router";
import AppShell from "../../layout/AppShell";
import { PageContainer } from "../../layout/PageContainer";
import { useBooleanSetting } from "../../../hooks/useAppSetting";

export function RecruitmentInterviewsLayout() {
    const { enabled: recruitmentModuleOn, isLoading } = useBooleanSetting("recruitment_module_enabled");
    if (isLoading) return null;
    if (!recruitmentModuleOn) return <Navigate to="/" replace />;

    return (
        <AppShell>
            <PageContainer>
                <Box>
                    <Outlet />
                </Box>
            </PageContainer>
        </AppShell>
    );
}
