import { createFileRoute } from "@tanstack/react-router";
import { ReviewersLayout } from "../../../../components/admin/reviewers/ReviewersLayout";

export const Route = createFileRoute("/admin/people_review/reviewers")({
    component: ReviewersLayout,
});
