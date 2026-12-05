import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums";

export type CoverageLevelKey = "full" | "smoke" | "none";
export type SuiteLayer = "api" | "e2e";

export interface SuiteFacts {
    path: string;
    layer: SuiteLayer;
    tests: number;
    dirty_tests: number;
    slow_tests: number;
    exists: boolean;
    cleanup: string;
    measured: "clean" | "dirty" | "not_measured";
    measured_at: number | null;
    measured_leaks: string[];
}

export interface ModuleCoverage {
    module: string;
    routes: string;
    specs: string[];
    api_tests: string[];
    level: string;
    level_key: CoverageLevelKey;
    cleanup: boolean;
    cleanup_state: string;
    last_synced: string | null;
}

export interface CoverageTotals {
    backend_suites: number;
    backend_tests: number;
    e2e_specs: number;
    e2e_tests: number;
    dirty_tests: number;
    slow_tests: number;
    modules: number;
    modules_full: number;
    modules_smoke: number;
    modules_none: number;
    modules_cleanup: number;
    suites_read_only: number;
    suites_self_cleaning: number;
    suites_janitor: number;
    suites_unknown: number;
    suites_measured_clean: number;
    suites_measured_dirty: number;
    suites_not_measured: number;
}

export interface TestingCoverage {
    generated_at: string;
    totals: CoverageTotals;
    modules: ModuleCoverage[];
    suites: SuiteFacts[];
    cleanup_targets: string[];
    runner_enabled: boolean;
    runnable_suites: string[];
    password_login: boolean;
}

const COVERAGE_URL = `${BASE_URL}/testing/coverage`;

export const fetchTestingCoverage = async (): Promise<TestingCoverage> => {
    const res = await axiosInstance.get<TestingCoverage>(COVERAGE_URL);
    return res.data;
};

export type RunState = "running" | "done" | "stopped" | "timed_out";
export type CleanlinessState = "clean" | "dirty" | "off" | "unknown";

export interface RunStatus {
    run_id: string;
    path: string;
    started_by: string;
    started_at: number;
    state: RunState;
    total: number;
    done: number;
    passed: number;
    failed: number;
    skipped: number;
    xfailed: number;
    xpassed: number;
    deselected: number;
    percent: number;
    current: string;
    exit_code: number | null;
    elapsed_seconds: number;
    idle_seconds: number;
    eta_seconds: number | null;
    cleanliness: string[];
    teardown_issues: string[];
    cleanliness_state: CleanlinessState;
    output: string;
}

const RUNS_URL = `${BASE_URL}/testing/runs`;

export const fetchTestRuns = async (): Promise<RunStatus[]> => {
    const res = await axiosInstance.get<RunStatus[]>(RUNS_URL);
    return res.data;
};

export const fetchTestRun = async (runId: string): Promise<RunStatus> => {
    const res = await axiosInstance.get<RunStatus>(`${RUNS_URL}/${runId}`);
    return res.data;
};

export const startTestRun = async (path: string): Promise<RunStatus> => {
    const res = await axiosInstance.post<RunStatus>(RUNS_URL, { path });
    return res.data;
};

export const fetchTestRunReport = async (runId: string): Promise<string> => {
    const res = await axiosInstance.get<string>(`${RUNS_URL}/${runId}/report`, { responseType: "text" });
    return res.data;
};

export const stopTestRun = async (runId: string): Promise<RunStatus> => {
    const res = await axiosInstance.post<RunStatus>(`${RUNS_URL}/${runId}/stop`);
    return res.data;
};
