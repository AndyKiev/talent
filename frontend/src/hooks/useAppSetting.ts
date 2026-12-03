import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import {
    fetchEffectiveSettingsForMe,
    type AppSetting,
    type SettingValue,
} from "../components/developer/settings/settingsApi";
import { EFFECTIVE_SETTINGS_QK } from "../utils/queryKeys";

function useEffectiveSettings() {
    return useQuery({
        queryKey: EFFECTIVE_SETTINGS_QK,
        queryFn: fetchEffectiveSettingsForMe,
        staleTime: 5 * 60_000,
    });
}

function useAppSetting(key: string) {
    const { data, isLoading, isError } = useEffectiveSettings();
    const setting: AppSetting | undefined = useMemo(() => data?.find((s) => s.key === key), [data, key]);
    const value: SettingValue | undefined = setting?.value ?? undefined;
    return { value, setting, isLoading, isError };
}

export function useBooleanSetting(key: string): { enabled: boolean; isLoading: boolean } {
    const { value, isLoading } = useAppSetting(key);
    return { enabled: value === true, isLoading };
}

export function useIntegerSetting(key: string, fallback: number): { value: number; isLoading: boolean } {
    const { value, isLoading } = useAppSetting(key);
    const num = typeof value === "number" ? value : Number(value);
    return { value: Number.isFinite(num) ? num : fallback, isLoading };
}

export function useEffectiveBooleanSetting(key: string): { enabled: boolean; isLoading: boolean } {
    const { data: settings, isLoading } = useEffectiveSettings();
    const enabled = useMemo(() => {
        if (!settings) return false;
        const byId = new Map(settings.map((s) => [s.id, s]));
        let cur = settings.find((s) => s.key === key);
        if (!cur) return false; // not seeded -> off (safe)
        const seen = new Set<number>();
        while (cur && !seen.has(cur.id)) {
            seen.add(cur.id);
            if (cur.value !== true) return false;
            cur = cur.parent_id != null ? byId.get(cur.parent_id) : undefined;
        }
        return true;
    }, [settings, key]);
    return { enabled, isLoading };
}

export function useJsonSetting(key: string): { value: unknown; isLoading: boolean } {
    const { value, isLoading } = useAppSetting(key);
    return { value, isLoading };
}
