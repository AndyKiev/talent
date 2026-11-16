// src/components/developer/ad_check/AdCheckPage.tsx
import { Alert, Stack, Typography } from '@mui/material';
import { useMutation, useQuery } from '@tanstack/react-query';
import AppShell from '../../layout/AppShell';
import { PageContainer } from '../../layout/PageContainer';
import { PageBreadcrumbs } from '../../ui/PageBreadcrumbs';
import useString from '../../../hooks/useString';
import cfl from '../../../utils/helpers.ts';
import { AD_CHECK_AVAILABILITY_QK } from '../../../utils/queryKeys';
import {
    checkAdAccount,
    fetchAdCheckAvailability,
    type AdCheckReport,
    type AdCheckRequest,
} from './adCheckApi';
import { AdCheckForm } from './AdCheckForm';
import { AdCheckReportCard } from './AdCheckReportCard';

export function AdCheckPage() {
    const getString = useString();

    const availability = useQuery({
        queryKey: AD_CHECK_AVAILABILITY_QK,
        queryFn: fetchAdCheckAvailability,
    });

    const mutation = useMutation<AdCheckReport, Error, AdCheckRequest>({
        mutationFn: checkAdAccount,
    });

    // A machine on the dev bypass has no directory. That is a normal state, not
    // an error: say so up front and keep the form inert.
    const isLocal = availability.data?.available === false;
    const report = mutation.data;

    return (
        <AppShell>
            <PageContainer>
                <PageBreadcrumbs
                    items={[
                        { to: '/', label: cfl(getString('home') || 'Home') },
                        { to: '/developer', label: cfl(getString('devPanel') || 'Developer') },
                        { label: cfl(getString('adCheck') || 'Directory account check') },
                    ]}
                />

                <Typography variant="h5" fontWeight={700} sx={{ mb: 1 }}>
                    {cfl(getString('adCheck') || 'Directory account check')}
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                    {getString('adCheckDesc') ||
                        'Find out why an employee cannot log in: account state and password expiry.'}
                </Typography>

                <Stack spacing={3}>
                    {isLocal && (
                        <Alert severity="info">
                            {getString('adCheckLocalOnly') ||
                                'This check works only in the corporate environment.'}
                        </Alert>
                    )}

                    {availability.isError && (
                        <Alert severity="error">{availability.error.message}</Alert>
                    )}

                    <AdCheckForm
                        disabled={!availability.data?.available}
                        isPending={mutation.isPending}
                        onSubmit={(payload) => mutation.mutate(payload)}
                    />

                    {mutation.isError && <Alert severity="error">{mutation.error.message}</Alert>}

                    {report && !mutation.isPending && <AdCheckReportCard report={report} />}
                </Stack>
            </PageContainer>
        </AppShell>
    );
}
