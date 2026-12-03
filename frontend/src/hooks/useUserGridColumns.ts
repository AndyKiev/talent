import { useCallback, useEffect, useMemo } from "react";
import type { GridColDef, GridColumnVisibilityModel } from "@mui/x-data-grid";
import { useUserGridColumnsStore } from "../store/userGridColumnsStore";
import type { UserGridTable } from "../utils/userGridTables";

interface UserGridColumnsBinding {
    columnVisibilityModel: GridColumnVisibilityModel;
    onColumnVisibilityModelChange: (model: GridColumnVisibilityModel) => void;
}

export function useUserGridColumns(
    table: UserGridTable,
    columns: GridColDef[],
    enabled = true,
): UserGridColumnsBinding {
    const tableColumns = useUserGridColumnsStore((s) => s.tables[table]);
    const applyVisibilityModel = useUserGridColumnsStore((s) => s.applyVisibilityModel);
    const syncKnownColumns = useUserGridColumnsStore((s) => s.syncKnownColumns);

    const knownColumns = useMemo(
        () => columns.map((c) => ({ field: c.field, headerName: String(c.headerName ?? "") })),
        [columns],
    );
    const signature = useMemo(() => knownColumns.map((c) => `${c.field}:${c.headerName}`).join("|"), [knownColumns]);
    useEffect(() => {
        if (!enabled) return;
        syncKnownColumns(table, knownColumns);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [table, signature, syncKnownColumns, enabled]);

    const columnVisibilityModel = useMemo<GridColumnVisibilityModel>(() => {
        if (!enabled || !tableColumns) return {};
        const model: GridColumnVisibilityModel = {};
        for (const [field, cfg] of Object.entries(tableColumns)) {
            model[field] = cfg.visible;
        }
        return model;
    }, [tableColumns, enabled]);

    const fields = useMemo(() => columns.map((c) => c.field), [columns]);

    const onColumnVisibilityModelChange = useCallback(
        (model: GridColumnVisibilityModel) => {
            if (!enabled) return;
            applyVisibilityModel(table, model, fields);
        },
        [table, fields, applyVisibilityModel, enabled],
    );

    return { columnVisibilityModel, onColumnVisibilityModelChange };
}
