import { useQueries } from "@tanstack/react-query";
import { fetchJobsByDepartmentType, type DepartmentOption, type JobOption } from "./employeeEventApi";

interface Args {
    enabled: boolean;
    eventTypeHasMainDept: boolean;
    newMainDeptId: number | null;
    currentMainDeptId: number | null;
    currentJobId: number | null;
    departments: DepartmentOption[];
}

const subtreeTypeIds = (rootId: number, departments: DepartmentOption[]): number[] => {
    const childrenOf = new Map<number, DepartmentOption[]>();
    departments.forEach((d) => {
        if (d.parent_id != null) childrenOf.set(d.parent_id, [...(childrenOf.get(d.parent_id) ?? []), d]);
    });
    const types = new Set<number>();
    const stack = departments.filter((d) => d.id === rootId);
    while (stack.length > 0) {
        const d = stack.pop()!;
        types.add(d.department_type_id);
        stack.push(...(childrenOf.get(d.id) ?? []));
    }
    return [...types];
};

export function useEventJobOptions({
    enabled,
    eventTypeHasMainDept,
    newMainDeptId,
    currentMainDeptId,
    currentJobId,
    departments,
}: Args): { jobs: JobOption[]; isLoading: boolean } {
    const rootId = eventTypeHasMainDept ? newMainDeptId : currentMainDeptId;
    const typeIds = enabled && rootId != null ? subtreeTypeIds(rootId, departments) : [];

    const results = useQueries({
        queries: typeIds.map((typeId) => ({
            queryKey: ["jobs-by-dept-type", typeId],
            queryFn: () => fetchJobsByDepartmentType(typeId),
            staleTime: 5 * 60 * 1000,
        })),
    });

    const byId = new Map<number, JobOption>();
    results.forEach((r) => (r.data ?? []).forEach((j) => byId.set(j.id, { id: j.id, name: j.name })));
    if (currentJobId != null) byId.delete(currentJobId);

    return {
        jobs: [...byId.values()].sort((a, b) => a.name.localeCompare(b.name)),
        isLoading: results.some((r) => r.isLoading),
    };
}
