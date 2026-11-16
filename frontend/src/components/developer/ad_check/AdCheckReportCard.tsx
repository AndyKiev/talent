// src/components/developer/ad_check/AdCheckReportCard.tsx
import { Alert, Paper, Stack, Table, TableBody, TableCell, TableRow, Typography } from '@mui/material';
import dayjs from 'dayjs';
import useString from '../../../hooks/useString';
import cfl from '../../../utils/helpers.ts';
import type { GetStringFn } from '../../../types/getStringFn';
import type { AdCheckReport } from './adCheckApi';
import { adCheckVerdictLabel, adCheckVerdictSeverity } from './adCheckVerdict';

const DATE_TIME_FORMAT = 'DD.MM.YYYY HH:mm';
const EMPTY = '—';

interface Row {
    labelKey: string;
    fallback: string;
    value: string;
}

const formatDateTime = (iso: string | null): string =>
    iso ? dayjs(iso).format(DATE_TIME_FORMAT) : EMPTY;

const formatBool = (value: boolean | null, getString: GetStringFn): string => {
    if (value === null) return EMPTY;
    return value ? getString('yes') || 'Yes' : getString('no') || 'No';
};

const directoryRows = (report: AdCheckReport, getString: GetStringFn): Row[] => [
    { labelKey: 'adCheckDn', fallback: 'Directory entry', value: report.dn ?? EMPTY },
    { labelKey: 'adCheckLogin', fallback: 'Login', value: report.sam_account_name ?? EMPTY },
    { labelKey: 'adCheckUpn', fallback: 'Principal name', value: report.user_principal_name ?? EMPTY },
    { labelKey: 'adCheckEmployeeId', fallback: 'Employee code in directory', value: report.employee_id ?? EMPTY },
    { labelKey: 'adCheckEnabled', fallback: 'Account enabled', value: formatBool(report.enabled, getString) },
    { labelKey: 'adCheckLocked', fallback: 'Locked out', value: formatBool(report.locked, getString) },
    {
        labelKey: 'adCheckAccountExpires',
        fallback: 'Account expires',
        value: report.account_expires_at
            ? formatDateTime(report.account_expires_at)
            : getString('adCheckNever') || 'Never',
    },
    {
        labelKey: 'adCheckPasswordLastSet',
        fallback: 'Password set',
        value: formatDateTime(report.password_last_set),
    },
    {
        labelKey: 'adCheckPasswordExpires',
        fallback: 'Password expires',
        value: report.password_never_expires
            ? getString('adCheckNever') || 'Never'
            : formatDateTime(report.password_expires_at),
    },
    {
        labelKey: 'adCheckPasswordExpired',
        fallback: 'Password expired',
        value: formatBool(report.password_expired, getString),
    },
    {
        labelKey: 'adCheckMustChangePassword',
        fallback: 'Must change password',
        value: formatBool(report.must_change_password, getString),
    },
    {
        labelKey: 'adCheckBadPasswordTime',
        fallback: 'Last wrong password',
        value: formatDateTime(report.bad_password_time),
    },
    {
        labelKey: 'adCheckBadPasswordCount',
        fallback: 'Wrong password count',
        value: report.bad_password_count === null ? EMPTY : String(report.bad_password_count),
    },
    { labelKey: 'adCheckLastLogon', fallback: 'Last logon', value: formatDateTime(report.last_logon) },
];

const talentRows = (report: AdCheckReport, getString: GetStringFn): Row[] => [
    {
        labelKey: 'adCheckEmployeeExists',
        fallback: 'Employee record exists',
        value: formatBool(report.employee_exists, getString),
    },
    {
        labelKey: 'adCheckEmployeeActive',
        fallback: 'Employee is active',
        value: formatBool(report.employee_is_active, getString),
    },
    // Quoted so a stray space or a look-alike letter is visible.
    ...(report.similar_employee_codes.length > 0
        ? [
              {
                  labelKey: 'adCheckSimilarCodes',
                  fallback: 'Similar codes in employees',
                  value: report.similar_employee_codes.map((code) => `"${code}"`).join(', '),
              },
          ]
        : []),
];

function ReportSection({ title, rows }: { title: string; rows: Row[] }) {
    const getString = useString();
    return (
        <div>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
                {title}
            </Typography>
            <Paper variant="outlined">
                <Table size="small">
                    <TableBody>
                        {rows.map((row) => (
                            <TableRow key={row.labelKey}>
                                <TableCell sx={{ width: '40%', color: 'text.secondary' }}>
                                    {cfl(getString(row.labelKey) || row.fallback)}
                                </TableCell>
                                <TableCell sx={{ wordBreak: 'break-word' }}>{row.value}</TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            </Paper>
        </div>
    );
}

export function AdCheckReportCard({ report }: { report: AdCheckReport }) {
    const getString = useString();

    return (
        <Stack spacing={3}>
            <Alert severity={adCheckVerdictSeverity(report.verdict)}>
                <strong>{report.code}</strong>
                {': '}
                {adCheckVerdictLabel(report.verdict, getString)}
            </Alert>

            {report.found && (
                <ReportSection
                    title={cfl(getString('adCheckDirectorySection') || 'Directory account')}
                    rows={directoryRows(report, getString)}
                />
            )}

            {report.available && (
                <ReportSection
                    title={cfl(getString('adCheckTalentSection') || 'Employee record')}
                    rows={talentRows(report, getString)}
                />
            )}
        </Stack>
    );
}
