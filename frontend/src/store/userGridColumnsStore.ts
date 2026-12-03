import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface UserGridColumnState {
    visible: boolean;
}

export type UserGridTableColumns = Record<string, UserGridColumnState>;

export interface KnownGridColumn {
    field: string;
    headerName: string;
}

interface UserGridColumnsState {
    tables: Record<string, UserGridTableColumns>;
    knownColumns: Record<string, KnownGridColumn[]>;

    syncKnownColumns: (tableKey: string, columns: KnownGridColumn[]) => void;

    applyVisibilityModel: (tableKey: string, model: Record<string, boolean>, allFields: string[]) => void;

    setColumnVisible: (tableKey: string, field: string, visible: boolean) => void;

    resetTable: (tableKey: string) => void;
}

export const useUserGridColumnsStore = create<UserGridColumnsState>()(
    persist(
        (set) => ({
            tables: {},
            knownColumns: {},

            syncKnownColumns: (tableKey, columns) => {
                set((state) => {
                    const prev = state.knownColumns[tableKey];
                    const same =
                        prev &&
                        prev.length === columns.length &&
                        prev.every((c, i) => c.field === columns[i].field && c.headerName === columns[i].headerName);
                    if (same) return state;

                    const fields = new Set(columns.map((c) => c.field));
                    const table = state.tables[tableKey];
                    let tables = state.tables;
                    if (table) {
                        const pruned: UserGridTableColumns = {};
                        for (const [field, cfg] of Object.entries(table)) {
                            if (fields.has(field)) pruned[field] = cfg;
                        }
                        tables = { ...state.tables, [tableKey]: pruned };
                    }

                    return {
                        knownColumns: { ...state.knownColumns, [tableKey]: columns },
                        tables,
                    };
                });
            },

            applyVisibilityModel: (tableKey, model, allFields) => {
                set((state) => {
                    const next: UserGridTableColumns = {};
                    for (const field of allFields) {
                        next[field] = { visible: model[field] !== false };
                    }
                    return { tables: { ...state.tables, [tableKey]: next } };
                });
            },

            setColumnVisible: (tableKey, field, visible) => {
                set((state) => {
                    const table = state.tables[tableKey] ?? {};
                    return {
                        tables: {
                            ...state.tables,
                            [tableKey]: { ...table, [field]: { visible } },
                        },
                    };
                });
            },

            resetTable: (tableKey) => {
                set((state) => {
                    if (!state.tables[tableKey]) return state;
                    const tables = { ...state.tables };
                    delete tables[tableKey];
                    return { tables };
                });
            },
        }),
        {
            name: "user_grid_columns",
            partialize: (state) => ({
                tables: state.tables,
                knownColumns: state.knownColumns,
            }),
        },
    ),
);
