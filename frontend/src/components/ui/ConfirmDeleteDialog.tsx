import type { ReactNode } from "react";
import {
    Button,
    CircularProgress,
    Dialog,
    DialogActions,
    DialogContent,
    DialogContentText,
    DialogTitle,
    Typography,
} from "@mui/material";
import DeleteIcon from "@mui/icons-material/Delete";
import useString from "../../hooks/useString";

interface Props {
    open: boolean;
    title?: ReactNode;
    message: ReactNode;
    itemLabel?: string;
    children?: ReactNode;
    isDeleting?: boolean;
    confirmDisabled?: boolean;
    confirmLabel?: string;
    onConfirm: () => void;
    onClose: () => void;
}

export default function ConfirmDeleteDialog({
    open,
    title,
    message,
    itemLabel,
    children,
    isDeleting = false,
    confirmDisabled = false,
    confirmLabel,
    onConfirm,
    onClose,
}: Props) {
    const getString = useString();

    return (
        <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
            <DialogTitle>{title ?? getString("confirmDelete")}</DialogTitle>
            <DialogContent>
                {children}
                <DialogContentText component="div">{message}</DialogContentText>
                {itemLabel && (
                    <Typography variant="body2" color="text.secondary" sx={{ mt: 1, fontWeight: 600 }}>
                        {itemLabel}
                    </Typography>
                )}
            </DialogContent>
            <DialogActions>
                <Button variant="outlined" onClick={onClose} disabled={isDeleting}>
                    {getString("cancel")}
                </Button>
                <Button
                    onClick={onConfirm}
                    variant="contained"
                    color="error"
                    disabled={isDeleting || confirmDisabled}
                    startIcon={isDeleting ? <CircularProgress size={16} /> : <DeleteIcon />}
                >
                    {isDeleting ? getString("deleting") : (confirmLabel ?? getString("delete"))}
                </Button>
            </DialogActions>
        </Dialog>
    );
}
