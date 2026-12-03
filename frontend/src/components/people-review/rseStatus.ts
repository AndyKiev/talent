import type { GetStringFn } from "../../types/getStringFn";
import { defineStatusMachine, type StatusChipColor } from "../../utils/statusMachine";

export type RseStatus = "open" | "reviewed" | "closed";

export const rseStatusMachine = defineStatusMachine<RseStatus>({
    transitions: {
        open: ["reviewed"],
        reviewed: ["closed", "open"],
        closed: ["reviewed", "open"],
    },
    meta: {
        open: { color: "info", labelKey: "statusOpen", labelFallback: "open" },
        reviewed: { color: "warning", labelKey: "statusReviewed", labelFallback: "reviewed" },
        closed: { color: "success", labelKey: "statusClosed", labelFallback: "closed" },
    },
});

export const rseStatusColor = (status: string): StatusChipColor =>
    (["open", "reviewed", "closed"] as const).includes(status as RseStatus)
        ? rseStatusMachine.color(status as RseStatus)
        : "default";

export const rseStatusLabel = (status: string, getString: GetStringFn): string =>
    (["open", "reviewed", "closed"] as const).includes(status as RseStatus)
        ? rseStatusMachine.label(status as RseStatus, getString)
        : getString(status) || status;

export const RSE_STATUS_HEX: Record<string, string> = {
    open: "#1565C0",
    reviewed: "#E65100",
    closed: "#2E7D32",
};

const SESSION_STATUS_LABEL_KEYS: Record<string, string> = {
    pending: "statusPending",
    open: "statusOpen",
    closed: "statusClosed",
};

export const sessionStatusLabel = (status: string, getString: GetStringFn): string =>
    getString(SESSION_STATUS_LABEL_KEYS[status] ?? status) || status;

const SESSION_STATUS_COLORS: Record<string, StatusChipColor> = {
    open: "success",
    closed: "error",
    pending: "default",
};

export const sessionStatusColor = (status: string): StatusChipColor => SESSION_STATUS_COLORS[status] ?? "default";

export const isRseEditable = (status?: string, sessionStatus?: string): boolean =>
    status === "open" && sessionStatus === "open";

export const canTransitionRse = (from: string, to: RseStatus, sessionStatus: string): boolean =>
    sessionStatus !== "closed" && rseStatusMachine.canMove(from as RseStatus, to);
