import { Button, CircularProgress, DialogActions } from "@mui/material";
import type { GetStringFn } from "../../types/getStringFn";

interface CrudFormActionsProps {
    getString: GetStringFn;
    onCancel: () => void;
    onSubmit: () => void;
    isPending: boolean;
    submitKey?: string;
    submitFallback?: string;
    submitDisabled?: boolean;
}

export function CrudFormActions({
    getString,
    onCancel,
    onSubmit,
    isPending,
    submitKey = "create",
    submitFallback = "Create",
    submitDisabled,
}: CrudFormActionsProps) {
    return (
        <DialogActions>
            <Button variant="outlined" onClick={onCancel} disabled={isPending}>
                {getString("cancel") || "Cancel"}
            </Button>
            <Button
                variant="contained"
                onClick={onSubmit}
                disabled={isPending || submitDisabled}
                startIcon={isPending ? <CircularProgress size={16} color="inherit" /> : undefined}
            >
                {getString(submitKey) || submitFallback}
            </Button>
        </DialogActions>
    );
}
