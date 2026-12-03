import type { GetStringFn } from "../../../../types/getStringFn";

export enum OrganigramMode {
    VIEW = "view",
    TYPES = "types",
    JOBS = "jobs",
}

export const MODE_COLOR: Record<OrganigramMode, "inherit" | "info" | "success"> = {
    [OrganigramMode.VIEW]: "inherit",
    [OrganigramMode.TYPES]: "info",
    [OrganigramMode.JOBS]: "success",
};

const LABEL_KEY: Record<OrganigramMode, string> = {
    [OrganigramMode.VIEW]: "deptTypeOrgModeView",
    [OrganigramMode.TYPES]: "deptTypeOrgModeTypes",
    [OrganigramMode.JOBS]: "deptTypeOrgModeJobs",
};

export const organigramModeLabel = (mode: OrganigramMode, getString: GetStringFn): string => getString(LABEL_KEY[mode]);
