import { Autocomplete, Box, CircularProgress, ListSubheader, TextField } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { fetchScopeDepartments, type ScopeDepartment } from "./employeeApi";
import { SCOPE_DEPARTMENTS_QK } from "./useEmployeeMutations";
import useString from "../../hooks/useString";
import str from "../../strings/str";
import cfl from "../../utils/helpers.ts";

interface Props {
    value: number | null;
    onChange: (departmentId: number | null) => void;
    allowAll?: boolean;
    alwaysShow?: boolean;
}

export function SelectScopeDepartment({ value, onChange, alwaysShow = false }: Props) {
    const getString = useString({ str });

    const { data: departments = [], isLoading } = useQuery({
        queryKey: SCOPE_DEPARTMENTS_QK,
        queryFn: fetchScopeDepartments,
        staleTime: 5 * 60 * 1000,
    });

    if (isLoading) {
        return (
            <Box sx={{ display: "flex", alignItems: "center", minWidth: 220, height: 40 }}>
                <CircularProgress size={20} />
            </Box>
        );
    }

    if (departments.length === 0) return null;
    if (!alwaysShow && departments.length < 2) return null;

    const selected = departments.find((d) => d.id === value) ?? null;
    const label = cfl(getString("mainDepartment") || "Main department");

    return (
        <Autocomplete<ScopeDepartment>
            size="small"
            sx={{ minWidth: 260 }}
            options={departments}
            value={selected}
            onChange={(_, opt) => onChange(opt?.id ?? null)}
            groupBy={(d) => d.category_name ?? ""}
            getOptionLabel={(d) => d.name}
            isOptionEqualToValue={(o, v) => o.id === v.id}
            noOptionsText={getString("noOptions")}
            renderGroup={(params) => (
                <li key={params.key}>
                    {params.group && <ListSubheader component="div">{cfl(params.group)}</ListSubheader>}
                    <ul style={{ padding: 0 }}>{params.children}</ul>
                </li>
            )}
            renderInput={(params) => (
                <TextField {...params} variant="outlined" label={label} placeholder={getString("search") || "Search"} />
            )}
        />
    );
}
