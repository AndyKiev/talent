import { Box, Typography } from "@mui/material";
import { SelectScopeDepartment } from "../SelectScopeDepartment";
import { DepartmentTreePicker } from "../DepartmentTreePicker";
import type { DepartmentNode } from "../../admin/departments/departmentApi";
import type { GetStringFn } from "../../../types/getStringFn";

interface Props {
    topId: number | null;
    value: number | null;
    onTopChange: (topId: number | null) => void;
    onChange: (departmentId: number | null, departmentName: string | null) => void;
    getString: GetStringFn;
}

export function HeadcountDepartmentSelector({ topId, value, onTopChange, onChange, getString }: Props) {
    return (
        <Box sx={{ display: "flex", flexDirection: "column", gap: 1, width: "100%" }}>
            <SelectScopeDepartment value={topId} allowAll={false} alwaysShow onChange={onTopChange} />
            {topId != null && (
                <DepartmentTreePicker
                    rootId={topId}
                    selectedId={value}
                    onSelect={(node: DepartmentNode) => onChange(node.id, node.name)}
                />
            )}
            {topId == null && (
                <Typography variant="body2" color="text.secondary">
                    {getString("selectDepartmentFirst")}
                </Typography>
            )}
        </Box>
    );
}
