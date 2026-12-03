import { useEffect, type Dispatch, type SetStateAction } from "react";
import type { GetStringFn } from "../../../../types/getStringFn";
import type {
    Evaluation,
    ReviewSessionEmployee,
    EmployeeLanguageProfile,
    RseDimensionType,
} from "../../peopleReviewApi";
import {
    usePeopleReviewStore,
    buildEvaluationDraft,
    EMPTY_EVAL_DRAFT,
    type EvaluationDraft,
} from "../../peopleReviewStore";

interface Args {
    rid: number;
    rseDetail: ReviewSessionEmployee | undefined;
    rseLoading: boolean;
    evaluations: Evaluation[];
    evalLoading: boolean;
    employeeId: number | undefined;
    langProfile: EmployeeLanguageProfile | undefined;
    langLoading: boolean;
    viewOnly: boolean;
    getString: GetStringFn;
    dimensionTypes: RseDimensionType[];
}

export function useEvaluationDraft({
    rid,
    rseDetail,
    rseLoading,
    evaluations,
    evalLoading,
    employeeId,
    langProfile,
    langLoading,
    viewOnly,
    getString,
    dimensionTypes,
}: Args) {
    const storeDraft = usePeopleReviewStore((s) => s.evalDrafts[rid]);
    const hydrateEvalDraft = usePeopleReviewStore((s) => s.hydrateEvalDraft);
    const updateEvalDraft = usePeopleReviewStore((s) => s.updateEvalDraft);
    const draft = storeDraft ?? EMPTY_EVAL_DRAFT;

    function makeSetter<K extends keyof EvaluationDraft>(key: K): Dispatch<SetStateAction<EvaluationDraft[K]>> {
        return (action) =>
            updateEvalDraft(rid, (d) => ({
                ...d,
                [key]:
                    typeof action === "function"
                        ? (action as (prev: EvaluationDraft[K]) => EvaluationDraft[K])(d[key])
                        : action,
            }));
    }
    const setLocalEvals = makeSetter("localEvals");
    const setLangSel = makeSetter("langSel");
    const setEmployeeFeedback = makeSetter("employeeFeedback");
    const setManagerFeedback = makeSetter("managerFeedback");
    const setResults = makeSetter("results");
    const setStrongOptions = makeSetter("strongOptions");
    const setDevelopOptions = makeSetter("developOptions");
    const setStrongDrafts = makeSetter("strongDrafts");
    const setDevelopDrafts = makeSetter("developDrafts");
    const setSummaryFullCompetenceList = makeSetter("summaryFullCompetenceList");

    const hydrationReady =
        !!rseDetail &&
        !rseLoading &&
        !evalLoading &&
        dimensionTypes.length > 0 &&
        (!employeeId || (langProfile !== undefined && !langLoading));

    useEffect(() => {
        if (viewOnly) return; // view-only re-hydration is handled separately below
        if (!hydrationReady || !rseDetail || storeDraft) return;
        hydrateEvalDraft(rid, buildEvaluationDraft(rseDetail, evaluations, langProfile, getString, dimensionTypes));
    }, [
        viewOnly,
        hydrationReady,
        storeDraft,
        rid,
        rseDetail,
        evaluations,
        langProfile,
        getString,
        dimensionTypes,
        hydrateEvalDraft,
    ]);

    useEffect(() => {
        if (!viewOnly || !hydrationReady || !rseDetail) return;
        hydrateEvalDraft(rid, buildEvaluationDraft(rseDetail, evaluations, langProfile, getString, dimensionTypes));
    }, [
        viewOnly,
        hydrationReady,
        rid,
        rseDetail,
        evaluations,
        langProfile,
        getString,
        dimensionTypes,
        hydrateEvalDraft,
    ]);

    return {
        storeDraft,
        draft,
        updateEvalDraft,
        hydrationReady,
        setLocalEvals,
        setLangSel,
        setEmployeeFeedback,
        setManagerFeedback,
        setResults,
        setStrongOptions,
        setDevelopOptions,
        setStrongDrafts,
        setDevelopDrafts,
        setSummaryFullCompetenceList,
    };
}
