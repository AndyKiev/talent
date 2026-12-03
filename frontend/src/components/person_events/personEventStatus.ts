import type { GetStringFn } from "../../types/getStringFn";
import { defineStatusMachine, type StatusChipColor } from "../../utils/statusMachine";
import { PersonEventStatus } from "./personEventApi";

export type PersonEventStatusKey = "draft" | "ready" | "applied";

export const personEventStatusMachine = defineStatusMachine<PersonEventStatusKey>({
    transitions: {
        draft: ["ready"],
        ready: ["applied", "draft"],
        applied: ["ready"],
    },
    meta: {
        draft: { color: "warning", labelKey: "draft", labelFallback: "draft" },
        ready: { color: "info", labelKey: "ready", labelFallback: "ready" },
        applied: { color: "success", labelKey: "applied", labelFallback: "applied" },
    },
});

const KEYS: readonly PersonEventStatusKey[] = [
    PersonEventStatus.Draft,
    PersonEventStatus.Ready,
    PersonEventStatus.Applied,
] as const;

const isKnown = (status: string): status is PersonEventStatusKey => KEYS.includes(status as PersonEventStatusKey);

export const personEventStatusColor = (status: string): StatusChipColor =>
    isKnown(status) ? personEventStatusMachine.color(status) : "default";

export const personEventStatusLabel = (status: string, getString: GetStringFn): string =>
    isKnown(status) ? personEventStatusMachine.label(status, getString) : getString(status) || status;
