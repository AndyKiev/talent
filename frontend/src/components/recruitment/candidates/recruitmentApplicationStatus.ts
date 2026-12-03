import type { GetStringFn } from "../../../types/getStringFn";
import type { RecruitmentApplicationStatusKey } from "./recruitmentApplicationApi";
import { defineStatusMachine, type StatusChipColor } from "../../../utils/statusMachine";

export const PIPELINE_ORDER: RecruitmentApplicationStatusKey[] = [
    "applied",
    "screen",
    "interview",
    "offer",
    "hired",
    "rejected",
];

export const pipelineStatusMachine = defineStatusMachine<RecruitmentApplicationStatusKey>({
    transitions: {
        applied: ["screen", "interview", "offer", "hired", "rejected"],
        screen: ["interview", "offer", "hired", "rejected"],
        interview: ["offer", "hired", "rejected"],
        offer: ["hired", "rejected"],
        hired: [],
        rejected: [],
    },
    meta: {
        applied: { color: "default", labelKey: "pipelineApplied", labelFallback: "applied" },
        screen: { color: "info", labelKey: "pipelineScreen", labelFallback: "screen" },
        interview: { color: "secondary", labelKey: "pipelineInterview", labelFallback: "interview" },
        offer: { color: "warning", labelKey: "pipelineOffer", labelFallback: "offer" },
        hired: { color: "success", labelKey: "pipelineHired", labelFallback: "hired" },
        rejected: { color: "error", labelKey: "pipelineRejected", labelFallback: "rejected" },
    },
});

export const PIPELINE_STATUS_COLOR: Record<RecruitmentApplicationStatusKey, StatusChipColor> = {
    applied: pipelineStatusMachine.color("applied"),
    screen: pipelineStatusMachine.color("screen"),
    interview: pipelineStatusMachine.color("interview"),
    offer: pipelineStatusMachine.color("offer"),
    hired: pipelineStatusMachine.color("hired"),
    rejected: pipelineStatusMachine.color("rejected"),
};

export function nextStatuses(current: RecruitmentApplicationStatusKey): readonly RecruitmentApplicationStatusKey[] {
    return pipelineStatusMachine.nextStatuses(current);
}

export function canMove(from: RecruitmentApplicationStatusKey, to: RecruitmentApplicationStatusKey): boolean {
    return pipelineStatusMachine.canMove(from, to);
}

export function pipelineLabel(key: RecruitmentApplicationStatusKey, getString: GetStringFn): string {
    return pipelineStatusMachine.label(key, getString);
}
