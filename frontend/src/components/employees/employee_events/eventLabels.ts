import type { GetStringFn } from "../../../types/getStringFn";
import cfl from "../../../utils/helpers.ts";

const codeToPascal = (code: string) =>
    code
        .toLowerCase()
        .split("_")
        .map((p) => p.charAt(0).toUpperCase() + p.slice(1))
        .join("");

export const eventTypeLabel = (getString: GetStringFn, code?: string | null) =>
    code ? cfl(getString(`eventType${codeToPascal(code)}`) || code) : "-";

export const directionTypeLabel = (getString: GetStringFn, code?: string | null) =>
    code ? cfl(getString(`directionType${codeToPascal(code)}`) || code) : "-";

export const employeeStatusLabel = (getString: GetStringFn, name?: string | null) =>
    name ? cfl(getString(name) || name) : "-";

const SOURCE_STATUSES_BY_EVENT_CODE: Record<string, string[]> = {
    TEMPORARY_LEAVE: ["working"],
    DISMISSAL: ["working"],
    RETURN: ["maternity", "coscription"],
};

export const isEventTypeAllowedForStatus = (code: string, statusName?: string | null) => {
    const sources = SOURCE_STATUSES_BY_EVENT_CODE[code];
    return !sources || (statusName != null && sources.includes(statusName));
};

export const TEMPORARY_LEAVE_STATUSES = ["maternity", "coscription"];

export const STATUS_AUTO_CODES = ["ACTIVATION", "RETURN", "DISMISSAL"];
