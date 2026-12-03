import { useState } from "react";
import {
    Box,
    Button,
    Dialog,
    DialogActions,
    DialogContent,
    DialogTitle,
    Slider,
    Stack,
    TextField,
    Typography,
} from "@mui/material";
import type { MissionKpi } from "./missionApi";
import type { GetStringFn } from "../../types/getStringFn";

interface Props {
    kpi: MissionKpi;
    getString: GetStringFn;
    onClose: () => void;
    onSave: (percent: number) => void;
    isSaving: boolean;
}

const clamp = (n: number) => Math.min(100, Math.max(0, Math.round(n)));

export function MissionKpiPercentDialog({ kpi, getString, onClose, onSave, isSaving }: Props) {
    const [percent, setPercent] = useState(() => kpi.percent);

    return (
        <Dialog open onClose={onClose} maxWidth="xs" fullWidth>
            <DialogTitle>{getString("setKpiPercent")}</DialogTitle>
            <DialogContent>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    {kpi.text}
                </Typography>
                <Stack direction="row" spacing={2} alignItems="center">
                    <Box sx={{ flex: 1 }}>
                        <Slider
                            value={percent}
                            onChange={(_, v) => setPercent(clamp(v as number))}
                            min={0}
                            max={100}
                            step={5}
                            marks={[
                                { value: 0, label: "0" },
                                { value: 50, label: "50" },
                                { value: 100, label: "100" },
                            ]}
                            valueLabelDisplay="auto"
                        />
                    </Box>
                    <TextField
                        size="small"
                        type="number"
                        label={getString("kpiPercent")}
                        value={percent}
                        onChange={(e) => setPercent(clamp(Number(e.target.value)))}
                        inputProps={{ min: 0, max: 100 }}
                        sx={{ width: 110 }}
                    />
                </Stack>
            </DialogContent>
            <DialogActions>
                <Button onClick={onClose} sx={{ textTransform: "none" }}>
                    {getString("cancel")}
                </Button>
                <Button
                    variant="contained"
                    onClick={() => onSave(percent)}
                    disabled={isSaving}
                    sx={{ textTransform: "none" }}
                >
                    {getString("save")}
                </Button>
            </DialogActions>
        </Dialog>
    );
}
