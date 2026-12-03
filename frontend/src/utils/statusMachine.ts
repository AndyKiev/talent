import type { GetStringFn } from "../types/getStringFn";

export type StatusChipColor = "default" | "primary" | "secondary" | "info" | "success" | "warning" | "error";

export type StatusButtonColor = "inherit" | "primary" | "secondary" | "info" | "success" | "warning" | "error";

export interface StatusMeta {
    color: StatusChipColor;
    labelKey: string;
    labelFallback: string;
    transitionLabelKey?: string;
    transitionLabelFallback?: string;
    transitionColor?: StatusButtonColor;
}

export interface StatusMachineConfig<S extends string> {
    transitions: Record<S, readonly S[]>;
    meta: Record<S, StatusMeta>;
}

export interface StatusMachine<S extends string> {
    statuses: readonly S[];
    nextStatuses: (from: S) => readonly S[];
    canMove: (from: S, to: S) => boolean;
    isTerminal: (s: S) => boolean;
    color: (s: S) => StatusChipColor;
    label: (s: S, getString: GetStringFn) => string;
    transitionLabel: (to: S, getString: GetStringFn) => string;
    transitionColor: (to: S) => StatusButtonColor;
}

export function defineStatusMachine<S extends string>(config: StatusMachineConfig<S>): StatusMachine<S> {
    const { transitions, meta } = config;
    return {
        statuses: Object.keys(transitions) as S[],
        nextStatuses: (from) => transitions[from] ?? [],
        canMove: (from, to) => (transitions[from] ?? []).includes(to),
        isTerminal: (s) => (transitions[s] ?? []).length === 0,
        color: (s) => meta[s]?.color ?? "default",
        label: (s, getString) => getString(meta[s]?.labelKey ?? "") || meta[s]?.labelFallback || s,
        transitionLabel: (to, getString) =>
            getString(meta[to]?.transitionLabelKey ?? "") || meta[to]?.transitionLabelFallback || s2label(to),
        transitionColor: (to) => meta[to]?.transitionColor ?? "primary",
    };
}

const s2label = (s: string): string => s;
