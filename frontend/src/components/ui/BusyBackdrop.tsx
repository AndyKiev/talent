import { Backdrop, CircularProgress, Typography } from "@mui/material";

export default function BusyBackdrop({ open, label }: { open: boolean; label?: string }) {
    return (
        <Backdrop
            open={open}
            sx={{
                zIndex: (theme) => theme.zIndex.modal + 1,
                color: "#fff",
                flexDirection: "column",
                gap: 2,
            }}
        >
            <CircularProgress color="inherit" />
            {label && <Typography sx={{ fontWeight: 600 }}>{label}</Typography>}
        </Backdrop>
    );
}
