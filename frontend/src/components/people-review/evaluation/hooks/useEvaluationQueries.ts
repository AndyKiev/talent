import { useState, useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import {
    fetchRSEBySessionEmployee,
    fetchMyScopes,
    fetchSessionEmployees,
    fetchEvaluations,
    fetchLanguageLevels,
    fetchEmployeeLanguageProfile,
    fetchReviewLevels,
    fetchSessionLevels,
    fetchProposedLevel,
    fetchReviewComments,
    fetchRseDimensionTypes,
    fetchRseFeedbackTypes,
} from "../../peopleReviewApi";
import { fetchEmployeeFactTypes, fetchUnlinkedFacts } from "../../employeeFactApi";
import {
    PEOPLE_REVIEW_MY_SCOPES_QK,
    EMPLOYEE_FACT_TYPES_QK,
    EMPLOYEE_UNLINKED_FACTS_QK,
    RSE_DIMENSION_TYPES_QK,
    RSE_FEEDBACK_TYPES_QK,
} from "../../../../utils/queryKeys";
import { useSiblingPrefetch } from "../../useSiblingPrefetch";

export function useEvaluationQueries(sid: number, eid: number) {
    const navigate = useNavigate();
    const qc = useQueryClient();

    const { data: scopes, isFetching: scopesFetching } = useQuery({
        queryKey: PEOPLE_REVIEW_MY_SCOPES_QK,
        queryFn: fetchMyScopes,
        staleTime: 60_000,
    });
    const activeRoleId = scopes?.active.process_role_id ?? null;
    const activeRole = scopes?.roles.find((r) => r.process_role_id === activeRoleId) ?? null;
    const isSupervision = activeRole?.link_target === "department";
    const viewOnly = isSupervision || !scopes;

    const { data: rseDetail, isLoading: rseLoading } = useQuery({
        queryKey: ["rse_detail", sid, eid],
        queryFn: () => fetchRSEBySessionEmployee(sid, eid),
        staleTime: 30_000,
        enabled: !!sid && !!eid,
        retry: false,
    });
    const rid = rseDetail?.id ?? 0;

    const sessionId = sid;
    const { data: siblings = [], isFetching: siblingsFetching } = useQuery({
        queryKey: ["session_employees", sessionId],
        queryFn: () => fetchSessionEmployees(sessionId),
        staleTime: 30_000,
        enabled: !!sessionId,
    });

    const { data: evaluations = [], isLoading: evalLoading } = useQuery({
        queryKey: ["evaluations", rid],
        queryFn: () => fetchEvaluations(rid),
        staleTime: 30_000,
        enabled: !!rid,
    });

    useSiblingPrefetch({
        sid,
        currentEid: eid,
        siblings,
        ready: !!rid && !evalLoading,
        paused: scopesFetching || siblingsFetching,
    });

    const employeeId = rseDetail?.employee_id;
    const { data: langLevels = [] } = useQuery({
        queryKey: ["language_levels"],
        queryFn: fetchLanguageLevels,
        staleTime: 5 * 60_000,
    });

    const {
        data: dimensionTypes = [],
        isError: dimensionTypesError,
        isSuccess: dimensionTypesLoaded,
    } = useQuery({
        queryKey: RSE_DIMENSION_TYPES_QK,
        queryFn: fetchRseDimensionTypes,
        staleTime: 5 * 60_000,
    });
    const dimensionTypesUnavailable = dimensionTypesError || (dimensionTypesLoaded && dimensionTypes.length === 0);

    const { data: feedbackTypes = [] } = useQuery({
        queryKey: RSE_FEEDBACK_TYPES_QK,
        queryFn: fetchRseFeedbackTypes,
        staleTime: 5 * 60_000,
    });

    const { data: factTypes = [] } = useQuery({
        queryKey: EMPLOYEE_FACT_TYPES_QK,
        queryFn: fetchEmployeeFactTypes,
        staleTime: 5 * 60_000,
    });
    const { data: unlinkedFacts = [], refetch: refetchUnlinkedFacts } = useQuery({
        queryKey: EMPLOYEE_UNLINKED_FACTS_QK(employeeId ?? 0),
        queryFn: () => fetchUnlinkedFacts(employeeId!),
        enabled: !!employeeId,
        staleTime: 15_000,
    });
    const { data: langProfile, isLoading: langLoading } = useQuery({
        queryKey: ["employee_language_profile", employeeId],
        queryFn: () => fetchEmployeeLanguageProfile(employeeId!),
        staleTime: 30_000,
        enabled: !!employeeId,
    });

    const { data: comments = [] } = useQuery({
        queryKey: ["review_comments", rid],
        queryFn: () => fetchReviewComments(rid),
        enabled: !!rid,
        staleTime: 15_000,
    });

    const { data: allLevels = [] } = useQuery({
        queryKey: ["review_levels", "active"],
        queryFn: () => fetchReviewLevels(true),
        staleTime: 5 * 60_000,
    });
    const { data: sessionLevels = [] } = useQuery({
        queryKey: ["session_levels", rid],
        queryFn: () => fetchSessionLevels(rid),
        enabled: !!rid,
        staleTime: 5 * 60_000,
    });
    const { data: proposedLevel } = useQuery({
        queryKey: ["proposed_level", rid],
        queryFn: () => fetchProposedLevel(rid),
        enabled: !!rid,
        staleTime: 30_000,
    });

    const [refreshing, setRefreshing] = useState(false);
    const refreshPersonData = async () => {
        setRefreshing(true);
        try {
            await Promise.all([
                qc.invalidateQueries({ queryKey: ["rse_detail", sid, eid] }),
                qc.invalidateQueries({ queryKey: ["evaluations", rid] }),
                qc.invalidateQueries({ queryKey: ["employee_language_profile", employeeId] }),
                qc.invalidateQueries({ queryKey: ["review_comments", rid] }),
                qc.invalidateQueries({ queryKey: ["proposed_level", rid] }),
            ]);
        } finally {
            setRefreshing(false);
        }
    };

    const realignTargetId =
        !siblingsFetching && siblings.length > 0 && !siblings.some((s) => s.employee_id === eid)
            ? siblings[0].employee_id
            : null;
    useEffect(() => {
        if (realignTargetId != null && realignTargetId !== eid) {
            navigate({
                to: "/people_review/$sessionId/employee/$employeeId",
                params: { sessionId: String(sid), employeeId: String(realignTargetId) },
                replace: true,
            });
        }
    }, [realignTargetId, eid, sid, navigate]);

    return {
        scopes,
        scopesFetching,
        activeRoleId,
        activeRole,
        isSupervision,
        viewOnly,
        rseDetail,
        rseLoading,
        rid,
        sessionId,
        siblings,
        siblingsFetching,
        evaluations,
        evalLoading,
        langLevels,
        employeeId,
        langProfile,
        langLoading,
        dimensionTypes,
        dimensionTypesUnavailable,
        feedbackTypes,
        factTypes,
        unlinkedFacts,
        refetchUnlinkedFacts,
        comments,
        allLevels,
        sessionLevels,
        proposedLevel,
        refreshPersonData,
        refreshing,
        realignTargetId,
    };
}
