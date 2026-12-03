import { create } from "zustand";
import type { GetStringFn } from "../../types/getStringFn";
import type {
    Evaluation,
    ReviewSessionEmployee,
    EmployeeLanguageProfile,
    RseDimensionType,
    RseFeedbackItem,
} from "./peopleReviewApi";
import {
    type LocalEval,
    type DimensionOption,
    DimensionSide,
    competenceHint,
    competenceName,
    parseDescriptors,
    dimensionOptionsForType,
} from "./evaluation/evaluationHelpers";

export interface EvaluationDraft {
    localEvals: LocalEval[];
    langSel: Record<string, number | null>;
    employeeFeedback: string;
    managerFeedback: string;
    results: string[];
    strongOptions: DimensionOption[];
    developOptions: DimensionOption[];
    strongDrafts: Record<string, string>;
    developDrafts: Record<string, string>;
    summaryFullCompetenceList: boolean;
}

export interface ProposedDraft {
    levelId: number | "";
    answers: Record<number, string[]>;
    drafts: Record<number, string>;
}

export const EMPTY_EVAL_DRAFT: EvaluationDraft = Object.freeze({
    localEvals: [],
    langSel: Object.freeze({ english: null, french: null }) as Record<string, number | null>,
    employeeFeedback: "",
    managerFeedback: "",
    results: [],
    strongOptions: [],
    developOptions: [],
    strongDrafts: Object.freeze({}) as Record<string, string>,
    developDrafts: Object.freeze({}) as Record<string, string>,
    summaryFullCompetenceList: false,
});

export const EMPTY_PROPOSED_DRAFT: ProposedDraft = Object.freeze({
    levelId: "",
    answers: Object.freeze({}) as Record<number, string[]>,
    drafts: Object.freeze({}) as Record<number, string>,
});

function buildLocalEvals(evaluations: Evaluation[], getString: GetStringFn): LocalEval[] {
    const ordered = [...evaluations].sort((a, b) => a.dimension_sort_order - b.dimension_sort_order || a.id - b.id);
    return ordered.map((e) => {
        let descriptors = (e.criteria ?? [])
            .slice()
            .sort((a, b) => a.sort_order - b.sort_order || a.id - b.id)
            .map((c) => c.text);
        if (descriptors.length === 0) {
            const hintText = competenceHint(getString, e.dimension_key, e.dimension_description ?? "");
            descriptors = parseDescriptors(hintText);
        }
        if (descriptors.length === 0) {
            descriptors = [competenceName(getString, e.dimension_key, e.dimension_name)];
        }
        const criterionScores: Record<number, number> = {};
        for (const cs of e.criterion_scores) {
            if (cs.criterion_index >= 0 && cs.criterion_index < descriptors.length) {
                criterionScores[cs.criterion_index] = cs.score;
            }
        }
        return {
            id: e.id,
            dimension_id: e.dimension_id,
            dimension_name: e.dimension_name,
            dimension_key: e.dimension_key,
            dimension_description: e.dimension_description ?? null,
            dimension_is_active: e.dimension_is_active,
            dimension_color: e.dimension_color,
            dimension_sort_order: e.dimension_sort_order,
            descriptors,
            criterionScores,
            facts: e.facts,
            improvements: e.improvements,
        };
    });
}

export const RSE_FEEDBACK_EMPLOYEE = "employee";
export const RSE_FEEDBACK_MANAGER = "manager";

const feedbackText = (items: RseFeedbackItem[] | undefined, key: string): string =>
    items?.find((f) => f.review_session_employee_feedback_type_key === key)?.text ?? "";

export function buildEvaluationDraft(
    rseDetail: ReviewSessionEmployee,
    evaluations: Evaluation[],
    langProfile: EmployeeLanguageProfile | undefined,
    getString: GetStringFn,
    dimensionTypes: RseDimensionType[],
): EvaluationDraft {
    const langSel: Record<string, number | null> = { english: null, french: null };
    if (langProfile) {
        for (const l of langProfile.languages) langSel[l.language] = l.level_id;
    }
    const items = rseDetail.dimensions ?? [];
    const typeId = (key: DimensionSide) => dimensionTypes.find((t) => t.key === key)?.id;
    return {
        localEvals: buildLocalEvals(evaluations, getString),
        langSel,
        employeeFeedback: feedbackText(rseDetail.feedbacks, RSE_FEEDBACK_EMPLOYEE),
        managerFeedback: feedbackText(rseDetail.feedbacks, RSE_FEEDBACK_MANAGER),
        results: (rseDetail.results ?? []).map((r) => r.text),
        strongOptions: dimensionOptionsForType(items, typeId(DimensionSide.Strong)),
        developOptions: dimensionOptionsForType(items, typeId(DimensionSide.Develop)),
        strongDrafts: {},
        developDrafts: {},
        summaryFullCompetenceList: rseDetail.summary_full_competence_list ?? false,
    };
}

interface PeopleReviewStore {
    evalDrafts: Record<number, EvaluationDraft>;
    proposedDrafts: Record<number, ProposedDraft>;

    hydrateEvalDraft: (rseId: number, draft: EvaluationDraft) => void;
    updateEvalDraft: (rseId: number, updater: (d: EvaluationDraft) => EvaluationDraft) => void;
    clearEvalDraft: (rseId: number) => void;

    hydrateProposedDraft: (rseId: number, draft: ProposedDraft) => void;
    updateProposedDraft: (rseId: number, updater: (d: ProposedDraft) => ProposedDraft) => void;
    clearProposedDraft: (rseId: number) => void;
}

export const usePeopleReviewStore = create<PeopleReviewStore>((set) => ({
    evalDrafts: {},
    proposedDrafts: {},

    hydrateEvalDraft: (rseId, draft) => set((state) => ({ evalDrafts: { ...state.evalDrafts, [rseId]: draft } })),
    updateEvalDraft: (rseId, updater) =>
        set((state) => ({
            evalDrafts: {
                ...state.evalDrafts,
                [rseId]: updater(state.evalDrafts[rseId] ?? EMPTY_EVAL_DRAFT),
            },
        })),
    clearEvalDraft: (rseId) =>
        set((state) => {
            if (!(rseId in state.evalDrafts)) return state;
            const next = { ...state.evalDrafts };
            delete next[rseId];
            return { evalDrafts: next };
        }),

    hydrateProposedDraft: (rseId, draft) =>
        set((state) => ({ proposedDrafts: { ...state.proposedDrafts, [rseId]: draft } })),
    updateProposedDraft: (rseId, updater) =>
        set((state) => ({
            proposedDrafts: {
                ...state.proposedDrafts,
                [rseId]: updater(state.proposedDrafts[rseId] ?? EMPTY_PROPOSED_DRAFT),
            },
        })),
    clearProposedDraft: (rseId) =>
        set((state) => {
            if (!(rseId in state.proposedDrafts)) return state;
            const next = { ...state.proposedDrafts };
            delete next[rseId];
            return { proposedDrafts: next };
        }),
}));
