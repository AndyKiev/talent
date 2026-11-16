// src/routes/developer/ad_check/index.tsx
import { createFileRoute } from '@tanstack/react-router';
import { AdCheckPage } from '../../../components/developer/ad_check/AdCheckPage';

export const Route = createFileRoute('/developer/ad_check/')({
    component: AdCheckPage,
});
