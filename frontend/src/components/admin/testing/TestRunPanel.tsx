import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
    Alert,
    Autocomplete,
    Box,
    Button,
    Chip,
    Collapse,
    LinearProgress,
    Paper,
    Stack,
    TextField,
    Typography,
} from "@mui/material";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import StopIcon from "@mui/icons-material/Stop";
import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import DownloadIcon from "@mui/icons-material/Download";
import useString from "../../../hooks/useString";
import { TESTING_COVERAGE_QK, TESTING_RUNS_QK } from "../../../utils/queryKeys";
import { fetchTestRun, fetchTestRunReport, fetchTestRuns, startTestRun, stopTestRun } from "./testingApi";
import type { CleanlinessState, RunStatus } from "./testingApi";

const ALL_SUITES = "backend/tests/api";
const POLL_MS = 1500;
const IDLE_WARN_SECONDS = 120;

const CLEANLINESS_COLOR: Record<CleanlinessState, "success" | "error" | "default"> = {
    clean: "success",
    dirty: "error",
    off: "default",
    unknown: "default",
};

const CLEANLINESS_LABEL_KEY: Record<CleanlinessState, string> = {
    clean: "testRunClean",
    dirty: "testRunDirty",
    off: "testRunCleanOff",
    unknown: "testRunCleanUnknown",
};

const STATE_LABEL_KEY: Record<RunStatus["state"], string> = {
    running: "testRunRunning",
    done: "testRunDone",
    stopped: "testRunStopped",
    timed_out: "testRunTimedOut",
};

function errorDetail(error: unknown): string {
    const resp = (error as { response?: { data?: { detail?: string } } }).response;
    return resp?.data?.detail ?? (error as Error).message;
}

function copyText(text: string): Promise<void> {
    if (navigator.clipboard && window.isSecureContext) {
        return navigator.clipboard.writeText(text);
    }
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const copied = document.execCommand("copy");
    document.body.removeChild(area);
    return copied ? Promise.resolve() : Promise.reject(new Error("copy failed"));
}

function downloadText(text: string, fileName: string): void {
    const url = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    link.click();
    URL.revokeObjectURL(url);
}

function reportFileName(run: RunStatus): string {
    const stamp = new Date(run.started_at * 1000).toISOString().slice(0, 16).replace(/[-:T]/g, "");
    const suite = run.path.split("/").pop()?.replace(".py", "") ?? "run";
    return `test_run_${stamp}_${suite}.md`;
}

function formatSeconds(total: number): string {
    const seconds = Math.round(total);
    const minutes = Math.floor(seconds / 60);
    return minutes > 0 ? `${minutes}m ${seconds % 60}s` : `${seconds}s`;
}

function suiteLabel(path: string): string {
    return path === ALL_SUITES ? path : path.replace(`${ALL_SUITES}/`, "");
}

interface TestRunPanelProps {
    suites: string[];
    selected: string;
    onSelect: (path: string) => void;
    passwordLogin: boolean;
}

export function TestRunPanel({ suites, selected, onSelect, passwordLogin }: TestRunPanelProps) {
    const getString = useString();
    const queryClient = useQueryClient();
    const [runId, setRunId] = useState<string | null>(null);
    const [showOutput, setShowOutput] = useState(false);
    const [copied, setCopied] = useState(false);

    const runsQuery = useQuery({ queryKey: TESTING_RUNS_QK, queryFn: fetchTestRuns });

    const activeRunId = runId ?? runsQuery.data?.[0]?.run_id ?? null;

    const runQuery = useQuery({
        queryKey: [...TESTING_RUNS_QK, activeRunId],
        queryFn: () => fetchTestRun(activeRunId as string),
        enabled: activeRunId !== null,
        refetchInterval: (query) => (query.state.data?.state === "running" ? POLL_MS : false),
    });
    const run = runQuery.data;
    const running = run?.state === "running";

    useEffect(() => {
        if (run && !running) {
            void queryClient.invalidateQueries({ queryKey: TESTING_COVERAGE_QK });
            void queryClient.invalidateQueries({ queryKey: TESTING_RUNS_QK, exact: true });
        }
    }, [run, running, queryClient]);

    const startMutation = useMutation({
        mutationFn: (path: string) => startTestRun(path),
        onSuccess: (started) => {
            setRunId(started.run_id);
            queryClient.setQueryData([...TESTING_RUNS_QK, started.run_id], started);
        },
    });

    const stopMutation = useMutation({
        mutationFn: (id: string) => stopTestRun(id),
        onSuccess: (stopped) => queryClient.setQueryData([...TESTING_RUNS_QK, stopped.run_id], stopped),
    });

    const reportMutation = useMutation({
        mutationFn: async ({ target, mode }: { target: RunStatus; mode: "copy" | "download" }) => {
            const report = await fetchTestRunReport(target.run_id);
            if (mode === "copy") {
                await copyText(report);
                setCopied(true);
                window.setTimeout(() => setCopied(false), 2000);
            } else {
                downloadText(report, reportFileName(target));
            }
        },
    });

    const failure = startMutation.error ?? stopMutation.error ?? reportMutation.error ?? runQuery.error;
    const idle = running && (run?.idle_seconds ?? 0) > IDLE_WARN_SECONDS;

    return (
        <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
            <Stack direction="row" alignItems="center" spacing={1.5} sx={{ flexWrap: "wrap", rowGap: 1.5 }}>
                <Typography variant="subtitle2" color="text.secondary">
                    {getString("testRunTitle")}
                </Typography>
                <Autocomplete<string, false, true, false>
                    size="small"
                    sx={{ minWidth: 340, flex: 1 }}
                    options={suites}
                    value={selected}
                    disableClearable
                    onChange={(_e, value) => onSelect(value)}
                    getOptionLabel={(option) =>
                        option === ALL_SUITES ? getString("testRunAllSuites") : suiteLabel(option)
                    }
                    renderInput={(params) => (
                        <TextField {...params} label={getString("testRunSuite")} variant="outlined" />
                    )}
                />
                <Button
                    variant="contained"
                    startIcon={<PlayArrowIcon />}
                    disabled={running || startMutation.isPending}
                    onClick={() => startMutation.mutate(selected)}
                >
                    {getString("testRunStart")}
                </Button>
                {running && run ? (
                    <Button
                        variant="outlined"
                        color="error"
                        startIcon={<StopIcon />}
                        disabled={stopMutation.isPending}
                        onClick={() => stopMutation.mutate(run.run_id)}
                    >
                        {getString("testRunStop")}
                    </Button>
                ) : null}
            </Stack>
            {!passwordLogin ? (
                <Typography variant="caption" color="text.disabled" sx={{ display: "block", mt: 1 }}>
                    {getString("testRunNoPasswordLogin")}
                </Typography>
            ) : null}

            {failure ? (
                <Alert severity="error" sx={{ mt: 1.5 }}>
                    {errorDetail(failure)}
                </Alert>
            ) : null}

            {run ? (
                <Box sx={{ mt: 2 }}>
                    <Stack direction="row" alignItems="center" spacing={1} sx={{ flexWrap: "wrap", rowGap: 1, mb: 1 }}>
                        <Chip
                            size="small"
                            color={running ? "info" : run.failed > 0 || run.exit_code !== 0 ? "error" : "success"}
                            label={getString(STATE_LABEL_KEY[run.state])}
                        />
                        <Typography variant="body2" sx={{ fontFamily: "monospace" }}>
                            {suiteLabel(run.path)}
                        </Typography>
                        <Typography variant="caption" color="text.disabled">
                            {getString("testRunStartedBy", {
                                user: run.started_by,
                                date: new Date(run.started_at * 1000).toLocaleString(),
                            })}
                        </Typography>
                    </Stack>
                    <LinearProgress
                        variant={run.total > 0 || !running ? "determinate" : "indeterminate"}
                        value={running ? run.percent : 100}
                        color={run.failed > 0 ? "error" : "primary"}
                        sx={{ height: 8, borderRadius: 1, mb: 1 }}
                    />
                    <Stack direction="row" spacing={1} sx={{ flexWrap: "wrap", rowGap: 1, mb: 1 }}>
                        <Chip size="small" label={`${run.done}/${run.total || "?"}`} />
                        <Chip
                            size="small"
                            color="success"
                            variant="outlined"
                            label={`${getString("testRunPassed")} ${run.passed}`}
                        />
                        <Chip
                            size="small"
                            color={run.failed > 0 ? "error" : "default"}
                            variant={run.failed > 0 ? "filled" : "outlined"}
                            label={`${getString("testRunFailed")} ${run.failed}`}
                        />
                        <Chip size="small" variant="outlined" label={`${getString("testRunSkipped")} ${run.skipped}`} />
                        <Chip
                            size="small"
                            color={run.xfailed > 0 ? "warning" : "default"}
                            variant="outlined"
                            label={`${getString("testRunXfailed")} ${run.xfailed}`}
                        />
                        {run.xpassed > 0 ? (
                            <Chip
                                size="small"
                                color="warning"
                                label={`${getString("testRunXpassed")} ${run.xpassed}`}
                            />
                        ) : null}
                        <Chip
                            size="small"
                            color={CLEANLINESS_COLOR[run.cleanliness_state]}
                            variant={run.cleanliness_state === "dirty" ? "filled" : "outlined"}
                            label={getString(CLEANLINESS_LABEL_KEY[run.cleanliness_state])}
                        />
                        {run.teardown_issues.length > 0 ? (
                            <Chip
                                size="small"
                                color="error"
                                label={`${getString("testRunTeardownIssues")} ${run.teardown_issues.length}`}
                            />
                        ) : null}
                    </Stack>
                    <Typography
                        variant="caption"
                        color={idle ? "warning.main" : "text.secondary"}
                        sx={{ display: "block" }}
                    >
                        {getString("testRunElapsed", { time: formatSeconds(run.elapsed_seconds) })}
                        {running && run.eta_seconds !== null
                            ? ` | ${getString("testRunEta", { time: formatSeconds(run.eta_seconds) })}`
                            : ""}
                        {running && run.current ? ` | ${run.current}` : ""}
                        {idle ? ` | ${getString("testRunIdle", { time: formatSeconds(run.idle_seconds) })}` : ""}
                    </Typography>
                    {run.teardown_issues.length > 0 ? (
                        <Alert severity="warning" sx={{ mt: 1 }}>
                            {getString("testRunTeardownHint")}
                            <Box component="pre" sx={{ m: 0, mt: 0.5, fontSize: "0.75rem", whiteSpace: "pre-wrap" }}>
                                {run.teardown_issues.join("\n")}
                            </Box>
                        </Alert>
                    ) : null}
                    {run.cleanliness.length > 0 ? (
                        <Box
                            component="pre"
                            sx={{ mt: 1, mb: 0, fontSize: "0.75rem", whiteSpace: "pre-wrap", color: "text.secondary" }}
                        >
                            {run.cleanliness.join("\n")}
                        </Box>
                    ) : null}
                    <Stack direction="row" spacing={1} sx={{ mt: 1, flexWrap: "wrap", rowGap: 1 }}>
                        <Button size="small" onClick={() => setShowOutput((value) => !value)}>
                            {getString(showOutput ? "testRunHideOutput" : "testRunShowOutput")}
                        </Button>
                        <Button
                            size="small"
                            startIcon={<ContentCopyIcon fontSize="small" />}
                            disabled={reportMutation.isPending}
                            onClick={() => reportMutation.mutate({ target: run, mode: "copy" })}
                        >
                            {getString(copied ? "testRunReportCopied" : "testRunCopyReport")}
                        </Button>
                        <Button
                            size="small"
                            startIcon={<DownloadIcon fontSize="small" />}
                            disabled={reportMutation.isPending}
                            onClick={() => reportMutation.mutate({ target: run, mode: "download" })}
                        >
                            {getString("testRunDownloadReport")}
                        </Button>
                    </Stack>
                    <Collapse in={showOutput}>
                        <Box
                            component="pre"
                            sx={{
                                mt: 1,
                                p: 1.5,
                                maxHeight: 420,
                                overflow: "auto",
                                fontSize: "0.72rem",
                                bgcolor: "action.hover",
                                borderRadius: 1,
                                whiteSpace: "pre-wrap",
                            }}
                        >
                            {run.output}
                        </Box>
                    </Collapse>
                </Box>
            ) : null}
        </Paper>
    );
}
