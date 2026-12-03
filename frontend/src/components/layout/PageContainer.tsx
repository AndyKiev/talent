import { type ReactNode } from "react";
import { Box, type SxProps, type Theme } from "@mui/material";

export const PAGE_MAX_WIDTH = 1800;

interface PageContainerProps {
    children: ReactNode;
    fill?: boolean;
    sx?: SxProps<Theme>;
}

export function PageContainer({ children, fill = false, sx }: PageContainerProps) {
    return (
        <Box
            sx={{
                px: { xs: 2, sm: 3 },
                py: { xs: 2, sm: 3 },
                maxWidth: PAGE_MAX_WIDTH,
                mx: "auto",
                width: "100%",
                ...(fill && {
                    height: "calc(100vh - 56px)",
                    "@supports (height: 100dvh)": { height: "calc(100dvh - 56px)" },
                    display: "flex",
                    flexDirection: "column",
                    overflow: "hidden",
                }),
                ...sx,
            }}
        >
            {children}
        </Box>
    );
}

export default PageContainer;
