import { createFileRoute } from "@tanstack/react-router";
import { CareerHistoryTab } from "../../../../components/employees/CareerHistoryTab";

export const Route = createFileRoute("/employees/$employeeId/career_history/")({
    component: CareerHistoryTab,
});
