import { createFileRoute } from "@tanstack/react-router";
import { EmployeeMissionsTab } from "../../../../components/employees/EmployeeMissionsTab";

export const Route = createFileRoute("/employees/$employeeId/missions/")({
    component: EmployeeMissionsTab,
});
