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
}

export interface TestingCoverage {
    generated_at: string;
    totals: CoverageTotals;
    modules: ModuleCoverage[];
    suites: SuiteFacts[];
    cleanup_targets: string[];
}

const COVERAGE_URL = `${BASE_URL}/testing/coverage`;

export const fetchTestingCoverage = async (): Promise<TestingCoverage> => {
    const res = await axiosInstance.get<TestingCoverage>(COVERAGE_URL);
    return res.data;
};
