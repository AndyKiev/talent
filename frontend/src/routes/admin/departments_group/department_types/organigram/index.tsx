import { createFileRoute } from "@tanstack/react-router";
import { DepartmentTypeOrganigram } from "../../../../../components/admin/department_types/organigram/DepartmentTypeOrganigram";

export interface DepartmentTypeOrganigramSearch {
    path?: string;
}

export const Route = createFileRoute("/admin/departments_group/department_types/organigram/")({
    component: DepartmentTypeOrganigram,
    validateSearch: (search: Record<string, unknown>): DepartmentTypeOrganigramSearch => ({
        path:
            typeof search.path === "string" && /^\d+(_\d+)*$/.test(search.path)
                ? search.path
                : typeof search.path === "number"
                  ? String(search.path)
                  : undefined,
    }),
});
