import { createFileRoute } from "@tanstack/react-router";
import { LevelsLayout } from "../../../../components/admin/review_setup/LevelsLayout";

export const Route = createFileRoute("/admin/review_setup/levels")({
    component: LevelsLayout,
});
