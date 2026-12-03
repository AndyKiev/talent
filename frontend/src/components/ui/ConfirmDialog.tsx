import {
    Button,
    CircularProgress,
    Dialog,
    DialogActions,
    DialogContent,
    DialogContentText,
    DialogTitle,
} from "@mui/material";
import useString from "../../hooks/useString";

interface Props {
    open: boolean;
    title: string;
    message: string;
    confirmLabel?: string;
    confirmColor?: "primary" | "warning" | "error" | "success";
    isPending?: boolean;
    onConfirm: () => void;
    onClose: () => void;
}

export default function ConfirmDialog({
    open,
    title,
    message,
    confirmLabel,
    confirmColor = "primary",
    isPending = false,
    onConfirm,
    onClose,
}: Props) {
    const getString = useString();
    return (
        <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
            <DialogTitle>{title}</DialogTitle>
            <DialogContent>
                <DialogContentText>{message}</DialogContentText>
            </DialogContent>
            <DialogActions>
                <Button onClick={onClose} disabled={isPending}>
                    {getString("cancel")}
                </Button>
                <Button
                    onClick={onConfirm}
                    variant="contained"
                    color={confirmColor}
                    disabled={isPending}
                    startIcon={isPending ? <CircularProgress size={16} /> : undefined}
                >
                    {confirmLabel ?? getString("continue")}
                </Button>
            </DialogActions>
        </Dialog>
    );
}
