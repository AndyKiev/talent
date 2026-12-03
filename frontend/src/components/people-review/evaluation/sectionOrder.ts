import type { GetStringFn } from "../../../types/getStringFn";

export const SECTION_ORDER_SETTING_KEY = "people_review_section_order";

export enum EvaluationSection {
    EmployeeData = "employee_data",
    Analysis = "analysis",
    Competences = "competences",
}

export interface EvaluationSectionMeta {
    id: number;
    section: EvaluationSection;
    labelKey: string;
}

export const EVALUATION_SECTIONS: EvaluationSectionMeta[] = [
    { id: 1, section: EvaluationSection.EmployeeData, labelKey: "sectionEmployeeData" },
    { id: 2, section: EvaluationSection.Analysis, labelKey: "sectionCompetencesAnalysis" },
    { id: 3, section: EvaluationSection.Competences, labelKey: "sectionCompetenceDetails" },
];

export const DEFAULT_SECTION_ORDER: EvaluationSection[] = EVALUATION_SECTIONS.map((s) => s.section);

const BY_SECTION = new Map(EVALUATION_SECTIONS.map((s) => [s.section, s]));
const BY_ID = new Map(EVALUATION_SECTIONS.map((s) => [s.id, s]));

function isSection(value: unknown): value is EvaluationSection {
    return typeof value === "string" && BY_SECTION.has(value as EvaluationSection);
}

export function normalizeSectionOrder(value: unknown): EvaluationSection[] {
    const raw = Array.isArray(value) ? value : [];
    const seen = new Set<EvaluationSection>();
    const order: EvaluationSection[] = [];
    for (const entry of raw) {
        if (!isSection(entry) || seen.has(entry)) continue;
        seen.add(entry);
        order.push(entry);
    }
    for (const section of DEFAULT_SECTION_ORDER) {
        if (!seen.has(section)) order.push(section);
    }
    return order;
}

export function sectionMeta(section: EvaluationSection): EvaluationSectionMeta {
    return BY_SECTION.get(section) as EvaluationSectionMeta;
}

export function sectionsFromIds(ids: number[]): EvaluationSection[] {
    const sections = ids
        .map((id) => BY_ID.get(id))
        .filter((meta): meta is EvaluationSectionMeta => !!meta)
        .map((meta) => meta.section);
    return normalizeSectionOrder(sections);
}

export function sectionLabel(getString: GetStringFn, section: EvaluationSection): string {
    return getString(sectionMeta(section).labelKey);
}
