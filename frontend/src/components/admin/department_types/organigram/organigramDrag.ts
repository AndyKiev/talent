import type { DepartmentType } from "../departmentTypeApi";
import type { ParentalLink } from "../departmentTypeParentalLinkApi";
import type { DepartmentTypeJobLink } from "../departmentTypeJobLinkApi";
import type { Job } from "../../jobs/jobApi";
import type { DeptTypeGraph } from "./buildDeptTypeGraph";
import type { OrganigramMode } from "./organigramMode";
import type { GetStringFn } from "../../../../types/getStringFn";

export interface DragSource {
    type: DepartmentType;
    link: ParentalLink | null;
}

export type DropAction = "move" | "add";

export type JobDropTarget = Pick<DepartmentType, "id" | "name">;

export interface HoverTarget {
    key: string;
    type: JobDropTarget;
    action: DropAction;
}

export interface JobDragSource {
    job: Job;
    link: DepartmentTypeJobLink | null;
}

export const dropActionFor = (src: { link: unknown | null }, ctrl: boolean): DropAction =>
    src.link == null || ctrl ? "add" : "move";

export interface JobCtx {
    linksByType: Map<number, DepartmentTypeJobLink[]>;
    jobById: Map<number, Job>;
    allPairs: Set<string>;
    openKeys: Set<string>;
    onToggleBox: (nodeKey: string) => void;
    dragging: JobDragSource | null;
    hover: HoverTarget | null;
    highlightJobId: number | null;
    onDragStart: (src: JobDragSource) => void;
    onDragEnd: () => void;
    onHover: (target: HoverTarget | null) => void;
    onDrop: (target: JobDropTarget, action: DropAction) => void;
}

export interface OrgCtx {
    getString: GetStringFn;
    graph: DeptTypeGraph;
    mode: OrganigramMode;
    dragMode: boolean;
    dragging: DragSource | null;
    hover: HoverTarget | null;
    highlightKey: string | null;
    onFocus: (nodeKey: string) => void;
    onDragStart: (src: DragSource) => void;
    onDragEnd: () => void;
    onHover: (target: HoverTarget | null) => void;
    onDrop: (target: DepartmentType, action: DropAction) => void;
    jobs: JobCtx;
}

export const canLinkJob = (jobs: JobCtx, jobId: number, typeId: number): boolean =>
    !jobs.allPairs.has(`${typeId}:${jobId}`);

export function beginDrag(e: React.DragEvent, label: string) {
    e.dataTransfer.effectAllowed = "copyMove";
    e.dataTransfer.setData("text/plain", label);
}

export const startDrag = (e: React.DragEvent, src: DragSource, onDragStart: (src: DragSource) => void) => {
    beginDrag(e, src.type.name);
    onDragStart(src);
};

export const startJobDrag = (e: React.DragEvent, src: JobDragSource, onDragStart: (src: JobDragSource) => void) => {
    beginDrag(e, src.job.name);
    onDragStart(src);
};
