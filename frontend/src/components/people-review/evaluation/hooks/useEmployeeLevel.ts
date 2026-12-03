import { useEffect, useRef } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { GetStringFn } from "../../../../types/getStringFn";
import {
    setEmployeeCurrentLevel,
    type ReviewLevelLite,
    type ProposedLevel,
    type ReviewSessionEmployee,
} from "../../peopleReviewApi";

interface Args {
    sid: number;
    eid: number;
    rseDetail: ReviewSessionEmployee | undefined;
    employeeId: number | undefined;
    viewOnly: boolean;
    allLevels: ReviewLevelLite[];
    sessionLevels: ReviewLevelLite[];
    proposedLevel: ProposedLevel | null | undefined;
    persistDefaultLevel: boolean;
    getString: GetStringFn;
    onError: (message: string) => void;
}

export function useEmployeeLevel({
    sid,
    eid,
    rseDetail,
    employeeId,
    viewOnly,
    allLevels,
    sessionLevels,
    proposedLevel,
    persistDefaultLevel,
    getString,
    onError,
}: Args) {
    const qc = useQueryClient();

    const findLevel = (id: number | null) =>
        id == null ? null : (allLevels.find((l) => l.id === id) ?? sessionLevels.find((l) => l.id === id) ?? null);
    const proposedLevelKey = proposedLevel ? (findLevel(proposedLevel.level_id)?.name_key ?? null) : null;
    const proposedLevelName = proposedLevelKey ? getString(proposedLevelKey) : null;

    const currentLevelId = rseDetail?.current_level_id ?? null;
    const baseLevelId = [...allLevels].sort((a, b) => a.sort_order - b.sort_order)[0]?.id ?? null;
    const displayLevelId = currentLevelId ?? baseLevelId;
    const currentLevelObj = findLevel(displayLevelId);
    const proposedLevelObj = proposedLevel ? findLevel(proposedLevel.level_id) : null;
    const proposedLevelSense: "increase" | "same" | "decrease" | null =
        currentLevelObj && proposedLevelObj
            ? proposedLevelObj.sort_order > currentLevelObj.sort_order
                ? "increase"
                : proposedLevelObj.sort_order < currentLevelObj.sort_order
                  ? "decrease"
                  : "same"
            : null;

    const levelDecisionComplete = (() => {
        if (!currentLevelId) return true;
        if (!proposedLevel) return false;
        if (proposedLevelSense === "decrease") return true;
        const frozenLevel = sessionLevels.find((l) => l.id === proposedLevel.level_id);
        const reqs = frozenLevel
            ? frozenLevel.requirements
            : (proposedLevelObj?.requirements ?? []).filter((r) => r.is_active);
        const answered = new Set(
            proposedLevel.answers.filter((a) => (a.facts ?? "").trim()).map((a) => a.requirement_id),
        );
        return reqs.every((r) => answered.has(r.id));
    })();

    const currentLevelMut = useMutation({
        mutationFn: (levelId: number) => setEmployeeCurrentLevel(employeeId!, levelId),
        onSuccess: async () => {
            await qc.invalidateQueries({ queryKey: ["rse_detail", sid, eid] });
        },
        onError: (err: Error) => onError(err.message),
    });

    const persistedLevelForRef = useRef<number | null>(null);
    useEffect(() => {
        if (!persistDefaultLevel || viewOnly) return;
        if (!employeeId || currentLevelId != null || baseLevelId == null) return;
        if (currentLevelMut.isPending || persistedLevelForRef.current === employeeId) return;
        persistedLevelForRef.current = employeeId;
        currentLevelMut.mutate(baseLevelId);
    }, [persistDefaultLevel, viewOnly, employeeId, currentLevelId, baseLevelId, currentLevelMut]);

    return {
        displayLevelId,
        proposedLevelName,
        proposedLevelSense,
        levelDecisionComplete,
        currentLevelMut,
    };
}
