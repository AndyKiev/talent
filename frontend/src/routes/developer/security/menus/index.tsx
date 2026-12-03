import { createFileRoute } from "@tanstack/react-router";
import { MenuCrud } from "../../../../components/developer/security/menus/MenuCrud";

export const Route = createFileRoute("/developer/security/menus/")({
    component: () => <MenuCrud />,
});
