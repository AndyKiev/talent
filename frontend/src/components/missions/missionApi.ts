import { axiosInstance } from "../../api/axiosInstance";
import type { MutationResponse } from "../../types/mutationResponse";
import { BASE_URL } from "../../utils/eNums";

const MISSIONS = `${BASE_URL}/employee_missions`;
const KPIS = `${BASE_URL}/employee_mission_kpis`;
const COMMENTS = `${BASE_URL}/employee_mission_comments`;
const DIMENSION_LINKS = `${BASE_URL}/employee_mission_dimension_links`;
const VISIONS = `${BASE_URL}/employee_development_visions`;
const REVIEW_DIMENSIONS = `${BASE_URL}/review_dimensions`;

export interface MissionKpi {
    id: number;
    mission_id: number;
    text: string;
    percent: number;
    sort_order: number;
    created_at: string;
}

export interface MissionComment {
    id: number;
    mission_id: number;
    author_employee_id: number;
    text: string;
    created_at: string;
    author_name: string | null;
}

export interface Mission {
    id: number;
    employee_id: number;
    text: string;
    start_date: string;
    end_date: string;
    duration_months: number;
    status_id: number;
    status_key: string;
    created_at: string;
    kpis: MissionKpi[];
    comments: MissionComment[];
    dimension_id: number | null;
    dimension_name: string | null;
    dimension_color: string | null;
    is_expired: boolean;
    is_accomplished: boolean;
    is_active: boolean;
    can_revert: boolean;
}

export interface MissionCreate {
    text: string;
    start_date: string;
    duration_months: number;
    kpis: { text: string }[];
    dimension_id?: number | null;
}

export interface MissionUpdate {
    text?: string;
    start_date?: string;
    duration_months?: number;
}

export interface MissionHistoryEntry {
    id: number;
    entity_kind: string;
    entity_id: number | null;
    action: string;
    changes: Record<string, { old: string | number | null; new: string | number | null }> | null;
    actor_name: string | null;
    changed_at: string;
    mission_id: number | null;
    mission_label: string | null;
}

export interface DevelopmentVision {
    id: number;
    employee_id: number;
    text: string;
    created_at: string;
    updated_at: string;
}

export interface MissionDimensionOption {
    id: number;
    name: string;
    color: string;
}

interface ReviewDimensionRow {
    id: number;
    name: string;
    color: string | null;
    sort_order: number | null;
    is_active: boolean;
}

const DEFAULT_DIMENSION_COLOR = "#1565C0";

export async function fetchMissions(employeeId: number): Promise<Mission[]> {
    const res = await axiosInstance.get<Mission[]>(`${MISSIONS}/employee/${employeeId}`);
    return res.data ?? [];
}

export async function createMission(employeeId: number, body: MissionCreate): Promise<MutationResponse<Mission>> {
    const res = await axiosInstance.post<MutationResponse<Mission>>(`${MISSIONS}/employee/${employeeId}`, body);
    return res.data;
}

export async function updateMission(missionId: number, body: MissionUpdate): Promise<MutationResponse<Mission>> {
    const res = await axiosInstance.patch<MutationResponse<Mission>>(`${MISSIONS}/${missionId}`, body);
    return res.data;
}

export async function deleteMission(missionId: number): Promise<{ detail: string }> {
    const res = await axiosInstance.delete<{ detail: string }>(`${MISSIONS}/${missionId}`);
    return res.data;
}

export async function fetchMissionHistory(missionId: number): Promise<MissionHistoryEntry[]> {
    const res = await axiosInstance.get<MissionHistoryEntry[]>(`${MISSIONS}/${missionId}/history`);
    return res.data ?? [];
}

export async function revertMissionProgress(missionId: number): Promise<MutationResponse<Mission>> {
    const res = await axiosInstance.post<MutationResponse<Mission>>(`${MISSIONS}/${missionId}/revert`);
    return res.data;
}

export async function fetchEmployeeMissionHistory(employeeId: number): Promise<MissionHistoryEntry[]> {
    const res = await axiosInstance.get<MissionHistoryEntry[]>(`${MISSIONS}/employee/${employeeId}/history`);
    return res.data ?? [];
}

export async function createKpi(missionId: number, body: { text: string }): Promise<MutationResponse<MissionKpi>> {
    const res = await axiosInstance.post<MutationResponse<MissionKpi>>(`${KPIS}/mission/${missionId}`, body);
    return res.data;
}

export async function updateKpi(
    kpiId: number,
    body: { text?: string; percent?: number },
): Promise<MutationResponse<MissionKpi>> {
    const res = await axiosInstance.patch<MutationResponse<MissionKpi>>(`${KPIS}/${kpiId}`, body);
    return res.data;
}

export async function deleteKpi(kpiId: number): Promise<{ detail: string }> {
    const res = await axiosInstance.delete<{ detail: string }>(`${KPIS}/${kpiId}`);
    return res.data;
}

export async function fetchMissionComments(missionId: number): Promise<MissionComment[]> {
    const res = await axiosInstance.get<MissionComment[]>(`${COMMENTS}/mission/${missionId}`);
    return res.data ?? [];
}

export async function createMissionComment(
    missionId: number,
    body: { text: string },
): Promise<MutationResponse<MissionComment>> {
    const res = await axiosInstance.post<MutationResponse<MissionComment>>(`${COMMENTS}/mission/${missionId}`, body);
    return res.data;
}

export async function updateMissionComment(
    commentId: number,
    body: { text: string },
): Promise<MutationResponse<MissionComment>> {
    const res = await axiosInstance.patch<MutationResponse<MissionComment>>(`${COMMENTS}/${commentId}`, body);
    return res.data;
}

export async function deleteMissionComment(commentId: number): Promise<{ detail: string }> {
    const res = await axiosInstance.delete<{ detail: string }>(`${COMMENTS}/${commentId}`);
    return res.data;
}

export async function setMissionDimension(missionId: number, dimensionId: number): Promise<MutationResponse<unknown>> {
    const res = await axiosInstance.put<MutationResponse<unknown>>(`${DIMENSION_LINKS}/mission/${missionId}`, {
        dimension_id: dimensionId,
    });
    return res.data;
}

export async function clearMissionDimension(missionId: number): Promise<{ detail: string }> {
    const res = await axiosInstance.delete<{ detail: string }>(`${DIMENSION_LINKS}/mission/${missionId}`);
    return res.data;
}

export async function fetchDevelopmentVision(employeeId: number): Promise<DevelopmentVision | null> {
    const res = await axiosInstance.get<DevelopmentVision | null>(`${VISIONS}/employee/${employeeId}`);
    return res.data ?? null;
}

export async function saveDevelopmentVision(
    employeeId: number,
    text: string,
): Promise<MutationResponse<DevelopmentVision>> {
    const res = await axiosInstance.put<MutationResponse<DevelopmentVision>>(`${VISIONS}/employee/${employeeId}`, {
        text,
    });
    return res.data;
}

export async function fetchMissionDimensionOptions(): Promise<MissionDimensionOption[]> {
    const res = await axiosInstance.get<ReviewDimensionRow[]>(REVIEW_DIMENSIONS);
    return (res.data ?? [])
        .filter((d) => d.is_active)
        .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
        .map((d) => ({
            id: d.id,
            name: d.name,
            color: d.color || DEFAULT_DIMENSION_COLOR,
        }));
}
