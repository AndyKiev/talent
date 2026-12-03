import type { ReactNode } from "react";
import { Breadcrumbs, Typography } from "@mui/material";
import type { SxProps, Theme } from "@mui/material";
import NavigateNextIcon from "@mui/icons-material/NavigateNext";
import { Link, type LinkProps } from "@tanstack/react-router";

export interface Crumb {
    to?: LinkProps["to"];
    params?: LinkProps["params"];
    label: ReactNode;
}

interface Props {
    items: Crumb[];
    sx?: SxProps<Theme>;
}

export function PageBreadcrumbs({ items, sx }: Props) {
    return (
        <Breadcrumbs separator={<NavigateNextIcon fontSize="small" />} sx={{ mb: 3, ...sx }}>
            {items.map((crumb, index) =>
                crumb.to ? (
                    <Link
                        key={index}
                        to={crumb.to}
                        params={crumb.params}
                        style={{ textDecoration: "none", color: "inherit" }}
                    >
                        <Typography variant="body2" color="text.secondary">
                            {crumb.label}
                        </Typography>
                    </Link>
                ) : (
                    <Typography key={index} variant="body2" color="text.primary" fontWeight={600}>
                        {crumb.label}
                    </Typography>
                ),
            )}
        </Breadcrumbs>
    );
}
