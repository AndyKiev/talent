import { create } from "zustand";

export type MatrixDraft = Record<number, Set<number>>;

function cloneDraft(src: MatrixDraft): MatrixDraft {
    const out: MatrixDraft = {};
    for (const k of Object.keys(src)) out[Number(k)] = new Set(src[Number(k)]);
    return out;
}

interface PermissionMatrixState {
    draft: MatrixDraft;
    initialized: boolean;
    hydrate: (server: MatrixDraft) => void;
    reset: (server: MatrixDraft) => void;
    toggle: (groupId: number, oeslId: number) => void;
    setGroup: (groupId: number, oeslIds: number[]) => void;
}

export const usePermissionMatrixStore = create<PermissionMatrixState>((set) => ({
    draft: {},
    initialized: false,

    hydrate: (server) => set((s) => (s.initialized ? s : { draft: cloneDraft(server), initialized: true })),

    reset: (server) => set({ draft: cloneDraft(server), initialized: true }),

    toggle: (groupId, oeslId) =>
        set((s) => {
            const next = cloneDraft(s.draft);
            const grp = next[groupId] ?? new Set<number>();
            if (grp.has(oeslId)) grp.delete(oeslId);
            else grp.add(oeslId);
            next[groupId] = grp;
            return { draft: next };
        }),

    setGroup: (groupId, oeslIds) =>
        set((s) => {
            const next = cloneDraft(s.draft);
            next[groupId] = new Set(oeslIds);
            return { draft: next };
        }),
}));
