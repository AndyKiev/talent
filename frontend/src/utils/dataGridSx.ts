import type { SxProps, Theme } from "@mui/material";

export const centeredGridCellsSx: SxProps<Theme> = {
    "& .MuiDataGrid-cell": { display: "flex", alignItems: "center" },
    "& .MuiDataGrid-cell--editing": { display: "flex", alignItems: "center" },
};
