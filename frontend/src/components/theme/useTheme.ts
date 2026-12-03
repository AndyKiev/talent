import { createContext, useContext } from "react";
import type { ThemeKey } from "./themes";
import type { Theme as AppTheme } from "./themes";

export interface ThemeContextValue {
    t: AppTheme;
    themeKey: ThemeKey;
    setThemeKey: (key: ThemeKey) => void;
    availableThemes: ThemeKey[];
    mode: "light" | "dark";
    toggle: () => void;
}

export const ThemeContext = createContext<ThemeContextValue | undefined>(undefined);

export const useTheme = (): ThemeContextValue => {
    const ctx = useContext(ThemeContext);
    if (!ctx) throw new Error("useTheme must be used within ThemeProvider");
    return ctx;
};
