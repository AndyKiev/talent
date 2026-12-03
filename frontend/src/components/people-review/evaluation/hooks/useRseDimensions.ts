import { useState, type Dispatch, type SetStateAction } from "react";
import { flipCompetence, type RseDimensionType } from "../../peopleReviewApi";
import { deleteEmployeeFact } from "../../employeeFactApi";
import type { GetStringFn } from "../../../../types/getStringFn";
import type { EvaluationDraft } from "../../peopleReviewStore";
import {
    type DimensionOption,
    DimensionSide,
    type PendingFlip,
    type LocalEval,
    rankedCompetences,
    detectCompetenceFlip,
} from "../evaluationHelpers";

type OptionSetter = Dispatch<SetStateAction<DimensionOption[]>>;

interface Args {
    rid: number;
    updateEvalDraft: (rid: number, updater: (d: EvaluationDraft) => EvaluationDraft) => void;
    localEvals: LocalEval[];
    strongOptions: DimensionOption[];
    developOptions: DimensionOption[];
    visibleEvals: LocalEval[];
    competenceLabel: (key: string) => string;
    isStrongPicked: (key: string) => boolean;
    isDevelopPicked: (key: string) => boolean;
    summaryFullListActive: boolean;
    setLocalEvals: Dispatch<SetStateAction<LocalEval[]>>;
    setDevelopOptions: OptionSetter;
    setStrongDrafts: Dispatch<SetStateAction<Record<string, string>>>;
    setDevelopDrafts: Dispatch<SetStateAction<Record<string, string>>>;
    setSummaryFullCompetenceList: Dispatch<SetStateAction<boolean>>;
    summaryMinOptions: number;
    dimensionTypes: RseDimensionType[];
    getString: GetStringFn;
    flushAutosave: () => Promise<void>;
    setActiveTab: Dispatch<SetStateAction<number>>;
    onError: (message: string) => void;
    onNotice: (message: string) => void;
    strongDrafts: Record<string, string>;
    developDrafts: Record<string, string>;
}

export function useRseDimensions({
    rid,
    updateEvalDraft,
    localEvals,
    strongOptions,
    developOptions,
    visibleEvals,
    competenceLabel,
    isStrongPicked,
    isDevelopPicked,
    summaryFullListActive,
    setLocalEvals,
    setDevelopOptions,
    setStrongDrafts,
    setDevelopDrafts,
    setSummaryFullCompetenceList,
    summaryMinOptions,
    dimensionTypes,
    getString,
    flushAutosave,
    setActiveTab,
    onError,
    onNotice,
    strongDrafts,
    developDrafts,
}: Args) {
    const [strongOpenCard, setStrongOpenCard] = useState<string | null>(null);
    const [developOpenCard, setDevelopOpenCard] = useState<string | null>(null);
    const [pendingFlip, setPendingFlip] = useState<PendingFlip | null>(null);
    const [pendingSummaryReconcile, setPendingSummaryReconcile] = useState<
        { key: string; name: string; side: DimensionSide }[] | null
    >(null);

    const copyToSummary = (side: DimensionSide, key: string, text: string) => {
        const isStrong = side === DimensionSide.Strong;
        const openCard = isStrong ? strongOpenCard : developOpenCard;
        const name = competenceLabel(key);
        if (openCard !== key) {
            onNotice(getString("openSummaryEditFirst", { competence: name }));
            return;
        }
        const trimmed = text.trim();
        if (!trimmed) return;
        const options = isStrong ? strongOptions : developOptions;
        const draft = (isStrong ? strongDrafts : developDrafts)[key] ?? "";
        const saved = options.find((o) => o.dimension_key === key)?.comments ?? [];
        const present = [...saved.map((c) => c.trim()), ...draft.split("\n").map((l) => l.trim())];
        if (present.includes(trimmed)) {
            onNotice(getString("alreadyInSummary", { competence: name }));
            return;
        }
        const setter = isStrong ? setStrongDrafts : setDevelopDrafts;
        setter((prev) => ({ ...prev, [key]: prev[key] ? `${prev[key]}\n${trimmed}` : trimmed }));
    };
    const copyFactToStrong = (key: string, text: string) => copyToSummary(DimensionSide.Strong, key, text);
    const copyImprovementToDevelop = (key: string, text: string) => copyToSummary(DimensionSide.Develop, key, text);

    const strongCandidates = (
        summaryFullListActive ? visibleEvals : rankedCompetences(visibleEvals, "desc", summaryMinOptions)
    )
        .filter((e) => !strongOptions.some((o) => o.dimension_key === e.dimension_key))
        .map((e) => ({ key: e.dimension_key, name: competenceLabel(e.dimension_key) }));
    const developCandidates = (
        summaryFullListActive ? visibleEvals : rankedCompetences(visibleEvals, "asc", summaryMinOptions)
    )
        .filter((e) => !developOptions.some((o) => o.dimension_key === e.dimension_key))
        .map((e) => ({ key: e.dimension_key, name: competenceLabel(e.dimension_key) }));

    const computeMisplacedSummary = (): { key: string; name: string; side: DimensionSide }[] => {
        const strongKeys = new Set(
            rankedCompetences(visibleEvals, "desc", summaryMinOptions).map((e) => e.dimension_key),
        );
        const developKeys = new Set(
            rankedCompetences(visibleEvals, "asc", summaryMinOptions).map((e) => e.dimension_key),
        );
        const out: { key: string; name: string; side: DimensionSide }[] = [];
        for (const o of strongOptions) {
            if (developKeys.has(o.dimension_key) && !strongKeys.has(o.dimension_key)) {
                out.push({ key: o.dimension_key, name: competenceLabel(o.dimension_key), side: DimensionSide.Strong });
            }
        }
        for (const o of developOptions) {
            if (strongKeys.has(o.dimension_key) && !developKeys.has(o.dimension_key)) {
                out.push({ key: o.dimension_key, name: competenceLabel(o.dimension_key), side: DimensionSide.Develop });
            }
        }
        return out;
    };

    const handleSummaryFullListToggle = (next: boolean) => {
        if (next) {
            setSummaryFullCompetenceList(true);
            return;
        }
        const misplaced = computeMisplacedSummary();
        if (misplaced.length === 0) {
            setSummaryFullCompetenceList(false);
            return;
        }
        setPendingSummaryReconcile(misplaced);
    };

    const confirmSummaryReconcile = () => {
        if (!pendingSummaryReconcile) return;
        const strongDrop = new Set(
            pendingSummaryReconcile.filter((m) => m.side === DimensionSide.Strong).map((m) => m.key),
        );
        const developDrop = new Set(
            pendingSummaryReconcile.filter((m) => m.side === DimensionSide.Develop).map((m) => m.key),
        );
        const dropKeys = (rec: Record<string, string>, keys: Set<string>) => {
            const next = { ...rec };
            for (const k of keys) delete next[k];
            return next;
        };
        for (const e of localEvals) {
            if (strongDrop.has(e.dimension_key)) {
                for (const f of e.facts) void deleteEmployeeFact(f.id).catch(() => {});
            }
            if (developDrop.has(e.dimension_key)) {
                for (const f of e.improvements) void deleteEmployeeFact(f.id).catch(() => {});
            }
        }
        updateEvalDraft(rid, (d) => ({
            ...d,
            localEvals: d.localEvals.map((e) => {
                const clearFacts = strongDrop.has(e.dimension_key);
                const clearImp = developDrop.has(e.dimension_key);
                if (!clearFacts && !clearImp) return e;
                return { ...e, facts: clearFacts ? [] : e.facts, improvements: clearImp ? [] : e.improvements };
            }),
            strongOptions: d.strongOptions.filter((o) => !strongDrop.has(o.dimension_key)),
            developOptions: d.developOptions.filter((o) => !developDrop.has(o.dimension_key)),
            strongDrafts: dropKeys(d.strongDrafts, strongDrop),
            developDrafts: dropKeys(d.developDrafts, developDrop),
            summaryFullCompetenceList: false,
        }));
        setPendingSummaryReconcile(null);
    };

    const activateCompetenceTab = (key: string) => {
        const idx = visibleEvals.findIndex((e) => e.dimension_key === key);
        if (idx >= 0) setActiveTab(idx);
    };

    const addDimensionOption = (setter: OptionSetter, key: string) =>
        setter((prev) => {
            if (prev.some((o) => o.dimension_key === key)) return prev;
            const ev = visibleEvals.find((e) => e.dimension_key === key);
            if (!ev) return prev;
            return [
                ...prev,
                {
                    dimension_id: ev.dimension_id,
                    dimension_key: key,
                    dimension_name: competenceLabel(key),
                    dimension_color: ev.dimension_color,
                    comments: [],
                },
            ];
        });
    const removeDimensionOption = (setter: OptionSetter, key: string) =>
        setter((prev) => prev.filter((o) => o.dimension_key !== key));
    const removeDevelopOption = (key: string) => removeDimensionOption(setDevelopOptions, key);
    const addDimensionComment = (setter: OptionSetter, key: string, text: string) =>
        setter((prev) =>
            prev.map((o) => (o.dimension_key === key ? { ...o, comments: [...o.comments, text.trim()] } : o)),
        );
    const removeDimensionComment = (setter: OptionSetter, key: string, index: number) =>
        setter((prev) =>
            prev.map((o) =>
                o.dimension_key === key ? { ...o, comments: o.comments.filter((_, i) => i !== index) } : o,
            ),
        );
    const editDimensionComment = (setter: OptionSetter, key: string, index: number, text: string) =>
        setter((prev) =>
            prev.map((o) =>
                o.dimension_key === key
                    ? { ...o, comments: o.comments.map((c, i) => (i === index ? text.trim() : c)) }
                    : o,
            ),
        );
    const reorderDimensionOption = (setter: OptionSetter, from: number, toRow: number) => {
        const to = from < toRow ? toRow - 1 : toRow;
        if (from === to) return;
        setter((prev) => {
            const next = [...prev];
            const [moved] = next.splice(from, 1);
            next.splice(to, 0, moved);
            return next;
        });
    };

    const setCriterion = (evalId: number, index: number, value: number | null) => {
        setLocalEvals((prev) =>
            prev.map((e) => {
                if (e.id !== evalId) return e;
                const cs = { ...e.criterionScores };
                if (value == null) delete cs[index];
                else cs[index] = value;
                return { ...e, criterionScores: cs };
            }),
        );
    };

    const handleCriterionChange = (evalId: number, index: number, value: number | null) => {
        if (value == null) {
            setCriterion(evalId, index, value);
            return;
        }
        if (summaryFullListActive) {
            setCriterion(evalId, index, value);
            return;
        }
        const ev = localEvals.find((e) => e.id === evalId);
        if (!ev) {
            setCriterion(evalId, index, value);
            return;
        }
        const nextEvals = localEvals.map((e) =>
            e.id === evalId ? { ...e, criterionScores: { ...e.criterionScores, [index]: value } } : e,
        );
        const side = detectCompetenceFlip(
            nextEvals,
            ev.dimension_key,
            isStrongPicked(ev.dimension_key),
            isDevelopPicked(ev.dimension_key),
            summaryMinOptions,
        );
        if (!side) {
            setCriterion(evalId, index, value);
            return;
        }
        setPendingFlip({ evalId, index, value, key: ev.dimension_key, side, name: competenceLabel(ev.dimension_key) });
    };

    const confirmFlip = async () => {
        if (!pendingFlip) return;
        const { evalId, index, value, key, side } = pendingFlip;
        const leavingTypeId = dimensionTypes.find((t) => t.key === side)?.id;
        if (leavingTypeId == null) {
            onError(getString("dimensionTypesUnavailable"));
            return;
        }
        await flushAutosave();
        try {
            await flipCompetence(evalId, { criterion_index: index, new_score: value, leaving_type_id: leavingTypeId });
        } catch (err) {
            onError((err as Error).message);
            return;
        }
        const dropKey = (rec: Record<string, string>) => {
            if (!(key in rec)) return rec;
            const next = { ...rec };
            delete next[key];
            return next;
        };
        updateEvalDraft(rid, (d) => ({
            ...d,
            localEvals: d.localEvals.map((e) =>
                e.id === evalId
                    ? {
                          ...e,
                          criterionScores: { ...e.criterionScores, [index]: value },
                          facts: side === DimensionSide.Strong ? [] : e.facts,
                          improvements: side === DimensionSide.Develop ? [] : e.improvements,
                      }
                    : e,
            ),
            strongOptions:
                side === DimensionSide.Strong
                    ? d.strongOptions.filter((o) => o.dimension_key !== key)
                    : d.strongOptions,
            developOptions:
                side === DimensionSide.Develop
                    ? d.developOptions.filter((o) => o.dimension_key !== key)
                    : d.developOptions,
            strongDrafts: side === DimensionSide.Strong ? dropKey(d.strongDrafts) : d.strongDrafts,
            developDrafts: side === DimensionSide.Develop ? dropKey(d.developDrafts) : d.developDrafts,
        }));
        setPendingFlip(null);
    };

    return {
        strongCandidates,
        developCandidates,
        copyFactToStrong,
        copyImprovementToDevelop,
        setStrongOpenCard,
        setDevelopOpenCard,
        activateCompetenceTab,
        addDimensionOption,
        removeDimensionOption,
        removeDevelopOption,
        addDimensionComment,
        removeDimensionComment,
        editDimensionComment,
        reorderDimensionOption,
        handleSummaryFullListToggle,
        confirmSummaryReconcile,
        handleCriterionChange,
        confirmFlip,
        pendingFlip,
        setPendingFlip,
        pendingSummaryReconcile,
        setPendingSummaryReconcile,
    };
}
