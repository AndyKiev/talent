import { createFileRoute, redirect } from "@tanstack/react-router";

export const Route = createFileRoute("/admin/recruitment/")({
    beforeLoad: () => {
        throw redirect({ to: "/admin/recruitment/recruitment_dimensions" });
    },
});
