import { useQuery } from "@tanstack/react-query";
import { fetchChildrenByParentType, type DepartmentType } from "./departmentApi.ts";

export function useAllowedDepartmentTypes(parentTypeId: number | null, allTypes: DepartmentType[]) {
    const { data: children, isLoading } = useQuery({
        queryKey: ["department_type_children", parentTypeId],
        queryFn: () => fetchChildrenByParentType(parentTypeId!),
        enabled: parentTypeId != null,
        staleTime: 2 * 60 * 1000,
    });

    if (parentTypeId == null) {
        return { allowedTypes: allTypes, isLoading: false };
    }

    return {
        allowedTypes: children ?? [],
        isLoading,
    };
}
