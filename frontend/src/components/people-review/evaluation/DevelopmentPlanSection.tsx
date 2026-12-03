import { Box } from "@mui/material";
import { MissionsPanel } from "../../missions/MissionsPanel";
import type { GetStringFn } from "../../../types/getStringFn";

interface Props {
    employeeId: number;
    getString: GetStringFn;
}

export function DevelopmentPlanSection({ employeeId, getString }: Props) {
    return (
        <Box>
            <MissionsPanel employeeId={employeeId} getString={getString} density="compact" showVision />
        </Box>
    );
}
