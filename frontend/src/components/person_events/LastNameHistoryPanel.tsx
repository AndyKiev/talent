import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Box, Button, Chip, IconButton, Snackbar, Stack, Tooltip, Typography } from "@mui/material";
import AddIcon from "@mui/icons-material/Add";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline";
import dayjs from "dayjs";
import useString from "../../hooks/useString";
import { DATE_FORMAT } from "../../utils/eNums";
import { PERSON_EVENTS_QK } from "../../utils/queryKeys";
import LastNameChangeDialog from "./LastNameChangeDialog";
import {
    changePersonEventStatus,
    createLastNameChange,
    deletePersonEvent,
    fetchPersonEvents,
    PersonEventStatus,
    PersonEventTypeKey,
    type LastNameChangeCreate,
    type PersonEvent,
} from "./personEventApi";
import { personEventStatusColor, personEventStatusLabel } from "./personEventStatus";

interface Props {
    personId: number | null;
    currentLastName: string | null;
    canEdit?: boolean;
    onApplied?: () => void;
}

const surnameChanges = (events: PersonEvent[]) =>
    events.filter((e) => e.event_type?.key === PersonEventTypeKey.LastNameChange);

export default function LastNameHistoryPanel({ personId, currentLastName, canEdit = false, onApplied }: Props) {
    const getString = useString();
    const qc = useQueryClient();
    const [dialogOpen, setDialogOpen] = useState(false);
    const [snackbar, setSnackbar] = useState<{
        open: boolean;
        message: string;
        severity: "success" | "error";
    }>({ open: false, message: "", severity: "success" });

    const notifyError = (err: Error) => setSnackbar({ open: true, message: err.message, severity: "error" });
    const notifyOk = (message: string) => setSnackbar({ open: true, message, severity: "success" });

    const { data: events = [] } = useQuery({
        queryKey: [...PERSON_EVENTS_QK, personId],
        queryFn: () => fetchPersonEvents(personId as number),
        enabled: personId != null,
    });

    const invalidate = async (renamed: boolean) => {
        if (renamed) {
            await qc.invalidateQueries();
            onApplied?.();
        } else {
            await qc.invalidateQueries({ queryKey: [...PERSON_EVENTS_QK, personId] });
        }
    };

    const createMut = useMutation({
        mutationFn: createLastNameChange,
        onSuccess: async (res) => {
            await invalidate(false);
            setDialogOpen(false);
            notifyOk(res.detail);
        },
        onError: notifyError,
    });
    const statusMut = useMutation({
        mutationFn: changePersonEventStatus,
        onSuccess: async (res, vars) => {
            await invalidate(vars.status === PersonEventStatus.Applied);
            notifyOk(res.detail);
        },
        onError: notifyError,
    });
    const deleteMut = useMutation({
        mutationFn: deletePersonEvent,
        onSuccess: () => invalidate(false),
        onError: notifyError,
    });

    const rows = surnameChanges(events);

    const submit = (data: LastNameChangeCreate) => {
        if (personId != null) createMut.mutate({ personId, data });
    };

    return (
        <Box>
            <Stack direction="row" alignItems="center" justifyContent="space-between">
                <Typography variant="subtitle2">{getString("lastNameHistory")}</Typography>
                {canEdit && personId != null && (
                    <Button size="small" startIcon={<AddIcon />} onClick={() => setDialogOpen(true)}>
                        {getString("lastNameChange")}
                    </Button>
                )}
            </Stack>

            {rows.length === 0 ? (
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                    {getString("noLastNameChanges")}
                </Typography>
            ) : (
                <Stack spacing={1} sx={{ mt: 1 }}>
                    {rows.map((e) => {
                        const change = e.changes[0];
                        const statusName = e.status?.name ?? PersonEventStatus.Draft;
                        return (
                            <Stack key={e.id} direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                                <Typography variant="body2">
                                    {change?.prev_value ?? currentLastName ?? ""}
                                    {" -> "}
                                    <Box component="span" fontWeight={600}>
                                        {change?.new_value ?? ""}
                                    </Box>
                                </Typography>
                                <Typography variant="caption" color="text.secondary">
                                    {getString("changedSince")}: {dayjs(e.effective_date).format(DATE_FORMAT)}
                                </Typography>
                                <Chip
                                    size="small"
                                    label={personEventStatusLabel(statusName, getString)}
                                    color={personEventStatusColor(statusName)}
                                />
                                {e.created_by_name && (
                                    <Typography variant="caption" color="text.secondary">
                                        {e.created_by_name}
                                    </Typography>
                                )}
                                {canEdit &&
                                    e.allowed_targets.map((target) => (
                                        <Button
                                            key={target}
                                            size="small"
                                            disabled={statusMut.isPending}
                                            onClick={() => statusMut.mutate({ id: e.id, status: target })}
                                        >
                                            {personEventStatusLabel(target, getString)}
                                        </Button>
                                    ))}
                                {canEdit && statusName !== PersonEventStatus.Applied && (
                                    <Tooltip title={getString("delete")}>
                                        <IconButton
                                            size="small"
                                            disabled={deleteMut.isPending}
                                            onClick={() => deleteMut.mutate(e.id)}
                                        >
                                            <DeleteOutlineIcon fontSize="small" />
                                        </IconButton>
                                    </Tooltip>
                                )}
                            </Stack>
                        );
                    })}
                </Stack>
            )}

            <LastNameChangeDialog
                open={dialogOpen}
                currentLastName={currentLastName}
                saving={createMut.isPending}
                onClose={() => setDialogOpen(false)}
                onSubmit={submit}
            />

            <Snackbar
                open={snackbar.open}
                autoHideDuration={6000}
                onClose={() => setSnackbar((p) => ({ ...p, open: false }))}
                anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
            >
                <Alert
                    severity={snackbar.severity}
                    onClose={() => setSnackbar((p) => ({ ...p, open: false }))}
                    sx={{ width: "100%" }}
                >
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
}
