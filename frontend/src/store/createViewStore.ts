import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ListView = "grid" | "cards";

export interface ViewState {
    view: ListView;
    setView: (view: ListView) => void;
}

export function createViewStore(storageName: string) {
    return create<ViewState>()(
        persist(
            (set) => ({
                view: "grid" as ListView,
                setView: (view: ListView) => set({ view }),
            }),
            {
                name: storageName,
                version: 1,
                migrate: (persisted: unknown) => {
                    const p = (persisted ?? {}) as Record<string, unknown>;
                    const legacy = p.view ?? p.taskView ?? p.listView ?? p.rosterView;
                    return { view: (legacy === "cards" ? "cards" : "grid") as ListView };
                },
            },
        ),
    );
}
