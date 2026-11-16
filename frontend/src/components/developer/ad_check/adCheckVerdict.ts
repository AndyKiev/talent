// src/components/developer/ad_check/adCheckVerdict.ts
//
// Why a directory account can (not) log in. Mirrors the backend `AdCheckVerdict`
// (backend/api_v1/ad_check/ad_check_schema.py) - keep both in sync.
import type { AlertColor } from '@mui/material';
import type { GetStringFn } from '../../../types/getStringFn';

export enum AdCheckVerdict {
    Unavailable = 'unavailable',
    NotFound = 'not_found',
    Disabled = 'disabled',
    Locked = 'locked',
    AccountExpired = 'account_expired',
    MustChangePassword = 'must_change_password',
    PasswordExpired = 'password_expired',
    EmployeeIdMissing = 'employee_id_missing',
    NoEmployeeRecord = 'no_employee_record',
    EmployeeInactive = 'employee_inactive',
    Ok = 'ok',
}

interface VerdictMeta {
    labelKey: string;
    fallback: string;
    severity: AlertColor;
}

const VERDICT_META: Record<AdCheckVerdict, VerdictMeta> = {
    [AdCheckVerdict.Unavailable]: {
        labelKey: 'adCheckLocalOnly',
        fallback: 'This check works only in the corporate environment.',
        severity: 'info',
    },
    [AdCheckVerdict.NotFound]: {
        labelKey: 'adCheckVerdictNotFound',
        fallback: 'No such account in the directory.',
        severity: 'error',
    },
    [AdCheckVerdict.Disabled]: {
        labelKey: 'adCheckVerdictDisabled',
        fallback: 'The account is disabled in the directory.',
        severity: 'error',
    },
    [AdCheckVerdict.Locked]: {
        labelKey: 'adCheckVerdictLocked',
        fallback: 'The account is locked out.',
        severity: 'error',
    },
    [AdCheckVerdict.AccountExpired]: {
        labelKey: 'adCheckVerdictAccountExpired',
        fallback: 'The account has expired.',
        severity: 'error',
    },
    [AdCheckVerdict.MustChangePassword]: {
        labelKey: 'adCheckVerdictMustChangePassword',
        fallback: 'The user must change the password before logging in.',
        severity: 'error',
    },
    [AdCheckVerdict.PasswordExpired]: {
        labelKey: 'adCheckVerdictPasswordExpired',
        fallback: 'The password has expired - the user must change it.',
        severity: 'error',
    },
    [AdCheckVerdict.EmployeeIdMissing]: {
        labelKey: 'adCheckVerdictEmployeeIdMissing',
        fallback: 'The directory entry has no employee code.',
        severity: 'error',
    },
    [AdCheckVerdict.NoEmployeeRecord]: {
        labelKey: 'adCheckVerdictNoEmployeeRecord',
        fallback: 'The account is fine, but there is no employee with this code.',
        severity: 'warning',
    },
    [AdCheckVerdict.EmployeeInactive]: {
        labelKey: 'adCheckVerdictEmployeeInactive',
        fallback: 'The login passes, but the employee is inactive - every page is refused.',
        severity: 'warning',
    },
    [AdCheckVerdict.Ok]: {
        labelKey: 'adCheckVerdictOk',
        fallback: 'Nothing blocks the login. If it still fails, the password is wrong.',
        severity: 'success',
    },
};

/** Translated one-line explanation of a verdict. */
export const adCheckVerdictLabel = (verdict: AdCheckVerdict, getString: GetStringFn): string => {
    const meta = VERDICT_META[verdict];
    return getString(meta.labelKey) || meta.fallback;
};

/** Alert severity for a verdict. */
export const adCheckVerdictSeverity = (verdict: AdCheckVerdict): AlertColor =>
    VERDICT_META[verdict].severity;
