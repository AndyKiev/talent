// src/components/developer/ad_check/AdCheckForm.tsx
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod/v4';
import { Box, Button, CircularProgress } from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import useString from '../../../hooks/useString';
import cfl from '../../../utils/helpers.ts';
import { FormTextField } from '../../ui/FormTextField';
import type { AdCheckRequest } from './adCheckApi';

// Zod messages are translation KEYS, resolved by FormTextField at render.
const schema = z.object({
    code: z
        .string()
        .trim()
        .min(1, 'adCheckCodeRequired')
        .max(64, 'adCheckCodeInvalid')
        .regex(/^[A-Za-z0-9._-]+$/, 'adCheckCodeInvalid'),
    password: z.string().min(1, 'adCheckPasswordRequired').max(256, 'adCheckPasswordRequired'),
});

type FormData = z.infer<typeof schema>;

interface Props {
    /** False when the machine has no directory: the form stays visible but inert. */
    disabled: boolean;
    isPending: boolean;
    onSubmit: (payload: AdCheckRequest) => void;
}

export function AdCheckForm({ disabled, isPending, onSubmit }: Props) {
    const getString = useString();

    const {
        register,
        handleSubmit,
        formState: { errors },
    } = useForm<FormData>({
        resolver: zodResolver(schema),
        defaultValues: { code: '', password: '' },
    });

    const submit = (data: FormData) => {
        onSubmit({ code: data.code.toUpperCase(), password: data.password });
    };

    return (
        <Box
            component="form"
            noValidate
            onSubmit={handleSubmit(submit)}
            sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 420 }}
        >
            <FormTextField
                label={cfl(getString('adCheckCode') || 'Employee code to check')}
                getString={getString}
                maxLength={64}
                disabled={disabled}
                autoComplete="off"
                fieldError={errors.code}
                {...register('code')}
            />
            <FormTextField
                label={cfl(getString('adCheckPassword') || 'Your own password')}
                getString={getString}
                type="password"
                maxLength={256}
                disabled={disabled}
                autoComplete="current-password"
                fieldError={errors.password}
                hint={
                    getString('adCheckPasswordHint') ||
                    'Used once to read the directory under your login. It is not stored.'
                }
                {...register('password')}
            />
            <Box>
                <Button
                    type="submit"
                    variant="contained"
                    disabled={disabled || isPending}
                    startIcon={
                        isPending ? <CircularProgress size={18} color="inherit" /> : <SearchIcon />
                    }
                >
                    {isPending
                        ? getString('adCheckRunning') || 'Checking...'
                        : getString('adCheckRun') || 'Check'}
                </Button>
            </Box>
        </Box>
    );
}
