import { create } from "zustand";

const EMPTY_EDITING_STATE = Object.freeze({
    editingId: null as number | null,
    editingField: null as string | null,
    editingValues: Object.freeze({}) as Record<string, unknown>,
});

interface EditingState {
    editingId: number | null;
    editingField: string | null;
    editingValues: Record<string, unknown>;
}

export type SelectedRows = Record<
    string,
    {
        selectedId: number | null;
        selectedData: unknown;
    }
>;

interface TableState {
    selectedRows: SelectedRows;

    filters: Record<string, Record<string, unknown>>;

    editingStates: Record<string, EditingState>;

    setSelectedRow: (tableName: string, id: number | null, data?: unknown) => void;
    setFilter: (tableName: string, filterType: string, value: unknown) => void;
    clearFilter: (tableName: string, filterType?: string) => void;
    clearAllFilters: () => void;

    startEditing: (tableName: string, entityId: number, field: string, initialValue: unknown) => void;
    cancelEditing: (tableName: string) => void;
    updateEditingValue: (tableName: string, field: string, value: unknown) => void;
    getEditingState: (tableName: string) => EditingState;
}

export const useTableStore = create<TableState>((set, get) => ({
    selectedRows: {},
    filters: {},
    editingStates: {},

    setSelectedRow: (tableName, id, data) => {
        set((state) => ({
            selectedRows: {
                ...state.selectedRows,
                [tableName]: { selectedId: id, selectedData: data ?? null },
            },
        }));
    },

    setFilter: (tableName, filterType, value) => {
        set((state) => ({
            filters: {
                ...state.filters,
                [tableName]: { ...state.filters[tableName], [filterType]: value },
            },
        }));
    },

    clearFilter: (tableName, filterType) => {
        set((state) => {
            if (!filterType) {
                const newFilters = { ...state.filters };
                delete newFilters[tableName];
                return { filters: newFilters };
            }
            const tableFilters = { ...state.filters[tableName] };
            delete tableFilters[filterType];
            return { filters: { ...state.filters, [tableName]: tableFilters } };
        });
    },

    clearAllFilters: () => set({ filters: {} }),

    startEditing: (tableName, entityId, field, initialValue) => {
        set((state) => ({
            editingStates: {
                ...state.editingStates,
                [tableName]: {
                    editingId: entityId,
                    editingField: field,
                    editingValues: {
                        ...state.editingStates[tableName]?.editingValues,
                        [field]: initialValue,
                    },
                },
            },
        }));
    },

    cancelEditing: (tableName) => {
        set((state) => {
            const current = state.editingStates[tableName];

            if (
                !current ||
                (current.editingId === null &&
                    current.editingField === null &&
                    Object.keys(current.editingValues).length === 0)
            ) {
                return state; // return same reference -> no re-render
            }

            return {
                editingStates: {
                    ...state.editingStates,
                    [tableName]: EMPTY_EDITING_STATE,
                },
            };
        });
    },

    updateEditingValue: (tableName, field, value) => {
        set((state) => ({
            editingStates: {
                ...state.editingStates,
                [tableName]: {
                    ...state.editingStates[tableName],
                    editingValues: {
                        ...state.editingStates[tableName]?.editingValues,
                        [field]: value,
                    },
                },
            },
        }));
    },

    getEditingState: (tableName) => {
        return get().editingStates[tableName] ?? EMPTY_EDITING_STATE;
    },
}));
