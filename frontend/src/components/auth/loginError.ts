import { isAxiosError } from "axios";
import type { GetStringFn } from "../../types/getStringFn";

export enum LoginErrorKind {
    ServerUnavailable = "server_unavailable",
    InvalidCredentials = "invalid_credentials",
    EmployeeNotFound = "employee_not_found",
    Unknown = "unknown",
}

const DETAIL_INVALID_CREDENTIALS = "Re-authentication required";
const DETAIL_EMPLOYEE_NOT_FOUND_PREFIX = "Employee record not found";

const LABELS: Record<LoginErrorKind, { key: string; fallback: string }> = {
    [LoginErrorKind.ServerUnavailable]: {
        key: "loginServerUnavailable",
        fallback: "The server is not responding. Please try again later.",
    },
    [LoginErrorKind.InvalidCredentials]: {
        key: "loginInvalidCredentials",
        fallback: "Wrong user code or password. The password may also have expired.",
    },
    [LoginErrorKind.EmployeeNotFound]: {
        key: "loginEmployeeNotFound",
        fallback: "No employee with this code. Contact an administrator.",
    },
    [LoginErrorKind.Unknown]: {
        key: "loginFailed",
        fallback: "Login failed. Please try again.",
    },
};

export const classifyLoginError = (err: unknown): LoginErrorKind => {
    if (isAxiosError(err) && !err.response) return LoginErrorKind.ServerUnavailable;
    if (err instanceof Error) {
        if (err.message === DETAIL_INVALID_CREDENTIALS) return LoginErrorKind.InvalidCredentials;
        if (err.message.startsWith(DETAIL_EMPLOYEE_NOT_FOUND_PREFIX)) {
            return LoginErrorKind.EmployeeNotFound;
        }
    }
    return LoginErrorKind.Unknown;
};

export const loginErrorLabel = (err: unknown, getString: GetStringFn): string => {
    const { key, fallback } = LABELS[classifyLoginError(err)];
    return getString(key) || fallback;
};
