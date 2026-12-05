import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
    Autocomplete,
    Box,
    Chip,
    CircularProgress,
    Divider,
    IconButton,
    Paper,
    Stack,
    TextField,
    Tooltip,
    Typography,
} from "@mui/material";
import { DataGrid } from "@mui/x-data-grid";
import type { GridColDef } from "@mui/x-data-grid";
import FactCheckIcon from "@mui/icons-material/FactCheck";
import PlayCircleOutlineIcon from "@mui/icons-material/PlayCircleOutline";
import AppShell from "../../layout/AppShell";
import { PageContainer } from "../../layout/PageContainer";
import { PageBreadcrumbs } from "../../ui/PageBreadcrumbs";
import useString from "../../../hooks/useString";
import { TESTING_COVERAGE_QK } from "../../../utils/queryKeys";
import { centeredGridCellsSx } from "../../../utils/dataGridSx";
import { useDataGridStyles } from "../../../hooks/useDataGridStyles";
import { useDataGridLocale } from "../../../hooks/useDataGridLocale";
import { fetchTestingCoverage } from "./testingApi";
import { TestRunPanel } from "./TestRunPanel";
import type { CoverageLevelKey, ModuleCoverage, SuiteFacts, TestingCoverage } from "./testingApi";

const LEVEL_LABEL_KEY: Record<CoverageLevelKey, string> = {
    full: "coverageLevelFull",
    smoke: "coverageLevelSmoke",
    none: "coverageLevelNone",
};

const LEVEL_CHIP_COLOR: Record<CoverageLevelKey, "success" | "warning" | "default"> = {
    full: "success",
    smoke: "warning",
    none: "default",
};

const MEASURED_COLOR: Record<SuiteFacts["measured"], "success" | "error" | "default"> = {
    clean: "success",
    dirty: "error",
    not_measured: "default",
};

const MEASURED_LABEL_KEY: Record<SuiteFacts["measured"], string> = {
    clean: "coverageMeasuredClean",
    dirty: "coverageMeasuredDirty",
    not_measured: "coverageMeasuredNone",
};

const ALL_LEVELS: CoverageLevelKey[] = ["full", "smoke", "none"];

const SUITE_CLEANUP_LABEL_KEY: Record<string, string> = {
    self_cleaning: "coverageCleanupSelf",
    read_only: "coverageCleanupReadOnly",
    janitor: "coverageCleanupJanitor",
    unknown: "coverageCleanupUnknown",
};

const SUITE_CLEANUP_COLOR: Record<string, "success" | "default" | "info" | "warning"> = {
    self_cleaning: "success",
    read_only: "default",
    janitor: "info",
    unknown: "warning",
};

const MODULE_CLEANUP_ALL = ["covered", "not_required", "missing"];

const MODULE_CLEANUP_LABEL_KEY: Record<string, string> = {
    covered: "coverageCleanupYes",
    not_required: "coverageCleanupNotRequired",
    missing: "coverageCleanupNo",
};

const MODULE_CLEANUP_COLOR: Record<string, "success" | "default" | "error"> = {
    covered: "success",
    not_required: "default",
    missing: "error",
};

function StatCard({
    value,
    label,
    sub,
    color,
}: {
    value: number | string;
    label: string;
    sub?: string;
    color?: string;
}) {
    return (
        <Paper variant="outlined" sx={{ p: 1.5, minWidth: 150 }}>
            <Typography variant="h5" fontWeight={700} sx={{ color }}>
                {value}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                {label}
            </Typography>
            {sub ? (
                <Typography variant="caption" color="text.disabled" sx={{ display: "block" }}>
                    {sub}
                </Typography>
            ) : null}
        </Paper>
    );
}

export function TestingPage() {
    const getString = useString();
    const dataGridSx = useDataGridStyles();
    const localeText = useDataGridLocale();

    const [level, setLevel] = useState<CoverageLevelKey | null>(null);
    const [cleanup, setCleanup] = useState<string | null>(null);
    const [selectedSuite, setSelectedSuite] = useState("backend/tests/api");

    const { data, isLoading, error } = useQuery<TestingCoverage, Error>({
        queryKey: TESTING_COVERAGE_QK,
        queryFn: fetchTestingCoverage,
        staleTime: 60 * 1000,
    });

    const modules = useMemo<ModuleCoverage[]>(() => {
        const rows = data?.modules ?? [];
        return rows.filter((m) => (!level || m.level_key === level) && (!cleanup || m.cleanup_state === cleanup));
    }, [data, level, cleanup]);

    const suites = useMemo<SuiteFacts[]>(() => data?.suites ?? [], [data]);
    const totals = data?.totals;

    const errorDetail = (() => {
        if (!error) return null;
        const resp = (error as unknown as { response?: { data?: { detail?: string } } }).response;
        return resp?.data?.detail ?? error.message;
    })();

    const moduleColumns: GridColDef<ModuleCoverage>[] = [
        {
            field: "module",
            headerName: getString("coverageModule"),
            flex: 1,
            minWidth: 200,
        },
        {
            field: "routes",
            headerName: getString("coverageRoutes"),
            flex: 1.2,
            minWidth: 220,
            renderCell: ({ value }) => (
                <Typography variant="caption" sx={{ fontFamily: "monospace", whiteSpace: "normal" }}>
                    {value as string}
                </Typography>
            ),
        },
        {
            field: "level_key",
            headerName: getString("coverageLevel"),
            width: 120,
            renderCell: ({ row }) => (
                <Chip
                    size="small"
                    color={LEVEL_CHIP_COLOR[row.level_key]}
                    label={getString(LEVEL_LABEL_KEY[row.level_key])}
                />
            ),
        },
        {
            field: "cleanup_state",
            headerName: getString("coverageCleanup"),
            width: 150,
            renderCell: ({ row }) => (
                <Chip
                    size="small"
                    variant={row.cleanup_state === "missing" ? "filled" : "outlined"}
                    color={MODULE_CLEANUP_COLOR[row.cleanup_state] ?? "default"}
                    label={getString(MODULE_CLEANUP_LABEL_KEY[row.cleanup_state] ?? "coverageCleanupUnknown")}
                />
            ),
        },
        {
            field: "api_tests",
            headerName: getString("coverageApiTests"),
            width: 110,
            valueGetter: (_v, row) => row.api_tests.length,
        },
        {
            field: "specs",
            headerName: getString("coverageSpecs"),
            width: 100,
            valueGetter: (_v, row) => row.specs.length,
        },
        {
            field: "last_synced",
            headerName: getString("coverageLastSynced"),
            width: 120,
            valueGetter: (_v, row) => row.last_synced ?? "-",
        },
    ];

    const suiteColumns: GridColDef<SuiteFacts>[] = [
        {
            field: "path",
            headerName: getString("coverageSuitePath"),
            flex: 1,
            minWidth: 280,
            renderCell: ({ value }) => (
                <span style={{ fontFamily: "monospace", fontSize: "0.8rem" }}>{value as string}</span>
            ),
        },
        {
            field: "layer",
            headerName: getString("coverageLayer"),
            width: 120,
            renderCell: ({ value }) => (
                <Chip
                    size="small"
                    variant="outlined"
                    color={value === "api" ? "primary" : "secondary"}
                    label={getString(value === "api" ? "coverageLayerApi" : "coverageLayerE2e")}
                />
            ),
        },
        {
            field: "cleanup",
            headerName: getString("coverageSuiteCleanup"),
            width: 150,
            renderCell: ({ row }) => (
                <Chip
                    size="small"
                    variant={row.cleanup === "self_cleaning" ? "filled" : "outlined"}
                    color={SUITE_CLEANUP_COLOR[row.cleanup] ?? "default"}
                    label={getString(SUITE_CLEANUP_LABEL_KEY[row.cleanup] ?? "coverageCleanupUnknown")}
                />
            ),
        },
        {
            field: "measured",
            headerName: getString("coverageMeasured"),
            width: 170,
            renderCell: ({ row }) => (
                <Tooltip
                    title={
                        row.measured_at
                            ? [new Date(row.measured_at * 1000).toLocaleString(), ...row.measured_leaks].join(" | ")
                            : getString("coverageMeasuredNever")
                    }
                >
                    <Chip
                        size="small"
                        variant={row.measured === "dirty" ? "filled" : "outlined"}
                        color={MEASURED_COLOR[row.measured]}
                        label={getString(MEASURED_LABEL_KEY[row.measured])}
                    />
                </Tooltip>
            ),
        },
        {
            field: "tests",
            headerName: getString("coverageTests"),
            width: 100,
        },
        {
            field: "dirty_tests",
            headerName: getString("coverageDirty"),
            width: 110,
            renderCell: ({ value }) =>
                (value as number) > 0 ? <Chip size="small" color="error" label={value as number} /> : <span>0</span>,
        },
        {
            field: "slow_tests",
            headerName: getString("coverageSlow"),
            width: 100,
        },
        ...(data?.runner_enabled
            ? [
                  {
                      field: "run",
                      headerName: "",
                      width: 60,
                      sortable: false,
                      renderCell: ({ row }) =>
                          data.runnable_suites.includes(row.path) ? (
                              <Tooltip title={getString("testRunSelect")}>
                                  <IconButton size="small" onClick={() => setSelectedSuite(row.path)}>
                                      <PlayCircleOutlineIcon fontSize="small" />
                                  </IconButton>
                              </Tooltip>
                          ) : null,
                  } as GridColDef<SuiteFacts>,
              ]
            : []),
    ];

    return (
        <AppShell>
            <PageContainer>
                <PageBreadcrumbs
                    items={[
                        { to: "/", label: getString("home") },
                        { to: "/admin", label: getString("adminPanel") },
                        { label: getString("testing") },
                    ]}
                />

                <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 1 }}>
                    <FactCheckIcon color="action" />
                    <Typography variant="h6" fontWeight={600}>
                        {getString("testing")}
                    </Typography>
                    <Box sx={{ flex: 1 }} />
                    {data ? (
                        <Typography variant="caption" color="text.disabled">
                            {getString("coverageGeneratedAt", {
                                date: new Date(data.generated_at).toLocaleString(),
                            })}
                        </Typography>
                    ) : null}
                </Stack>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    {getString("testingDesc")}
                </Typography>
                <Typography variant="caption" color="text.disabled" sx={{ display: "block", mb: 2 }}>
                    {getString("coverageLevelsLegend")}
                </Typography>

                {error ? (
                    <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
                        <Typography variant="body2" color="error">
                            {getString("coverageLoadFailed")}
                            {errorDetail ? `: ${errorDetail}` : ""}
                        </Typography>
                    </Paper>
                ) : null}

                {data?.runner_enabled ? (
                    <TestRunPanel
                        suites={data.runnable_suites}
                        selected={selectedSuite}
                        onSelect={setSelectedSuite}
                        passwordLogin={data.password_login}
                    />
                ) : null}

                {totals ? (
                    <Stack direction="row" spacing={1.5} sx={{ mb: 3, flexWrap: "wrap", rowGap: 1.5 }}>
                        <StatCard
                            value={totals.backend_suites}
                            label={getString("coverageBackendSuites")}
                            sub={`${totals.backend_tests} ${getString("coverageTests")}`}
                        />
                        <StatCard
                            value={totals.e2e_specs}
                            label={getString("coverageE2eSpecs")}
                            sub={`${totals.e2e_tests} ${getString("coverageTests")}`}
                        />
                        <StatCard
                            value={`${totals.modules_full}/${totals.modules}`}
                            label={getString("coverageModulesFull")}
                            sub={getString("coverageModulesBreakdown", {
                                smoke: totals.modules_smoke,
                                none: totals.modules_none,
                            })}
                        />
                        <StatCard
                            value={totals.dirty_tests}
                            label={getString("coverageDirtyTests")}
                            color={totals.dirty_tests > 0 ? "error.main" : undefined}
                        />
                        <StatCard value={totals.slow_tests} label={getString("coverageSlowTests")} />
                        <StatCard value={totals.modules_cleanup} label={getString("coverageModulesCleanup")} />
                        <StatCard
                            value={totals.suites_unknown}
                            label={getString("coverageSuitesUnknown")}
                            color={totals.suites_unknown > 0 ? "warning.main" : undefined}
                        />
                        <StatCard
                            value={`${totals.suites_measured_clean}/${totals.backend_suites}`}
                            label={getString("coverageMeasuredCleanSuites")}
                            sub={getString("coverageMeasuredBreakdown", {
                                dirty: totals.suites_measured_dirty,
                                none: totals.suites_not_measured,
                            })}
                            color={totals.suites_measured_dirty > 0 ? "error.main" : undefined}
                        />
                    </Stack>
                ) : null}

                <Stack direction="row" alignItems="center" spacing={1.5} sx={{ mb: 1.5 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                        {getString("coverageModulesTitle")}
                    </Typography>
                    <Chip size="small" label={modules.length} />
                    <Box sx={{ flex: 1 }} />
                    <Autocomplete<CoverageLevelKey, false, true, false>
                        size="small"
                        sx={{ minWidth: 190 }}
                        options={ALL_LEVELS}
                        value={level ?? undefined}
                        onChange={(_e, v) => setLevel(v)}
                        getOptionLabel={(option) => getString(LEVEL_LABEL_KEY[option])}
                        renderInput={(params) => (
                            <TextField {...params} label={getString("coverageLevel")} variant="outlined" />
                        )}
                    />
                    <Autocomplete<string, false, true, false>
                        size="small"
                        sx={{ minWidth: 190 }}
                        options={MODULE_CLEANUP_ALL}
                        value={cleanup ?? undefined}
                        onChange={(_e, v) => setCleanup(v)}
                        getOptionLabel={(option) => getString(MODULE_CLEANUP_LABEL_KEY[option] ?? option)}
                        renderInput={(params) => (
                            <TextField {...params} label={getString("coverageCleanup")} variant="outlined" />
                        )}
                    />
                </Stack>
                <Typography variant="caption" color="text.disabled" sx={{ display: "block", mb: 1.5 }}>
                    {getString("coverageModuleCleanupLegend")}
                </Typography>
                <Paper variant="outlined" sx={{ mb: 3 }}>
                    <DataGrid<ModuleCoverage>
                        rows={modules}
                        columns={moduleColumns}
                        loading={isLoading}
                        autoHeight
                        pageSizeOptions={[25, 50, 100]}
                        initialState={{
                            pagination: { paginationModel: { pageSize: 25 } },
                            sorting: { sortModel: [{ field: "module", sort: "asc" }] },
                        }}
                        disableRowSelectionOnClick
                        getRowId={(row) => row.module}
                        sx={{ ...dataGridSx, ...centeredGridCellsSx }}
                        localeText={localeText}
                    />
                </Paper>

                <Stack direction="row" alignItems="center" spacing={1.5} sx={{ mb: 0.5 }}>
                    <Typography variant="subtitle2" color="text.secondary">
                        {getString("coverageSuitesTitle")}
                    </Typography>
                    <Chip size="small" label={suites.length} />
                </Stack>
                <Typography variant="caption" color="text.disabled" sx={{ display: "block", mb: 1.5 }}>
                    {getString("coverageCleanupLegend")}
                </Typography>
                <Paper variant="outlined" sx={{ mb: 3 }}>
                    <DataGrid<SuiteFacts>
                        rows={suites}
                        columns={suiteColumns}
                        loading={isLoading}
                        autoHeight
                        pageSizeOptions={[25, 50, 100]}
                        initialState={{
                            pagination: { paginationModel: { pageSize: 25 } },
                            sorting: { sortModel: [{ field: "path", sort: "asc" }] },
                        }}
                        disableRowSelectionOnClick
                        getRowId={(row) => row.path}
                        sx={{ ...dataGridSx, ...centeredGridCellsSx }}
                        localeText={localeText}
                    />
                </Paper>

                {data && data.cleanup_targets.length > 0 ? (
                    <Paper variant="outlined" sx={{ p: 2 }}>
                        <Stack direction="row" alignItems="center" spacing={1.5} sx={{ mb: 1 }}>
                            <Typography variant="subtitle2" color="text.secondary">
                                {getString("coverageCleanupRegistry")}
                            </Typography>
                            <Chip size="small" label={data.cleanup_targets.length} />
                        </Stack>
                        <Typography variant="caption" color="text.disabled" sx={{ display: "block", mb: 1 }}>
                            {getString("coverageCleanupRegistryHint")}
                        </Typography>
                        <Divider sx={{ mb: 1.5 }} />
                        <Stack direction="row" spacing={0.75} sx={{ flexWrap: "wrap", rowGap: 0.75 }}>
                            {data.cleanup_targets.map((target) => (
                                <Chip
                                    key={target}
                                    size="small"
                                    variant="outlined"
                                    sx={{ fontFamily: "monospace" }}
                                    label={target}
                                />
                            ))}
                        </Stack>
                    </Paper>
                ) : null}

                {isLoading ? (
                    <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
                        <CircularProgress size={26} />
                    </Box>
                ) : null}
            </PageContainer>
        </AppShell>
    );
}
