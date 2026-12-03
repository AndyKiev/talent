import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
    fetchRSEBySessionEmployee,
    fetchEvaluations,
    fetchEmployeeLanguageProfile,
    fetchReviewComments,
    fetchProposedLevel,
    fetchSessionLevels,
    fetchEmployeeEducations,
    fetchEmployeeChildren,
    type ReviewSessionEmployeeList,
} from "./peopleReviewApi";
import { fetchEmployeeTrainings } from "../employees/trainings/employeeTrainingApi";
import { fetchEligibleTrainingTypes } from "../training/training_types/trainingTypeApi";
import { fetchEmployeePhotoBlob } from "../../api/employeePhotoApi";
import { EMPLOYEE_TRAININGS_QK, TRAINING_TYPES_ELIGIBLE_QK } from "../../utils/queryKeys";
import { useBooleanSetting, useEffectiveBooleanSetting, useIntegerSetting } from "../../hooks/useAppSetting";

const PREFETCH_STALE = 5 * 60_000;

const START_DELAY_MS = 1_500;

export function useSiblingPrefetch({
    sid,
    currentEid,
    siblings,
    ready,
    paused = false,
}: {
    sid: number;
    currentEid: number;
    siblings: ReviewSessionEmployeeList[];
    ready: boolean;
    paused?: boolean;
}) {
    const qc = useQueryClient();
    const { enabled: prefetchEnabled } = useBooleanSetting("people_review_prefetch_employees");
    const { enabled: photosEnabled } = useEffectiveBooleanSetting("employee_photos_people_review");
    const { value: maxAhead } = useIntegerSetting("people_review_prefetch_max_employees", 5);

    const orderKey = siblings.map((s) => s.employee_id).join(",");

    useEffect(() => {
        if (!prefetchEnabled || !ready || paused || !sid || !currentEid || maxAhead <= 0) return;
        const ids = orderKey ? orderKey.split(",").map(Number) : [];
        if (ids.length < 2) return;
        const cur = ids.indexOf(currentEid);
        if (cur === -1) return;

        const queue = [...ids.slice(cur + 1), ...ids.slice(0, cur)].slice(0, maxAhead);
        if (queue.length === 0) return;

        let cancelled = false;

        const walk = async () => {
            for (const eid of queue) {
                if (cancelled) return;
                try {
                    const detail = await qc.fetchQuery({
                        queryKey: ["rse_detail", sid, eid],
                        queryFn: () => fetchRSEBySessionEmployee(sid, eid),
                        staleTime: PREFETCH_STALE,
                        retry: false,
                    });
                    if (cancelled) return;
                    const rid = detail.id;
                    const employeeId = detail.employee_id;
                    const prefetch = <T>(queryKey: readonly unknown[], queryFn: () => Promise<T>) =>
                        qc.prefetchQuery({ queryKey, queryFn, staleTime: PREFETCH_STALE, retry: false });
                    await Promise.allSettled([
                        prefetch(["evaluations", rid], () => fetchEvaluations(rid)),
                        prefetch(["review_comments", rid], () => fetchReviewComments(rid)),
                        prefetch(["proposed_level", rid], () => fetchProposedLevel(rid)),
                        prefetch(["session_levels", rid], () => fetchSessionLevels(rid)),
                        prefetch(["employee_language_profile", employeeId], () =>
                            fetchEmployeeLanguageProfile(employeeId),
                        ),
                        prefetch(["employee_educations", employeeId], () => fetchEmployeeEducations(employeeId)),
                        prefetch(["employee_children", employeeId], () => fetchEmployeeChildren(employeeId)),
                        prefetch(EMPLOYEE_TRAININGS_QK(employeeId), () => fetchEmployeeTrainings(employeeId)),
                        prefetch(TRAINING_TYPES_ELIGIBLE_QK(employeeId), () => fetchEligibleTrainingTypes(employeeId)),
                        ...(photosEnabled
                            ? [prefetch(["employee_photo", employeeId], () => fetchEmployeePhotoBlob(employeeId))]
                            : []),
                    ]);
                } catch {}
            }
        };

        const timer = window.setTimeout(() => {
            void walk();
        }, START_DELAY_MS);
        return () => {
            cancelled = true;
            window.clearTimeout(timer);
        };
    }, [prefetchEnabled, photosEnabled, maxAhead, ready, paused, sid, currentEid, orderKey, qc]);
}
