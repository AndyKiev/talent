import { defineStatusMachine, type StatusChipColor } from "../../../utils/statusMachine";

export type EmployeeEventStatus = "draft" | "ready" | "applied";

export const employeeEventStatusMachine = defineStatusMachine<EmployeeEventStatus>({
    transitions: {
        applied: ["ready"],
        ready: ["draft"],
        draft: [],
    },
    meta: {
        draft: { color: "warning", labelKey: "draft", labelFallback: "draft" },
        ready: { color: "info", labelKey: "ready", labelFallback: "ready" },
        applied: { color: "success", labelKey: "applied", labelFallback: "applied" },
    },
});

export const eventStatusColor = (status: string): StatusChipColor =>
    (["draft", "ready", "applied"] as const).includes(status as EmployeeEventStatus)
        ? employeeEventStatusMachine.color(status as EmployeeEventStatus)
        : "default";

export const revertTargetOf = (status: string): EmployeeEventStatus | null => {
    const next = (["draft", "ready", "applied"] as const).includes(status as EmployeeEventStatus)
        ? employeeEventStatusMachine.nextStatuses(status as EmployeeEventStatus)
        : [];
    return next.length > 0 ? next[0] : null;
};
