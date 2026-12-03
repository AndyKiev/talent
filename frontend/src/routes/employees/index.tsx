import { createFileRoute } from "@tanstack/react-router";
import { EmployeesPage } from "../../components/employees/EmployeesPage.tsx";

export interface EmployeesSearch {
    dept?: number;
    all?: boolean;
    subdept?: string;
    job?: string;
    status?: string;
    emp?: number;
    q?: string;
}

const toId = (v: unknown): number | undefined => {
    const n = Number(v);
    return Number.isInteger(n) && n > 0 ? n : undefined;
};

const toText = (v: unknown): string | undefined => (typeof v === "string" && v.trim() !== "" ? v : undefined);

export const Route = createFileRoute("/employees/")({
    component: EmployeesPage,
    validateSearch: (search: Record<string, unknown>): EmployeesSearch => ({
        dept: toId(search.dept),
        all: search.all === true || search.all === 1 || search.all === "1" ? true : undefined,
        subdept: toText(search.subdept),
        job: toText(search.job),
        status: toText(search.status),
        emp: toId(search.emp),
        q: toText(search.q),
    }),
});
