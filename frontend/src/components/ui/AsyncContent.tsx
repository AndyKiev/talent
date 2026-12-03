import type { ReactNode } from "react";
import { Alert, Box, CircularProgress } from "@mui/material";

interface AsyncContentProps {
    isLoading: boolean;
    error?: unknown;
    children: ReactNode;
}

export function AsyncContent({ isLoading, error, children }: AsyncContentProps) {
    if (isLoading) {
        return (
            <Box sx={{ display: "flex", justifyContent: "center", p: 4 }}>
                <CircularProgress />
            </Box>
        );
    }

    if (error) {
        return (
            <Alert severity="error" sx={{ m: 2 }}>
                {(error as Error).message}
            </Alert>
        );
    }

    return <>{children}</>;
}
