import AppShell from "../layout/AppShell";
import { Box } from "@mui/material";
import { useNavigate } from "@tanstack/react-router";
import { PlanSessionsCrud } from "./PlanSessionsCrud";
import type { PlanSession } from "./planningApi";
import useString from "../../hooks/useString";
import cfl from "../../utils/helpers.ts";
import { PageBreadcrumbs } from "../ui/PageBreadcrumbs";

export function PlanningSessionsPage() {
    const getString = useString();
    const navigate = useNavigate();

    const goToSession = (session: PlanSession, view: "scope" | "report") =>
        navigate({
            to: "/planning/$sessionId",
            params: { sessionId: String(session.id) },
            search: { view },
        });

    return (
        <AppShell>
            <Box
                sx={{
                    p: { xs: 2, sm: 3 },
                    maxWidth: 1800,
                    mx: "auto",
                    width: "100%",
                    height: "calc(100vh - 56px)",
                    display: "flex",
                    flexDirection: "column",
                    overflow: "hidden",
                }}
            >
                <PageBreadcrumbs
                    items={[
                        { to: "/", label: cfl(getString("home") || "Home") },
                        { label: cfl(getString("planning") || "Planning") },
                    ]}
                />

                <Box sx={{ flex: 1, minHeight: 0 }}>
                    <PlanSessionsCrud
                        onEditPlan={(s) => goToSession(s, "scope")}
                        onShowReport={(s) => goToSession(s, "report")}
                    />
                </Box>
            </Box>
        </AppShell>
    );
}
