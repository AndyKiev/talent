import { createFileRoute, redirect } from "@tanstack/react-router";

export const Route = createFileRoute("/employees/$employeeId/")({
    beforeLoad: ({ params }) => {
        throw redirect({
            to: "/employees/$employeeId/summary",
            params: { employeeId: params.employeeId },
        });
    },
});
