import { useState } from "react";
import type { GetStringFn } from "../../../../types/getStringFn";
import { fetchTempoPngUrl, downloadTempoPdf, fetchTempoHtmlUrl } from "../../peopleReviewApi";
import type { ReviewSessionEmployee } from "../../peopleReviewApi";

interface Args {
    rid: number;
    rseDetail: ReviewSessionEmployee | undefined;
    getString: GetStringFn;
    onError: (message: string) => void;
}

export function useTempoAlbum({ rid, rseDetail, getString, onError }: Args) {
    const [pdfOpen, setPdfOpen] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);
    const [pdfLoading, setPdfLoading] = useState(false);
    const [pdfError, setPdfError] = useState<string | null>(null);
    const [busyLabel, setBusyLabel] = useState<string | null>(null);
    const [readyHtmlUrl, setReadyHtmlUrl] = useState<string | null>(null);

    const openTempoPdf = async () => {
        setPdfOpen(true);
        setPdfLoading(true);
        setPdfError(null);
        try {
            const url = await fetchTempoPngUrl(rid);
            setPdfUrl(url);
        } catch (err) {
            setPdfError((err as Error).message || getString("tempoPdfError"));
        } finally {
            setPdfLoading(false);
        }
    };

    const closeTempoPdf = () => {
        setPdfOpen(false);
        setPdfError(null);
        if (pdfUrl) {
            URL.revokeObjectURL(pdfUrl);
            setPdfUrl(null);
        }
    };

    const downloadTempo = async () => {
        const sanitize = (s: string) =>
            s
                .replace(/[/\\:*?"<>|]+/g, "")
                .replace(/\s+/g, "_")
                .trim();
        const parts = [
            rseDetail?.session_id != null ? `s${rseDetail.session_id}` : null,
            rseDetail?.session_name,
            rseDetail?.employee_code,
            rseDetail?.employee_name,
        ]
            .filter(Boolean)
            .map((p) => sanitize(String(p)));
        const fileName = `${parts.join("_") || `tempo_${rid}`}.pdf`;
        setBusyLabel(getString("tempoPdfBuilding"));
        try {
            await downloadTempoPdf(rid, fileName);
        } catch (err) {
            onError((err as Error).message);
        } finally {
            setBusyLabel(null);
        }
    };

    const openTempoHtmlView = async () => {
        setBusyLabel(getString("tempoPresentationBuilding"));
        try {
            const url = await fetchTempoHtmlUrl(rid);
            const win = window.open(url, "_blank");
            if (win) {
                setTimeout(() => URL.revokeObjectURL(url), 60_000);
            } else {
                setReadyHtmlUrl(url);
            }
        } catch (err) {
            onError((err as Error).message);
        } finally {
            setBusyLabel(null);
        }
    };

    const openReadyHtml = () => {
        if (!readyHtmlUrl) return;
        window.open(readyHtmlUrl, "_blank");
        const url = readyHtmlUrl;
        setTimeout(() => URL.revokeObjectURL(url), 60_000);
        setReadyHtmlUrl(null);
    };

    const dismissReadyHtml = () => {
        if (readyHtmlUrl) URL.revokeObjectURL(readyHtmlUrl);
        setReadyHtmlUrl(null);
    };

    return {
        pdfOpen,
        pdfUrl,
        pdfLoading,
        pdfError,
        busyLabel,
        openTempoPdf,
        closeTempoPdf,
        downloadTempo,
        openTempoHtmlView,
        readyHtmlUrl,
        openReadyHtml,
        dismissReadyHtml,
    };
}
