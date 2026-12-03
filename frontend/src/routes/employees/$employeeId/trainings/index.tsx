import { createFileRoute } from "@tanstack/react-router";
import { TrainingsPage } from "../../../../components/employees/trainings/TrainingsPage";

export const Route = createFileRoute("/employees/$employeeId/trainings/")({
    component: TrainingsPage,
});
