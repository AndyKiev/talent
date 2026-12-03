import { create } from "zustand";
import { persist } from "zustand/middleware";
import { OrganigramOrientation } from "../components/organigram/organigramOrientation";
import { JobBoxPlacement } from "../components/admin/department_types/organigram/jobBoxPlacement";
import { TypePaletteSort, TypePaletteUsage } from "../components/admin/department_types/organigram/typePaletteOptions";

interface DepartmentOrganigramState {
    depth: number | null;
    hideInactive: boolean;
    orientation: OrganigramOrientation;
    layoutOverrides: Record<number, OrganigramOrientation>;
    paletteUsage: TypePaletteUsage;
    paletteSort: TypePaletteSort;
    jobPaletteUsage: TypePaletteUsage;
    jobPaletteSort: TypePaletteSort;
    jobBoxPlacement: JobBoxPlacement;
    categoryId: number | null;
    setDepth: (depth: number | null) => void;
    setHideInactive: (hide: boolean) => void;
    setOrientation: (orientation: OrganigramOrientation) => void;
    setLayoutOverride: (departmentId: number, mode: OrganigramOrientation | null) => void;
    setPaletteUsage: (usage: TypePaletteUsage) => void;
    setPaletteSort: (sort: TypePaletteSort) => void;
    setJobPaletteUsage: (usage: TypePaletteUsage) => void;
    setJobPaletteSort: (sort: TypePaletteSort) => void;
    setJobBoxPlacement: (placement: JobBoxPlacement) => void;
    setCategoryId: (id: number | null) => void;
}

export const useDepartmentOrganigramStore = create<DepartmentOrganigramState>()(
    persist(
        (set) => ({
            depth: null,
            hideInactive: true,
            orientation: OrganigramOrientation.TOP_DOWN,
            layoutOverrides: {},
            paletteUsage: TypePaletteUsage.ALL,
            paletteSort: TypePaletteSort.NAME,
            jobPaletteUsage: TypePaletteUsage.ALL,
            jobPaletteSort: TypePaletteSort.NAME,
            jobBoxPlacement: JobBoxPlacement.RIGHT,
            categoryId: null,
            setDepth: (depth) => set({ depth }),
            setHideInactive: (hideInactive) => set({ hideInactive }),
            setOrientation: (orientation) => set({ orientation, layoutOverrides: {} }),
            setLayoutOverride: (departmentId, mode) =>
                set((s) => {
                    const next = { ...s.layoutOverrides };
                    if (mode == null) delete next[departmentId];
                    else next[departmentId] = mode;
                    return { layoutOverrides: next };
                }),
            setPaletteUsage: (paletteUsage) => set({ paletteUsage }),
            setPaletteSort: (paletteSort) => set({ paletteSort }),
            setJobPaletteUsage: (jobPaletteUsage) => set({ jobPaletteUsage }),
            setJobPaletteSort: (jobPaletteSort) => set({ jobPaletteSort }),
            setJobBoxPlacement: (jobBoxPlacement) => set({ jobBoxPlacement }),
            setCategoryId: (categoryId) => set({ categoryId }),
        }),
        {
            name: "department_organigram_view",
            version: 1,
            migrate: (persisted, version) => {
                const state = persisted as DepartmentOrganigramState;
                return version < 1 ? { ...state, hideInactive: true } : state;
            },
        },
    ),
);
