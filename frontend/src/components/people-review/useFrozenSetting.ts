import { useQuery } from "@tanstack/react-query";
import { fetchSessionFrozenSettings } from "./peopleReviewApi";
import { useBooleanSetting } from "../../hooks/useAppSetting";

export function useFrozenBooleanSetting(sessionId: number, key: string): { enabled: boolean; isLoading: boolean } {
    const { data, isLoading: frozenLoading } = useQuery({
        queryKey: ["review_session_frozen_settings", sessionId],
        queryFn: () => fetchSessionFrozenSettings(sessionId),
        enabled: Number.isFinite(sessionId) && sessionId > 0,
        staleTime: 10 * 60_000,
    });
    const { enabled: liveEnabled, isLoading: liveLoading } = useBooleanSetting(key);
    const hasFrozen = !!data && key in data;
    const enabled = hasFrozen ? data[key] === true : liveEnabled;
    return { enabled, isLoading: frozenLoading || (!hasFrozen && liveLoading) };
}
