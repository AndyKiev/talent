import { createFileRoute } from "@tanstack/react-router";
import { EmployeeCardLayout } from "../../../components/employees/EmployeeCardLayout.tsx";

export const Route = createFileRoute("/employees/$employeeId")({
    component: EmployeeCardLayout,
});
