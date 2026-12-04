import dayjs from "dayjs";
import type { GetStringFn } from "../../../types/getStringFn";
import type { RseDimensionItem } from "../peopleReviewApi";
import { FACT_KEY_IMPROVEMENT, type EmployeeFact } from "../employeeFactApi";

export enum DimensionSide {
    Strong = "strong",
    Develop = "develop",
}

export enum DragItemKind {
    Fact = "fact",
    Improvement = "improvement",
}

const DIMENSION_SIDE_LABEL_KEYS: Record<DimensionSide, string> = {
    [DimensionSide.Strong]: "strongCompetences",
    [DimensionSide.Develop]: "competencesToDevelop",
};
const DIMENSION_SIDE_FLIP_KEYS: Record<DimensionSide, string> = {
    [DimensionSide.Strong]: "flipCompetenceFromStrong",
    [DimensionSide.Develop]: "flipCompetenceFromDevelop",
};
const DRAG_ITEM_TITLE_KEYS: Record<DragItemKind, string> = {
    [DragItemKind.Fact]: "moveFactTitle",
    [DragItemKind.Improvement]: "moveImprovementTitle",
};
const DRAG_ITEM_CONFIRM_KEYS: Record<DragItemKind, string> = {
    [DragItemKind.Fact]: "moveFactConfirm",
    [DragItemKind.Improvement]: "moveImprovementConfirm",
};

export const dimensionSideLabelKey = (side: DimensionSide): string => DIMENSION_SIDE_LABEL_KEYS[side];
export const dimensionSideFlipKey = (side: DimensionSide): string => DIMENSION_SIDE_FLIP_KEYS[side];
export const dragItemTitleKey = (kind: DragItemKind): string => DRAG_ITEM_TITLE_KEYS[kind];
export const dragItemConfirmKey = (kind: DragItemKind): string => DRAG_ITEM_CONFIRM_KEYS[kind];

function pluralCat(n: number, lang: string): "One" | "Few" | "Many" {
    if (lang !== "ukr") return n === 1 ? "One" : "Many";
    const mod10 = n % 10;
    const mod100 = n % 100;
    if (mod10 === 1 && mod100 !== 11) return "One";
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return "Few";
    return "Many";
}

export function formatYearsMonths(iso: string, getString: GetStringFn, lang: string): string {
    const total = dayjs().diff(dayjs(iso), "month");
    const years = Math.floor(total / 12);
    const months = total % 12;
    const parts: string[] = [];
    if (years > 0) parts.push(getString(`durationYear${pluralCat(years, lang)}`, { n: years }));
    if (months > 0 || years === 0) parts.push(getString(`durationMonth${pluralCat(months, lang)}`, { n: months }));
    return parts.join(" ");
}

const DIMENSION_COLORS: Record<string, string> = {
    TRANSFORMATION: "#1565C0",
    ETHICS: "#2E7D32",
    MOBILIZATION: "#E65100",
    PEOPLE_PLANET: "#0097A7",
    OPENNESS: "#D32F2F",
    CUSTOMER_RESULTS: "#AD1457",
};
const FALLBACK_COLORS = ["#1565C0", "#2E7D32", "#E65100", "#0097A7", "#6A1B9A", "#AD1457", "#0277BD", "#558B2F"];

export function getDimColor(key: string, idx: number, dbColor?: string | null) {
    if (dbColor) return dbColor;
    return DIMENSION_COLORS[key] ?? FALLBACK_COLORS[idx % FALLBACK_COLORS.length];
}

const STRONG_ACCENTS = ["#00A651", "#1B873F", "#0CA678", "#0B7285", "#1971C2", "#1864AB", "#3B5BDB"];
const DEVELOP_ACCENTS = ["#E03131", "#C92A2A", "#D9480F", "#E8590C", "#F76707", "#F08C00", "#F59F00"];

function hexToRgb(hex: string): [number, number, number] | null {
    let h = hex.trim().replace("#", "");
    if (h.length === 3)
        h = h
            .split("")
            .map((c) => c + c)
            .join("");
    if (h.length !== 6) return null;
    const n = parseInt(h, 16);
    if (Number.isNaN(n)) return null;
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function colorDistance(a: [number, number, number], b: [number, number, number]): number {
    const rmean = (a[0] + b[0]) / 2;
    const dr = a[0] - b[0],
        dg = a[1] - b[1],
        db = a[2] - b[2];
    return Math.sqrt((2 + rmean / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rmean) / 256) * db * db);
}

export function pickSideAccent(family: DimensionSide, usedColors: Iterable<string>): string {
    const palette = family === DimensionSide.Strong ? STRONG_ACCENTS : DEVELOP_ACCENTS;
    const used = [...usedColors].map(hexToRgb).filter((c): c is [number, number, number] => c !== null);
    if (used.length === 0) return palette[0];
    let best = palette[0];
    let bestScore = -1;
    for (const cand of palette) {
        const rgb = hexToRgb(cand);
        if (!rgb) continue;
        const nearest = Math.min(...used.map((u) => colorDistance(rgb, u)));
        if (nearest > bestScore) {
            bestScore = nearest;
            best = cand;
        }
    }
    return best;
}

function pascalFromDimensionKey(key: string): string {
    return key
        .split("_")
        .filter(Boolean)
        .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
        .join("");
}

function translatedByDimension(getString: GetStringFn, prefix: string, key: string, fallback: string): string {
    if (!key) return fallback;
    const strKey = `${prefix}${pascalFromDimensionKey(key)}`;
    const text = getString(strKey);
    return text && text !== strKey ? text : fallback;
}

export function competenceName(getString: GetStringFn, key: string, fallback: string): string {
    return translatedByDimension(getString, "competence", key, fallback);
}

export function competenceHint(getString: GetStringFn, key: string, fallback: string): string {
    return translatedByDimension(getString, "competenceHint", key, fallback);
}

export interface LocalEval {
    id: number;
    dimension_id: number;
    dimension_name: string;
    dimension_key: string;
    dimension_description: string | null;
    dimension_is_active: boolean;
    dimension_color: string;
    dimension_sort_order: number;
    descriptors: string[];
    criterionScores: Record<number, number>;
    facts: EmployeeFact[];
    improvements: EmployeeFact[];
}

export interface DraggedItem {
    kind: DragItemKind;
    evalId: number | null;
    index: number;
    factId: number;
    text: string;
}

export interface PendingMove {
    kind: DragItemKind;
    fromEvalId: number | null;
    index: number;
    text: string;
    factId: number;
    toEvalId: number;
    toTabIndex: number;
    toName: string;
}

export interface PendingFactDelete {
    text: string;
    source: "list" | "pool";
    evalId: number | null;
    kind: DragItemKind | null;
    index: number | null;
    factId: number | null;
}

export function factKindOf(fact: EmployeeFact): DragItemKind {
    return fact.employee_fact_type_key === FACT_KEY_IMPROVEMENT ? DragItemKind.Improvement : DragItemKind.Fact;
}

export function parseDescriptors(hint: string): string[] {
    if (!hint) return [];
    return hint
        .split("\n")
        .map((line) =>
            line
                .replace(/^\s*[\u2022\-*]\s*/, "")
                .replace(/^\s*\d+[.)]\s*/, "")
                .trim(),
        )
        .filter((line) => line.length > 0);
}

export function evalMean(le: LocalEval): number | null {
    const vals = le.descriptors.map((_, i) => le.criterionScores[i]).filter((v): v is number => v != null);
    if (vals.length === 0) return null;
    return vals.reduce((a, b) => a + b, 0) / vals.length;
}

export function evalFilled(le: LocalEval): boolean {
    return le.descriptors.length > 0 && le.descriptors.every((_, i) => le.criterionScores[i] != null);
}

export const FOREIGN_LANGUAGES: { key: string; labelKey: "english" | "french" }[] = [
    { key: "english", labelKey: "english" },
    { key: "french", labelKey: "french" },
];

export interface DimensionOption {
    dimension_id: number;
    dimension_key: string;
    dimension_name: string;
    dimension_color: string;
    comments: string[];
}

const SUMMARY_MIN_OPTIONS = 2;

export function dimensionOptionsForType(items: RseDimensionItem[], typeId: number | undefined): DimensionOption[] {
    if (typeId == null) return [];
    return items
        .filter((i) => i.review_session_employee_dimension_type_id === typeId)
        .map((i) => ({
            dimension_id: i.dimension_id,
            dimension_key: i.dimension_key,
            dimension_name: i.dimension_name,
            dimension_color: i.dimension_color,
            comments: [...i.comments],
        }));
}

export function rankedCompetences(
    evals: LocalEval[],
    direction: "desc" | "asc",
    minOptions: number = SUMMARY_MIN_OPTIONS,
): LocalEval[] {
    const min = Math.max(1, Math.floor(minOptions));
    if (evals.length <= min) return [...evals];
    const sorted = [...evals].sort((a, b) =>
        direction === "desc" ? (evalMean(b) ?? 0) - (evalMean(a) ?? 0) : (evalMean(a) ?? 0) - (evalMean(b) ?? 0),
    );
    const threshold = evalMean(sorted[min - 1]) ?? 0;
    return sorted.filter((e) =>
        direction === "desc" ? (evalMean(e) ?? 0) >= threshold : (evalMean(e) ?? 0) <= threshold,
    );
}

export interface PendingFlip {
    evalId: number;
    index: number;
    value: number;
    key: string;
    side: DimensionSide;
    name: string;
}

export function detectCompetenceFlip(
    evals: LocalEval[],
    key: string,
    isStrongPicked: boolean,
    isDevelopPicked: boolean,
    minOptions: number = SUMMARY_MIN_OPTIONS,
): DimensionSide | null {
    const strongKeys = new Set(rankedCompetences(evals, "desc", minOptions).map((e) => e.dimension_key));
    const developKeys = new Set(rankedCompetences(evals, "asc", minOptions).map((e) => e.dimension_key));
    if (isStrongPicked && developKeys.has(key) && !strongKeys.has(key)) return DimensionSide.Strong;
    if (isDevelopPicked && strongKeys.has(key) && !developKeys.has(key)) return DimensionSide.Develop;
    return null;
}
