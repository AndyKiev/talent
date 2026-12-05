import { createFileRoute } from "@tanstack/react-router";
import { TestingPage } from "../../../components/admin/testing/TestingPage";

export const Route = createFileRoute("/admin/testing/")({
    component: TestingPage,
});
