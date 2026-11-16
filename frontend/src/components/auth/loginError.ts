// src/components/auth/loginError.ts
//
// Why a login attempt failed, as a domain enum with ONE label helper. The login
// page renders before the DB translations load and the user's language is not
// known to the backend yet, so the backend answers in English: the page must
// classify the failure itself and show its own pre-auth string (strings/str.ts).
import { isAxiosError } from 'axios';
import type { GetStringFn } from '../../types/getStringFn';

export enum LoginErrorKind {
    /** No response at all: timeout, backend down, network. */
    ServerUnavailable = 'server_unavailable',
    /** The directory rejected the code + password (wrong or expired password). */
    InvalidCredentials = 'invalid_credentials',
    /** Password accepted, but there is no employee with this code. */
    EmployeeNotFound = 'employee_not_found',
    Unknown = 'unknown',
}

// The two 401 texts of POST /jwt/login - both arrive as HTTP 401, so the detail
// text is the only thing telling them apart. Sources:
//   backend/config/exception_descriptions.py (not_unauthorized)
//   backend/auth/jwt_auth.py (auth_user_issue_jwt)
// An unrecognised text degrades to the generic message, never to English.
const DETAIL_INVALID_CREDENTIALS = 'Re-authentication required';
const DETAIL_EMPLOYEE_NOT_FOUND_PREFIX = 'Employee record not found';

const LABELS: Record<LoginErrorKind, { key: string; fallback: string }> = {
    [LoginErrorKind.ServerUnavailable]: {
        key: 'loginServerUnavailable',
        fallback: 'The server is not responding. Please try again later.',
    },
    [LoginErrorKind.InvalidCredentials]: {
        key: 'loginInvalidCredentials',
        fallback: 'Wrong user code or password. The password may also have expired.',
    },
    [LoginErrorKind.EmployeeNotFound]: {
        key: 'loginEmployeeNotFound',
        fallback: 'No employee with this code. Contact an administrator.',
    },
    [LoginErrorKind.Unknown]: {
        key: 'loginFailed',
        fallback: 'Login failed. Please try again.',
    },
};

export const classifyLoginError = (err: unknown): LoginErrorKind => {
    // The axios interceptor turns a response with a `detail` into a plain Error;
    // an AxiosError that survives without a response means nothing answered.
    if (isAxiosError(err) && !err.response) return LoginErrorKind.ServerUnavailable;
    if (err instanceof Error) {
        if (err.message === DETAIL_INVALID_CREDENTIALS) return LoginErrorKind.InvalidCredentials;
        if (err.message.startsWith(DETAIL_EMPLOYEE_NOT_FOUND_PREFIX)) {
            return LoginErrorKind.EmployeeNotFound;
        }
    }
    return LoginErrorKind.Unknown;
};

/** Translated message for a failed login. */
export const loginErrorLabel = (err: unknown, getString: GetStringFn): string => {
    const { key, fallback } = LABELS[classifyLoginError(err)];
    return getString(key) || fallback;
};
