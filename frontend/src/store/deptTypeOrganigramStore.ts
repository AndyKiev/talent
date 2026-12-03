import { create } from "zustand";
import { persist } from "zustand/middleware";
import { OrganigramOrientation } from "../components/organigram/organigramOrientation";
import { JobBoxPlacement } from "../components/admin/department_types/organigram/jobBoxPlacement";
import { TypePaletteSort, TypePaletteUsage } from "../components/admin/department_types/organigram/typePaletteOptions";

interface DeptTypeOrganigramState {
    depth: number | null;
    hideInactive: boolean;
    orientation: OrganigramOrientation;
    layoutOverrides: Record<number, OrganigramOrientation>;
    paletteUsage: TypePaletteUsage;
    paletteSort: TypePaletteSort;
    jobPaletteUsage: TypePaletteUsage;
    jobPaletteSort: TypePaletteSort;
    jobBoxPlacement: JobBoxPlacement;
    setDepth: (depth: number | null) => void;
    setHideInactive: (hide: boolean) => void;
    setOrientation: (orientation: OrganigramOrientation) => void;
    setLayoutOverride: (typeId: number, mode: OrganigramOrientation | null) => void;
    setPaletteUsage: (usage: TypePaletteUsage) => void;
    setPaletteSort: (sort: TypePaletteSort) => void;
    setJobPaletteUsage: (usage: TypePaletteUsage) => void;
    setJobPaletteSort: (sort: TypePaletteSort) => void;
    setJobBoxPlacement: (placement: JobBoxPlacement) => void;
}

export const useDeptTypeOrganigramStore = create<DeptTypeOrganigramState>()(
    persist(
        (set) => ({
            depth: null,
            hideInactive: false,
            orientation: OrganigramOrientation.TOP_DOWN,
            layoutOverrides: {},
            paletteUsage: TypePaletteUsage.ALL,
            paletteSort: TypePaletteSort.NAME,
            jobPaletteUsage: TypePaletteUsage.ALL,
            jobPaletteSort: TypePaletteSort.NAME,
            jobBoxPlacement: JobBoxPlacement.RIGHT,
            setDepth: (depth) => set({ depth }),
            setHideInactive: (hideInactive) => set({ hideInactive }),
            setOrientation: (orientation) => set({ orientation, layoutOverrides: {} }),
            setLayoutOverride: (typeId, mode) =>
                set((s) => {
                    const next = { ...s.layoutOverrides };
                    if (mode == null) delete next[typeId];
                    else next[typeId] = mode;
                    return { layoutOverrides: next };
                }),
            setPaletteUsage: (paletteUsage) => set({ paletteUsage }),
            setPaletteSort: (paletteSort) => set({ paletteSort }),
            setJobPaletteUsage: (jobPaletteUsage) => set({ jobPaletteUsage }),
            setJobPaletteSort: (jobPaletteSort) => set({ jobPaletteSort }),
            setJobBoxPlacement: (jobBoxPlacement) => set({ jobBoxPlacement }),
        }),
        { name: "dept_type_organigram_view" },
    ),
);
