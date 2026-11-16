// src/components/auth/registerError.ts
//
// Why a self-registration attempt failed. Same reason as loginError.ts: the page
// is pre-auth, the backend answers in English, so the page classifies the
// failure and shows its own pre-auth string (strings/str.ts).
import { isAxiosError } from 'axios';
import type { GetStringFn } from '../../types/getStringFn';

export enum RegisterErrorKind {
    /** No response at all: timeout, backend down, network. */
    ServerUnavailable = 'server_unavailable',
    Disabled = 'disabled',
    InvalidCode = 'invalid_code',
    NameRequired = 'name_required',
    EmailDomainNotAllowed = 'email_domain_not_allowed',
    CodeExists = 'code_exists',
    Unknown = 'unknown',
}

// Detail texts of POST /jwt/register (backend/auth/jwt_auth.py, register_employee),
// matched by prefix because some carry a variable tail. An unrecognised text
// degrades to the generic message, never to English.
const DETAIL_PREFIXES: [string, RegisterErrorKind][] = [
    ['Self-registration is disabled', RegisterErrorKind.Disabled],
    ['Employee code must start with UKR', RegisterErrorKind.InvalidCode],
    ['Name is required', RegisterErrorKind.NameRequired],
    ['Email must belong to an allowed domain', RegisterErrorKind.EmailDomainNotAllowed],
    ['An employee with this code already exists', RegisterErrorKind.CodeExists],
];

const LABELS: Record<RegisterErrorKind, { key: string; fallback: string }> = {
    [RegisterErrorKind.ServerUnavailable]: {
        key: 'loginServerUnavailable',
        fallback: 'The server is not responding. Please try again later.',
    },
    [RegisterErrorKind.Disabled]: {
        key: 'registerDisabled',
        fallback: 'Self-registration is disabled.',
    },
    [RegisterErrorKind.InvalidCode]: {
        key: 'invalidEmployeeCode',
        fallback: 'Code must start with UKR followed by 1-7 letters/digits (e.g. UKR7101004).',
    },
    [RegisterErrorKind.NameRequired]: {
        key: 'registerNameRequired',
        fallback: 'Please enter your full name.',
    },
    [RegisterErrorKind.EmailDomainNotAllowed]: {
        key: 'registerEmailDomainNotAllowed',
        fallback: 'The email must belong to an allowed domain.',
    },
    [RegisterErrorKind.CodeExists]: {
        key: 'registerCodeExists',
        fallback: 'An employee with this code already exists. Try to log in.',
    },
    [RegisterErrorKind.Unknown]: {
        key: 'registerFailed',
        fallback: 'Registration failed. Please try again.',
    },
};

export const classifyRegisterError = (err: unknown): RegisterErrorKind => {
    // The axios interceptor turns a response with a `detail` into a plain Error;
    // an AxiosError that survives without a response means nothing answered.
    if (isAxiosError(err) && !err.response) return RegisterErrorKind.ServerUnavailable;
    if (err instanceof Error) {
        const match = DETAIL_PREFIXES.find(([prefix]) => err.message.startsWith(prefix));
        if (match) return match[1];
    }
    return RegisterErrorKind.Unknown;
};

/** Translated message for a failed registration. */
export const registerErrorLabel = (err: unknown, getString: GetStringFn): string => {
    const { key, fallback } = LABELS[classifyRegisterError(err)];
    return getString(key) || fallback;
};
