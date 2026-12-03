import { useMemo } from "react";
import { PageBreadcrumbs } from "../ui/PageBreadcrumbs";
import { Outlet, useNavigate, useParams, useRouterState } from "@tanstack/react-router";
import useString from "../../hooks/useString.ts";
import str from "../../strings/str.ts";
import { useQuery } from "@tanstack/react-query";
import { fetchEmployeeById } from "./employeeApi.ts";
import AppShell from "../layout/AppShell.tsx";
import { PageContainer } from "../layout/PageContainer";
import { Chip, Divider, Paper, Stack, Typography } from "@mui/material";
import { ResponsiveTabs } from "../ui/ResponsiveTabs.tsx";
import type { TabItem } from "../ui/ResponsiveTabs.tsx";
import cfl from "../../utils/helpers.ts";

const STATUS_COLOR: Record<string, "warning" | "success" | "error" | "default"> = {
    pending: "warning",
    working: "success",
    dismissed: "error",
};

const TAB_VALUES = [
    "summary",
    "events",
    "talent_audit",
    "missions",
    "career_history",
    "responsibility_history",
    "trainings",
];

export function EmployeeCardLayout() {
    const { employeeId } = useParams({ from: "/employees/$employeeId" });
    const id = Number(employeeId);
    const navigate = useNavigate();
    const getString = useString({ str });

    const { data: employee } = useQuery({
        queryKey: ["employee", id],
        queryFn: () => fetchEmployeeById(id),
        staleTime: 5 * 60 * 1000,
    });

    const pathname = useRouterState({ select: (s) => s.location.pathname });
    const seg = pathname.split(`/employees/${id}/`)[1]?.split("/")[0] ?? "summary";
    const activeTab = TAB_VALUES.includes(seg) ? seg : "summary";

    const goTo = (tab: string) => {
        navigate({
            to: `/employees/$employeeId/${tab}`,
            params: { employeeId: String(id) },
        });
    };

    const statusName = employee?.status?.name ?? "";

    const TABS: TabItem[] = useMemo(
        () => [
            { label: cfl(getString("summary") || "Summary"), value: "summary" },
            { label: cfl(getString("events") || "Events"), value: "events" },
            { label: cfl(getString("talentAudit") || "Talent Audit"), value: "talent_audit" },
            { label: cfl(getString("missions") || "Missions"), value: "missions" },
            { label: cfl(getString("careerHistory") || "Career History"), value: "career_history" },
            {
                label: cfl(getString("responsibilityHistory") || "Responsibility History"),
                value: "responsibility_history",
            },
            { label: cfl(getString("trainings") || "Trainings"), value: "trainings" },
        ],
        [getString],
    );

    return (
        <AppShell>
            <PageContainer>
                <PageBreadcrumbs
                    items={[
                        { to: "/employees", label: cfl(getString("employees") || "Employees") },
                        { label: employee?.name ?? `#${id}` },
                    ]}
                    sx={{ mb: 1.5 }}
                />

                <Paper variant="outlined" sx={{ p: 1, px: 1.5, mb: 1.5 }}>
                    <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                        <Typography variant="subtitle1" fontWeight={600}>
                            {employee?.name ?? `#${id}`}
                        </Typography>
                        <Chip label={employee?.code ?? ""} size="small" variant="outlined" />
                        {statusName && (
                            <Chip
                                label={cfl(getString(statusName) || statusName)}
                                size="small"
                                color={STATUS_COLOR[statusName] ?? "default"}
                                variant="outlined"
                            />
                        )}
                        {employee?.job?.name && (
                            <Typography variant="body2" color="text.secondary">
                                {employee.job.name}
                            </Typography>
                        )}
                        {employee?.email && (
                            <Typography variant="body2" color="text.secondary">
                                {employee.email}
                            </Typography>
                        )}
                    </Stack>
                </Paper>

                <Paper variant="outlined" sx={{ mb: 1.5 }}>
                    <ResponsiveTabs tabs={TABS} activeTab={activeTab} onChange={goTo} />
                    <Divider />
                </Paper>

                <Outlet />
            </PageContainer>
        </AppShell>
    );
}
