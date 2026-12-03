import { Outlet } from "@tanstack/react-router";
import { useEffect } from "react";
import { Box, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { ThemeProvider } from "../theme/ThemeContext";
import { useAuthStore } from "../../store/authStore";

import { useLoadTranslations } from "../../hooks/useLoadTranslations";
import { authApi } from "../../api/authApi";
import { useTranslationsStore } from "../../store/useTranslationsStore.ts";
import { AUTH_ME_QK } from "../../utils/queryKeys.ts";

export default function RootLayout() {
    const access_token = useAuthStore((s) => s.access_token);
    const setUser = useAuthStore((s) => s.setUser);
    const logout = useAuthStore((s) => s.logout);
    const isLoading = useTranslationsStore((s) => s.isLoading);
    const stringsLoaded = useTranslationsStore((s) => Object.keys(s.strings).length > 0);
    const { loadTranslations } = useLoadTranslations();

    const meQuery = useQuery({
        queryKey: AUTH_ME_QK,
        queryFn: authApi.me,
        enabled: !!access_token,
        staleTime: Infinity,
        retry: false,
    });

    useEffect(() => {
        if (meQuery.data) setUser(meQuery.data);
    }, [meQuery.data, setUser]);
    useEffect(() => {
        if (meQuery.isError) logout();
    }, [meQuery.isError, logout]);

    useEffect(() => {
        if (!access_token || stringsLoaded) return;
        loadTranslations();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [access_token, stringsLoaded]);

    if (access_token && isLoading) {
        return (
            <ThemeProvider>
                <Box
                    sx={{
                        display: "flex",
                        justifyContent: "center",
                        alignItems: "center",
                        height: "100vh",
                        width: "100vw",
                        backgroundColor: "background.default",
                    }}
                >
                    <CircularProgress />
                </Box>
            </ThemeProvider>
        );
    }

    return (
        <ThemeProvider>
            <Outlet />
        </ThemeProvider>
    );
}
