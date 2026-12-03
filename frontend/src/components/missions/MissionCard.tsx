import { Badge, Box, Card, CardContent, Chip, IconButton, Stack, Tooltip, Typography } from "@mui/material";
import CommentIcon from "@mui/icons-material/Comment";
import DeleteIcon from "@mui/icons-material/Delete";
import EditIcon from "@mui/icons-material/Edit";
import HistoryIcon from "@mui/icons-material/History";
import UndoIcon from "@mui/icons-material/Undo";
import type { Mission, MissionKpi } from "./missionApi";
import { formatMissionPeriod, isMissionExpired, missionProgress } from "./missionHelpers";
import { MissionKpiList } from "./MissionKpiList";
import type { GetStringFn } from "../../types/getStringFn";

const STATUS_LABEL_KEYS: Record<string, string> = {
    planned: "missionStatusPlanned",
    in_process: "missionStatusInProcess",
    completed: "missionStatusCompleted",
};
const STATUS_COLORS: Record<string, "default" | "info" | "success"> = {
    planned: "default",
    in_process: "info",
    completed: "success",
};

interface Props {
    mission: Mission;
    canManage: boolean;
    canViewHistory: boolean;
    kpiMaxLength: number;
    getString: GetStringFn;
    onEdit: () => void;
    onDelete: () => void;
    onOpenComments: () => void;
    onOpenHistory: () => void;
    onAddKpi: (text: string) => void;
    onUpdateKpiText: (kpiId: number, text: string) => void;
    onDeleteKpi: (kpiId: number) => void;
    onSetKpiPercent: (kpi: MissionKpi) => void;
    canRevert: boolean;
    onRevert: () => void;
}

export function MissionCard({
    mission,
    canManage,
    canViewHistory,
    kpiMaxLength,
    getString,
    onEdit,
    onDelete,
    onOpenComments,
    onOpenHistory,
    onAddKpi,
    onUpdateKpiText,
    onDeleteKpi,
    onSetKpiPercent,
    canRevert,
    onRevert,
}: Props) {
    const expired = isMissionExpired(mission.end_date);
    const dimmed = !mission.is_active;
    const progress = missionProgress(mission.kpis);

    return (
        <Card
            variant="outlined"
            sx={{
                height: "100%",
                opacity: dimmed ? 0.6 : 1,
                borderStyle: dimmed ? "dashed" : "solid",
            }}
        >
            <CardContent sx={{ p: 1.5, "&:last-child": { pb: 1.5 } }}>
                <Stack direction="row" spacing={0.5} alignItems="flex-start" sx={{ mb: 0.5 }}>
                    <Box sx={{ flex: 1 }}>
                        <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                            {mission.dimension_name && (
                                <Chip
                                    size="small"
                                    label={mission.dimension_name}
                                    variant="outlined"
                                    sx={{
                                        color: mission.dimension_color ?? undefined,
                                        borderColor: mission.dimension_color ?? undefined,
                                        fontWeight: 600,
                                    }}
                                />
                            )}
                            <Chip
                                size="small"
                                label={getString(STATUS_LABEL_KEYS[mission.status_key] ?? "missionStatus")}
                                variant="outlined"
                                color={STATUS_COLORS[mission.status_key] ?? "default"}
                            />
                            {expired && !mission.is_accomplished && (
                                <Chip
                                    size="small"
                                    label={getString("missionExpired")}
                                    variant="outlined"
                                    color="default"
                                />
                            )}
                        </Stack>
                        <Typography
                            variant="body2"
                            sx={{
                                mt: 0.75,
                                whiteSpace: "pre-wrap",
                                wordBreak: "break-word",
                                color: dimmed ? "text.secondary" : "text.primary",
                            }}
                        >
                            {mission.text}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                            {formatMissionPeriod(mission.start_date, mission.end_date)}
                            {" - "}
                            {getString("missionDurationShort", {
                                n: String(mission.duration_months),
                            })}
                            {" - "}
                            {progress}%
                        </Typography>
                    </Box>

                    <Stack direction="row">
                        <Tooltip title={getString("missionComments")}>
                            <IconButton size="small" onClick={onOpenComments}>
                                <Badge badgeContent={mission.comments.length} color="primary" overlap="circular">
                                    <CommentIcon fontSize="small" />
                                </Badge>
                            </IconButton>
                        </Tooltip>
                        {canViewHistory && (
                            <Tooltip title={getString("missionHistory")}>
                                <IconButton size="small" onClick={onOpenHistory}>
                                    <HistoryIcon fontSize="small" />
                                </IconButton>
                            </Tooltip>
                        )}
                        {canRevert && (
                            <Tooltip title={getString("missionRevert")}>
                                <IconButton size="small" onClick={onRevert}>
                                    <UndoIcon fontSize="small" />
                                </IconButton>
                            </Tooltip>
                        )}
                        {canManage && (
                            <>
                                <Tooltip title={getString("editMission")}>
                                    <IconButton size="small" onClick={onEdit}>
                                        <EditIcon fontSize="small" />
                                    </IconButton>
                                </Tooltip>
                                <Tooltip title={getString("deleteMission")}>
                                    <IconButton size="small" onClick={onDelete}>
                                        <DeleteIcon fontSize="small" />
                                    </IconButton>
                                </Tooltip>
                            </>
                        )}
                    </Stack>
                </Stack>

                <MissionKpiList
                    kpis={mission.kpis}
                    canManage={canManage}
                    kpiMaxLength={kpiMaxLength}
                    getString={getString}
                    dimmed={dimmed}
                    onAdd={onAddKpi}
                    onUpdateText={onUpdateKpiText}
                    onDelete={onDeleteKpi}
                    onSetPercent={onSetKpiPercent}
                />
            </CardContent>
        </Card>
    );
}
