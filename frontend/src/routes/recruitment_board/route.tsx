import { createFileRoute } from "@tanstack/react-router";
import { RecruitmentLayout } from "../../components/recruitment/RecruitmentLayout";

export const Route = createFileRoute("/recruitment_board")({
    component: RecruitmentLayout,
});
