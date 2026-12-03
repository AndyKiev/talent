import { createFileRoute, redirect } from "@tanstack/react-router";

export const Route = createFileRoute("/admin/training/")({
    beforeLoad: () => {
        throw redirect({ to: "/admin/training/categories" });
    },
});
