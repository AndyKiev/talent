import { create } from "zustand";
import { persist } from "zustand/middleware";
import { queryClient } from "../api/queryClient";

export interface AuthUser {
    id: number;
    code: string;
    name: string;
    email: string | null;
    is_active: boolean;
    job_id: number | null;
    lang_id: number | null;
    job: { id: number; name: string; description: string } | null;
    lang: { id: number; name: string; short_name: string } | null;
    groups: string[];
    operations: string[];
    can_access_test?: boolean;
    access_testing?: boolean;
}

interface AuthState {
    access_token: string | null;
    refresh_token: string | null;
    user: AuthUser | null;
    isAuthenticated: boolean;

    setTokens: (accessToken: string, refreshToken: string) => void;
    rotateTokens: (accessToken: string, refreshToken: string) => void;
    setAccessToken: (accessToken: string) => void;
    setUser: (user: AuthUser) => void;
    logout: () => void;
}

export const useAuthStore = create<AuthState>()(
    persist(
        (set) => ({
            access_token: null,
            refresh_token: null,
            user: null,
            isAuthenticated: false,

            setTokens: (accessToken, refreshToken) => {
                queryClient.clear();
                set({
                    access_token: accessToken,
                    refresh_token: refreshToken,
                    isAuthenticated: true,
                });
            },

            rotateTokens: (accessToken, refreshToken) =>
                set({
                    access_token: accessToken,
                    refresh_token: refreshToken,
                    isAuthenticated: true,
                }),

            setAccessToken: (accessToken) => set({ access_token: accessToken, isAuthenticated: true }),

            setUser: (user) => set({ user, isAuthenticated: true }),

            logout: () => {
                queryClient.clear();
                set({
                    access_token: null,
                    refresh_token: null,
                    user: null,
                    isAuthenticated: false,
                });
            },
        }),
        {
            name: "auth-storage",
            partialize: (state) => ({
                access_token: state.access_token,
                refresh_token: state.refresh_token,
            }),
        },
    ),
);
