import { createFileRoute, redirect } from "@tanstack/react-router";

export const Route = createFileRoute("/admin/review_setup/")({
    beforeLoad: () => {
        throw redirect({ to: "/admin/review_setup/dimensions/list", replace: true });
    },
});
