import type { GetStringFn } from "../../../../types/getStringFn";

export enum DeptOrganigramMode {
    VIEW = "view",
    STRUCTURE = "structure",
    JOBS = "jobs",
}

export const DEPT_MODE_COLOR: Record<DeptOrganigramMode, "inherit" | "info" | "success"> = {
    [DeptOrganigramMode.VIEW]: "inherit",
    [DeptOrganigramMode.STRUCTURE]: "info",
    [DeptOrganigramMode.JOBS]: "success",
};

const LABEL_KEY: Record<DeptOrganigramMode, string> = {
    [DeptOrganigramMode.VIEW]: "deptTypeOrgModeView",
    [DeptOrganigramMode.STRUCTURE]: "deptOrgModeStructure",
    [DeptOrganigramMode.JOBS]: "deptTypeOrgModeJobs",
};

export const deptOrganigramModeLabel = (mode: DeptOrganigramMode, getString: GetStringFn): string =>
    getString(LABEL_KEY[mode]);
