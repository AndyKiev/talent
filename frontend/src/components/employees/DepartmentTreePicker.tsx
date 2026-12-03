import { useQuery } from "@tanstack/react-query";
import { Alert, Box, CircularProgress, Paper } from "@mui/material";
import { fetchDepartmentById, type DepartmentNode } from "../admin/departments/departmentApi";
import { DepartmentInstanceTreeNode } from "./DepartmentInstanceTreeNode";

interface Props {
    rootId: number;
    selectedId: number | null;
    onSelect: (node: DepartmentNode) => void;
    maxHeight?: number;
}

export function DepartmentTreePicker({ rootId, selectedId, onSelect, maxHeight = 260 }: Props) {
    const {
        data: root,
        isLoading,
        error,
    } = useQuery({
        queryKey: ["department_subtree", rootId],
        queryFn: () => fetchDepartmentById(rootId),
        staleTime: 2 * 60 * 1000,
    });

    if (isLoading) {
        return (
            <Box sx={{ display: "flex", justifyContent: "center", p: 2 }}>
                <CircularProgress size={24} />
            </Box>
        );
    }

    if (error) {
        return <Alert severity="error">{(error as Error).message}</Alert>;
    }

    if (!root) return null;

    return (
        <Paper variant="outlined" sx={{ borderRadius: 2, maxHeight, overflow: "auto", py: 0.5 }}>
            <DepartmentInstanceTreeNode node={root} depth={0} selectedId={selectedId} onSelect={onSelect} />
        </Paper>
    );
}
