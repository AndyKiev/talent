export interface DepartmentPathItem {
    id: number;
    name: string;
    parent_id: number | null;
}

export function departmentPathLabel(
    deptId: number | null | undefined,
    byId: Map<number, DepartmentPathItem>,
): string | null {
    if (deptId == null) return null;
    const dept = byId.get(deptId);
    if (!dept) return null;
    const chain: DepartmentPathItem[] = [dept];
    const seen = new Set<number>([dept.id]);
    let cur = dept;
    while (cur.parent_id != null && !seen.has(cur.parent_id)) {
        const parent = byId.get(cur.parent_id);
        if (!parent) break;
        seen.add(parent.id);
        chain.push(parent);
        cur = parent;
    }
    if (chain.length <= 2) return dept.name;
    const main = chain[chain.length - 2];
    return `${main.name} - ${dept.name}`;
}

export function departmentMapById(departments: DepartmentPathItem[]): Map<number, DepartmentPathItem> {
    return new Map(departments.map((d) => [d.id, d]));
}
