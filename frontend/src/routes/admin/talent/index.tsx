import { createFileRoute, redirect } from "@tanstack/react-router";

export const Route = createFileRoute("/admin/talent/")({
    beforeLoad: () => {
        throw redirect({ to: "/admin/talent/status_period_links" });
    },
});
