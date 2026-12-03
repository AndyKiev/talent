import dayjs from "dayjs";
import { DATE_FORMAT } from "../../utils/eNums";

export function isMissionExpired(endDate: string): boolean {
    return dayjs(endDate).isBefore(dayjs(), "day");
}

export function formatMissionDate(iso: string | null | undefined): string {
    return iso ? dayjs(iso).format(DATE_FORMAT) : "-";
}

export function previewEndDate(startDate: string | null, durationMonths: number): string {
    if (!startDate || !durationMonths) return "-";
    return dayjs(startDate).add(durationMonths, "month").format(DATE_FORMAT);
}

export function formatMissionPeriod(startDate: string, endDate: string): string {
    return `${formatMissionDate(startDate)} - ${formatMissionDate(endDate)}`;
}

export function missionProgress(kpis: { percent: number }[]): number {
    if (!kpis.length) return 0;
    return Math.round(kpis.reduce((sum, k) => sum + k.percent, 0) / kpis.length);
}

export function monthsBetween(startDate: string, endDate: string): number {
    if (!startDate || !endDate) return 0;
    const start = dayjs(startDate);
    let months = dayjs(endDate).diff(start, "month");
    if (months > 0 && start.add(months, "month").isAfter(dayjs(endDate))) months -= 1;
    return Math.max(0, months);
}
