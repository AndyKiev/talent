import { useMemo, useState } from "react";
import { PageBreadcrumbs } from "../ui/PageBreadcrumbs";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "@tanstack/react-router";
import {
    Alert,
    Autocomplete,
    Box,
    Button,
    Card,
    CardActionArea,
    CardContent,
    Chip,
    CircularProgress,
    Dialog,
    DialogActions,
    DialogContent,
    DialogTitle,
    FormControlLabel,
    IconButton,
    LinearProgress,
    ListItemIcon,
    ListItemText,
    Menu,
    MenuItem,
    Paper,
    Snackbar,
    Stack,
    Switch,
    TextField,
    ToggleButton,
    ToggleButtonGroup,
    Tooltip,
    Typography,
    useMediaQuery,
    useTheme as useMuiTheme,
} from "@mui/material";
import MenuIcon from "@mui/icons-material/Menu";
import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import CheckIcon from "@mui/icons-material/Check";
import LockIcon from "@mui/icons-material/Lock";
import VisibilityIcon from "@mui/icons-material/Visibility";
import ReplayIcon from "@mui/icons-material/Replay";
import PersonAddAlt1Icon from "@mui/icons-material/PersonAddAlt1";
import SlideshowIcon from "@mui/icons-material/Slideshow";
import FileDownloadIcon from "@mui/icons-material/FileDownload";
import ViewListIcon from "@mui/icons-material/ViewList";
import ViewModuleIcon from "@mui/icons-material/ViewModule";
import WarningAmberRoundedIcon from "@mui/icons-material/WarningAmberRounded";
import { DataGrid, type GridColDef } from "@mui/x-data-grid";
import AppShell from "../layout/AppShell.tsx";
import {
    fetchSessionEmployees,
    fetchReviewSessions,
    fetchMyScopes,
    fetchSessionDepartments,
    reorderSessionEmployees,
    markReviewed,
    closeRSE,
    revertRSE,
    reopenRSE,
    addSessionEmployee,
    openTempoPresentation,
    downloadTempoPptx,
    type ReviewSessionEmployeeList,
} from "./peopleReviewApi";
import { PEOPLE_REVIEW_MY_SCOPES_QK, SESSION_DEPARTMENTS_QK } from "../../utils/queryKeys";
import { useDataGridLocale } from "../../hooks/useDataGridLocale";
import { useTheme } from "../theme/useTheme";
import useString from "../../hooks/useString";
import { useClipboard } from "../../hooks/useClipboard";
import { ScopeSettings } from "./ScopeSettings";
import { ReorderableList } from "./ReorderableList";
import { EmployeeAutocomplete } from "../ui/EmployeeAutocomplete";
import EmployeeAvatar from "../ui/EmployeeAvatar";
import BusyBackdrop from "../ui/BusyBackdrop";
import { usePeopleReviewViewStore } from "../../store/peopleReviewViewStore";
import { canTransitionRse, rseStatusColor, rseStatusLabel, sessionStatusLabel, sessionStatusColor } from "./rseStatus";

const PPTX_FIXED_MS = 2000;
const PPTX_PER_EMPLOYEE_MS = 8000; // measured: 33-employee session ~ 4m20s end-to-end

function progressOf(row: ReviewSessionEmployeeList) {
    const { scored_count = 0, facts_count = 0, total_dimensions = 0 } = row;
    const scorePct = total_dimensions > 0 ? (scored_count / total_dimensions) * 100 : 0;
    const factsPct = total_dimensions > 0 ? (facts_count / total_dimensions) * 100 : 0;
    const scoreFull = scored_count === total_dimensions && total_dimensions > 0;
    const factsFull = facts_count === total_dimensions && total_dimensions > 0;
    return {
        scorePct,
        factsPct,
        scoreColor: scoreFull ? "#2E7D32" : "#1565C0",
        factsColor: factsFull ? "#EF6C00" : "#FB8C00",
    };
}

export function SessionEmployeesPage() {
    const { sessionId } = useParams({ strict: false }) as { sessionId: string };
    const navigate = useNavigate();
    const qc = useQueryClient();
    const localeText = useDataGridLocale();
    const { t } = useTheme();
    const getString = useString();
    const muiTheme = useMuiTheme();
    const isXs = useMediaQuery(muiTheme.breakpoints.down("sm"));
    const isShort = useMediaQuery("(max-height: 500px)");
    const compact = isXs || isShort;
    const sid = Number(sessionId);

    const [snackbar, setSnackbar] = useState({ open: false, message: "", severity: "success" as "success" | "error" });
    const { copyToClipboard } = useClipboard({
        onSuccess: (message) => setSnackbar({ open: true, message, severity: "success" }),
        onError: (message) => setSnackbar({ open: true, message, severity: "error" }),
    });
    const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 25 });

    const [selectedEmpId, setSelectedEmpId] = useState<number | null>(null);
    const [empInput, setEmpInput] = useState("");

    const [addOpen, setAddOpen] = useState(false);
    const [addEmpId, setAddEmpId] = useState<number | null>(null);

    const [menuAnchor, setMenuAnchor] = useState<HTMLElement | null>(null);

    const [reorderMode, setReorderMode] = useState(false);

    const view = usePeopleReviewViewStore((s) => s.view);
    const setView = usePeopleReviewViewStore((s) => s.setView);

    const [presLoading, setPresLoading] = useState(false);
    const onPresentation = () => {
        const win = window.open("", "_blank");
        if (!win) {
            onError(new Error(getString("popupBlocked")));
            return;
        }
        const building = getString("tempoPresentationBuilding");
        win.document.write(
            `<!doctype html><meta charset="utf-8"><title>TEMPO</title>` +
                `<body style="margin:0;display:flex;align-items:center;justify-content:center;` +
                `height:100vh;font-family:'Segoe UI',Arial,sans-serif;color:#1b2a4a;background:#f7f6f2">` +
                `<div style="font-size:18px;font-weight:600">${building}</div></body>`,
        );
        setPresLoading(true);
        openTempoPresentation(sid, win)
            .catch(onError)
            .finally(() => setPresLoading(false));
    };

    const [pptxLoading, setPptxLoading] = useState(false);
    const [pptxProgress, setPptxProgress] = useState(0);
    const onPptx = () => {
        setPptxLoading(true);
        setPptxProgress(0);
        const estimatedMs = PPTX_FIXED_MS + rows.length * PPTX_PER_EMPLOYEE_MS;
        let startedAt = 0;
        const timer = window.setInterval(() => {
            if (startedAt === 0) startedAt = Date.now();
            setPptxProgress(Math.min(95, ((Date.now() - startedAt) / estimatedMs) * 100));
        }, 150);
        downloadTempoPptx(sid, `tempo_session_${sid}.pptx`)
            .catch(onError)
            .finally(() => {
                window.clearInterval(timer);
                setPptxProgress(100);
                window.setTimeout(() => {
                    setPptxLoading(false);
                    setPptxProgress(0);
                }, 400);
            });
    };

    const qk = ["session_employees", sid] as const;
    const sessQk = ["review_sessions"] as const;

    const { data: scopes, error: scopesError } = useQuery({
        queryKey: PEOPLE_REVIEW_MY_SCOPES_QK,
        queryFn: fetchMyScopes,
        staleTime: 60_000,
    });
    const activeRole = scopes?.roles.find((r) => r.process_role_id === scopes.active.process_role_id);

    const { data: sessionDeptIds } = useQuery({
        queryKey: SESSION_DEPARTMENTS_QK(sid),
        queryFn: () => fetchSessionDepartments(sid),
        staleTime: 120_000,
        enabled: !!sid,
    });

    const contextIncomplete = activeRole?.link_target === "department" && scopes?.active.department_id == null;

    const {
        data: rows = [],
        isPending,
        isFetching,
        error: rowsError,
    } = useQuery({
        queryKey: qk,
        queryFn: () => fetchSessionEmployees(sid),
        staleTime: 30_000,
        enabled: !!sid && !!scopes && !contextIncomplete,
    });

    const error = scopesError ?? rowsError;
    const rosterLoading = isPending && !error;

    const { data: sessions = [] } = useQuery({ queryKey: sessQk, queryFn: fetchReviewSessions, staleTime: 60_000 });
    const session = sessions.find((s) => s.id === sid);
    const sessionStatus = session?.status ?? "open";
    const sessionName = session?.name ?? getString("sessionNumber", { id: sid });
    const isSessionClosed = sessionStatus === "closed";

    const isOversightActive = activeRole?.link_target === "employee";
    const canReorder = isOversightActive && !isSessionClosed;

    const openCount = rows.filter((r) => r.status === "open").length;

    const selectedEmp = rows.find((r) => r.employee_id === selectedEmpId) ?? null;
    const q = empInput.trim().toLowerCase();
    const filteredRows =
        selectedEmpId != null
            ? rows.filter((r) => r.employee_id === selectedEmpId)
            : !q
              ? rows
              : rows.filter((r) => `${r.employee_code} ${r.employee_name}`.toLowerCase().includes(q));

    const onError = (err: Error) => setSnackbar({ open: true, message: err.message, severity: "error" });

    const onStatusChangeSuccess = async (res: { detail: string }) => {
        await Promise.all([
            qc.invalidateQueries({ queryKey: qk }),
            qc.invalidateQueries({ queryKey: ["rse_detail", sid] }),
        ]);
        setSnackbar({ open: true, message: res.detail, severity: "success" });
    };

    const reviewedMut = useMutation({
        mutationFn: markReviewed,
        onSuccess: onStatusChangeSuccess,
        onError,
    });

    const closeMut = useMutation({
        mutationFn: closeRSE,
        onSuccess: onStatusChangeSuccess,
        onError,
    });

    const revertMut = useMutation({
        mutationFn: revertRSE,
        onSuccess: onStatusChangeSuccess,
        onError,
    });

    const reopenMut = useMutation({
        mutationFn: reopenRSE,
        onSuccess: onStatusChangeSuccess,
        onError,
    });

    const reorderMut = useMutation({
        mutationFn: (orderedIds: number[]) => reorderSessionEmployees(sid, orderedIds),
        onSuccess: async (res) => {
            await qc.invalidateQueries({ queryKey: qk });
            setSnackbar({ open: true, message: res.detail, severity: "success" });
        },
        onError,
    });

    const addMut = useMutation({
        mutationFn: () => addSessionEmployee(sid, addEmpId as number),
        onSuccess: async (res) => {
            await qc.invalidateQueries({ queryKey: qk });
            setSnackbar({ open: true, message: res.detail, severity: "success" });
            setAddOpen(false);
            setAddEmpId(null);
        },
        onError,
    });

    const columns: GridColDef<ReviewSessionEmployeeList>[] = useMemo(
        () => [
            {
                field: "photo",
                headerName: "",
                width: 52,
                sortable: false,
                filterable: false,
                renderCell: (params) => (
                    <Box
                        sx={{
                            display: "flex",
                            alignItems: "center",
                            height: "100%",
                            "&:hover": { transform: "scale(1.7)" },
                            transition: "transform 0.2s ease",
                        }}
                    >
                        <EmployeeAvatar
                            employeeId={params.row.employee_id}
                            name={params.row.employee_name}
                            scope="peopleReview"
                            size={36}
                        />
                    </Box>
                ),
            },
            {
                field: "employee_code",
                headerName: getString("code"),
                width: 130,
                renderCell: (params) => (
                    <Stack direction="row" alignItems="center" spacing={0.25} height="100%">
                        <Typography fontSize={13}>{params.row.employee_code}</Typography>
                        <Tooltip title={getString("copyCode")}>
                            <IconButton
                                size="small"
                                onClick={(e) => {
                                    e.stopPropagation();
                                    void copyToClipboard(params.row.employee_code);
                                }}
                                sx={{ p: 0.25, color: t.textMuted }}
                            >
                                <ContentCopyIcon sx={{ fontSize: 14 }} />
                            </IconButton>
                        </Tooltip>
                    </Stack>
                ),
            },
            { field: "employee_name", headerName: getString("employee"), flex: 1, minWidth: 180 },
            {
                field: "status",
                headerName: getString("status"),
                width: 110,
                renderCell: (params) => (
                    <Chip
                        label={rseStatusLabel(params.row.status, getString)}
                        color={rseStatusColor(params.row.status)}
                        size="small"
                        variant="outlined"
                    />
                ),
            },
            {
                field: "progress",
                headerName: getString("progress"),
                width: 210,
                sortable: false,
                renderCell: (params) => {
                    const { scored_count = 0, facts_count = 0, total_dimensions = 0 } = params.row;
                    const { scorePct, factsPct, scoreColor, factsColor } = progressOf(params.row);
                    return (
                        <Stack spacing={0.6} justifyContent="center" sx={{ height: "100%", width: "100%", py: 0.5 }}>
                            <Box>
                                <Typography fontSize={10.5} fontWeight={600} color={scoreColor}>
                                    {getString("scoredProgress", { count: scored_count, total: total_dimensions })}
                                </Typography>
                                <Box sx={{ height: 5, borderRadius: 3, bgcolor: `${scoreColor}22`, width: "100%" }}>
                                    <Box
                                        sx={{
                                            height: "100%",
                                            borderRadius: 3,
                                            width: `${scorePct}%`,
                                            bgcolor: scoreColor,
                                            transition: "width 0.3s",
                                        }}
                                    />
                                </Box>
                            </Box>
                            <Box>
                                <Typography fontSize={10.5} fontWeight={600} color={factsColor}>
                                    {getString("factsProgress", { count: facts_count, total: total_dimensions })}
                                </Typography>
                                <Box sx={{ height: 5, borderRadius: 3, bgcolor: `${factsColor}22`, width: "100%" }}>
                                    <Box
                                        sx={{
                                            height: "100%",
                                            borderRadius: 3,
                                            width: `${factsPct}%`,
                                            bgcolor: factsColor,
                                            transition: "width 0.3s",
                                        }}
                                    />
                                </Box>
                            </Box>
                        </Stack>
                    );
                },
            },
            {
                field: "actions",
                headerName: getString("actions"),
                width: 340,
                sortable: false,
                renderCell: (params) => {
                    const row = params.row;
                    const allFilled = row.scored_count === row.total_dimensions && row.total_dimensions > 0;
                    return (
                        <Stack direction="row" spacing={0.5} alignItems="center" height="100%">
                            <Button
                                size="small"
                                variant="outlined"
                                startIcon={<VisibilityIcon />}
                                onClick={() =>
                                    navigate({
                                        to: "/people_review/$sessionId/employee/$employeeId",
                                        params: { sessionId: String(sid), employeeId: String(row.employee_id) },
                                    })
                                }
                            >
                                {getString("view")}
                            </Button>

                            {row.status === "open" && canTransitionRse("open", "reviewed", sessionStatus) && (
                                <Tooltip
                                    title={
                                        allFilled
                                            ? getString("markAsReviewed")
                                            : getString("fillAllDimensions", {
                                                  filled: row.scored_count,
                                                  total: row.total_dimensions,
                                              })
                                    }
                                    placement="top"
                                >
                                    <span>
                                        <Button
                                            size="small"
                                            variant="contained"
                                            color="warning"
                                            startIcon={allFilled ? <CheckIcon /> : <LockIcon />}
                                            onClick={() => reviewedMut.mutate(row.id)}
                                            disabled={!allFilled || reviewedMut.isPending}
                                        >
                                            {getString("markReviewed")}
                                        </Button>
                                    </span>
                                </Tooltip>
                            )}

                            {row.status === "reviewed" && canTransitionRse("reviewed", "closed", sessionStatus) && (
                                <>
                                    <Button
                                        size="small"
                                        variant="contained"
                                        color="success"
                                        startIcon={<LockIcon />}
                                        onClick={() => closeMut.mutate(row.id)}
                                        disabled={closeMut.isPending}
                                    >
                                        {getString("close")}
                                    </Button>
                                    <Tooltip title={getString("revertToOpen")}>
                                        <Button
                                            size="small"
                                            variant="outlined"
                                            startIcon={<ReplayIcon />}
                                            onClick={() => revertMut.mutate(row.id)}
                                            disabled={revertMut.isPending}
                                            sx={{ minWidth: 0, px: 1 }}
                                        >
                                            {getString("revert")}
                                        </Button>
                                    </Tooltip>
                                </>
                            )}

                            {row.status === "closed" && canTransitionRse("closed", "reviewed", sessionStatus) && (
                                <>
                                    <Tooltip title={getString("revertToReviewed")}>
                                        <Button
                                            size="small"
                                            variant="outlined"
                                            color="warning"
                                            startIcon={<ReplayIcon />}
                                            onClick={() => revertMut.mutate(row.id)}
                                            disabled={revertMut.isPending}
                                        >
                                            {getString("revert")}
                                        </Button>
                                    </Tooltip>
                                    <Tooltip title={getString("setDirectlyToOpen")}>
                                        <Button
                                            size="small"
                                            variant="outlined"
                                            startIcon={<ReplayIcon />}
                                            onClick={() => reopenMut.mutate(row.id)}
                                            disabled={reopenMut.isPending}
                                            sx={{ minWidth: 0, px: 1 }}
                                        >
                                            {getString("setOpen")}
                                        </Button>
                                    </Tooltip>
                                </>
                            )}
                        </Stack>
                    );
                },
            },
        ],
        // eslint-disable-next-line react-hooks/exhaustive-deps -- getString/navigate/mutations cover every closure; progressOf is a module-level pure fn
        [getString, navigate, sid, sessionStatus, reviewedMut, closeMut, revertMut, reopenMut],
    );

    return (
        <AppShell>
            <BusyBackdrop
                open={presLoading || (isFetching && !isPending)}
                label={presLoading ? getString("tempoPresentationBuilding") : getString("loading") || "Loading\u2026"}
            />
            <Box
                sx={{
                    p: { xs: 2, sm: 3 },
                    maxWidth: 1800,
                    mx: "auto",
                    width: "100%",
                    ...(compact
                        ? { minHeight: "100vh" }
                        : {
                              height: "calc(100vh - 56px)",
                              "@supports (height: 100dvh)": { height: "calc(100dvh - 56px)" },
                              overflow: "hidden",
                          }),
                    display: "flex",
                    flexDirection: "column",
                }}
            >
                <PageBreadcrumbs
                    items={[{ to: "/people_review", label: getString("peopleReview") }, { label: sessionName }]}
                    sx={{ fontSize: compact ? 13 : 20 }}
                />

                <Stack
                    direction={{ xs: "column", sm: "row" }}
                    alignItems={{ xs: "flex-start", sm: "center" }}
                    justifyContent="space-between"
                    mb={compact ? 0.75 : 2}
                    flexWrap="wrap"
                    gap={compact ? 0.75 : 1.5}
                >
                    <Stack direction="row" alignItems="center" spacing={1.5}>
                        <Typography
                            variant="h6"
                            fontWeight={700}
                            color={t.text}
                            fontSize={compact ? "0.95rem" : undefined}
                        >
                            {sessionName}
                        </Typography>
                        <Chip
                            label={sessionStatusLabel(sessionStatus, getString)}
                            size="small"
                            color={sessionStatusColor(sessionStatus)}
                            variant="outlined"
                        />
                        {session?.department_name && (
                            <Chip label={session.department_name} size="small" color="secondary" variant="outlined" />
                        )}
                        {isSessionClosed && (
                            <Chip
                                icon={<VisibilityIcon sx={{ fontSize: 13 }} />}
                                label={getString("viewOnly")}
                                size="small"
                                variant="outlined"
                            />
                        )}
                    </Stack>

                    <ScopeSettings
                        sessionId={sid}
                        sessionDepartmentIds={sessionDeptIds}
                        sessionDepartmentName={session?.department_name}
                    />
                </Stack>

                {isSessionClosed && (
                    <Alert
                        severity="info"
                        icon={<VisibilityIcon />}
                        sx={{ mb: { xs: 1, sm: 2 }, borderRadius: "10px" }}
                    >
                        {getString("sessionClosedViewOnly")}
                    </Alert>
                )}

                {contextIncomplete && (
                    <Alert
                        severity="info"
                        icon={<VisibilityIcon />}
                        sx={{ mb: { xs: 1, sm: 2 }, borderRadius: "10px" }}
                    >
                        {getString("selectDepartmentToSeeRoster")}
                    </Alert>
                )}

                {!contextIncomplete && rosterLoading && (
                    <Box sx={{ display: "flex", justifyContent: "center", p: 4 }}>
                        <CircularProgress />
                    </Box>
                )}
                {!contextIncomplete && !rosterLoading && error && (
                    <Alert severity="error">{(error as Error).message}</Alert>
                )}

                {!contextIncomplete && !rosterLoading && !error && (
                    <>
                        <Box
                            sx={{
                                mb: compact ? 0.5 : 1.5,
                                display: "flex",
                                justifyContent: "space-between",
                                alignItems: "center",
                                gap: compact ? 0.75 : 1.5,
                                flexWrap: "wrap",
                            }}
                        >
                            {compact ? (
                                <>
                                    <IconButton
                                        size="small"
                                        onClick={(e) => setMenuAnchor(e.currentTarget)}
                                        sx={{ border: "1px solid", borderColor: "divider", borderRadius: "8px" }}
                                    >
                                        <MenuIcon fontSize="small" />
                                    </IconButton>
                                    <Menu anchorEl={menuAnchor} open={!!menuAnchor} onClose={() => setMenuAnchor(null)}>
                                        {!isSessionClosed && (
                                            <MenuItem
                                                onClick={() => {
                                                    setMenuAnchor(null);
                                                    setAddOpen(true);
                                                }}
                                            >
                                                <ListItemIcon>
                                                    <PersonAddAlt1Icon fontSize="small" />
                                                </ListItemIcon>
                                                <ListItemText>{getString("addEmployee")}</ListItemText>
                                            </MenuItem>
                                        )}
                                        {rows.length > 0 && (
                                            <MenuItem
                                                disabled={presLoading}
                                                onClick={() => {
                                                    setMenuAnchor(null);
                                                    onPresentation();
                                                }}
                                            >
                                                <ListItemIcon>
                                                    {presLoading ? (
                                                        <CircularProgress size={16} />
                                                    ) : (
                                                        <SlideshowIcon fontSize="small" />
                                                    )}
                                                </ListItemIcon>
                                                <ListItemText>
                                                    {presLoading
                                                        ? getString("tempoPresentationBuilding")
                                                        : getString("tempoPresentation")}
                                                </ListItemText>
                                            </MenuItem>
                                        )}
                                        {rows.length > 0 && (
                                            <MenuItem
                                                disabled={pptxLoading}
                                                onClick={() => {
                                                    setMenuAnchor(null);
                                                    onPptx();
                                                }}
                                            >
                                                <ListItemIcon>
                                                    {pptxLoading ? (
                                                        <CircularProgress size={16} />
                                                    ) : (
                                                        <FileDownloadIcon fontSize="small" />
                                                    )}
                                                </ListItemIcon>
                                                <ListItemText>
                                                    {pptxLoading
                                                        ? `${getString("tempoPptxBuilding")} ${Math.round(pptxProgress)}%`
                                                        : getString("tempoPptx")}
                                                </ListItemText>
                                            </MenuItem>
                                        )}
                                        {canReorder && (
                                            <MenuItem onClick={() => setReorderMode((v) => !v)}>
                                                <ListItemIcon>
                                                    <Switch
                                                        size="small"
                                                        checked={reorderMode}
                                                        sx={{ pointerEvents: "none" }}
                                                    />
                                                </ListItemIcon>
                                                <ListItemText>{getString("reorderQueue")}</ListItemText>
                                            </MenuItem>
                                        )}
                                    </Menu>
                                </>
                            ) : (
                                <>
                                    {!isSessionClosed ? (
                                        <Button
                                            variant="contained"
                                            size="small"
                                            startIcon={<PersonAddAlt1Icon />}
                                            onClick={() => setAddOpen(true)}
                                            sx={{ borderRadius: "8px", textTransform: "none", fontWeight: 600 }}
                                        >
                                            {getString("addEmployee")}
                                        </Button>
                                    ) : (
                                        <span />
                                    )}
                                    {rows.length > 0 && (
                                        <Button
                                            variant="outlined"
                                            size="small"
                                            disabled={presLoading}
                                            startIcon={
                                                presLoading ? (
                                                    <CircularProgress size={16} color="inherit" />
                                                ) : (
                                                    <SlideshowIcon />
                                                )
                                            }
                                            onClick={onPresentation}
                                            sx={{ borderRadius: "8px", textTransform: "none", fontWeight: 600 }}
                                        >
                                            {presLoading
                                                ? getString("tempoPresentationBuilding")
                                                : getString("tempoPresentation")}
                                        </Button>
                                    )}
                                    {rows.length > 0 && (
                                        <Box sx={{ display: "flex", flexDirection: "column" }}>
                                            <Button
                                                variant="outlined"
                                                size="small"
                                                disabled={pptxLoading}
                                                startIcon={
                                                    pptxLoading ? (
                                                        <CircularProgress size={16} color="inherit" />
                                                    ) : (
                                                        <FileDownloadIcon />
                                                    )
                                                }
                                                onClick={onPptx}
                                                sx={{ borderRadius: "8px", textTransform: "none", fontWeight: 600 }}
                                            >
                                                {pptxLoading
                                                    ? `${getString("tempoPptxBuilding")} ${Math.round(pptxProgress)}%`
                                                    : getString("tempoPptx")}
                                            </Button>
                                            {pptxLoading && (
                                                <LinearProgress
                                                    variant="determinate"
                                                    value={pptxProgress}
                                                    sx={{ borderRadius: "2px", mt: "2px" }}
                                                />
                                            )}
                                        </Box>
                                    )}
                                    {canReorder && (
                                        <FormControlLabel
                                            control={
                                                <Switch
                                                    size="small"
                                                    checked={reorderMode}
                                                    onChange={(_, v) => setReorderMode(v)}
                                                />
                                            }
                                            label={getString("reorderQueue")}
                                            sx={{
                                                ml: 0,
                                                mr: 0,
                                                "& .MuiFormControlLabel-label": { fontSize: 13, fontWeight: 600 },
                                            }}
                                        />
                                    )}
                                </>
                            )}
                            {openCount > 0 && sessionStatus === "open" && (
                                <Tooltip title={getString("employeesStillOpenWarning", { count: openCount })}>
                                    <Chip
                                        color="warning"
                                        variant="outlined"
                                        size="small"
                                        icon={<WarningAmberRoundedIcon sx={{ fontSize: 16 }} />}
                                        label={getString("employeesStillOpenShort", { count: openCount })}
                                    />
                                </Tooltip>
                            )}
                            <Autocomplete<ReviewSessionEmployeeList>
                                size="small"
                                sx={{ width: { xs: "100%", sm: 320 } }}
                                options={rows}
                                value={selectedEmp}
                                onChange={(_, opt) => {
                                    setSelectedEmpId(opt?.employee_id ?? null);
                                    setPaginationModel((p) => ({ ...p, page: 0 }));
                                }}
                                inputValue={empInput}
                                onInputChange={(_, val) => {
                                    setEmpInput(val);
                                    setPaginationModel((p) => ({ ...p, page: 0 }));
                                }}
                                getOptionLabel={(r) => `${r.employee_code} - ${r.employee_name}`}
                                isOptionEqualToValue={(o, v) => o.employee_id === v.employee_id}
                                noOptionsText={getString("noOptions")}
                                renderInput={(params) => (
                                    <TextField
                                        {...params}
                                        variant="outlined"
                                        label={getString("filterByEmployee")}
                                        placeholder={getString("search")}
                                    />
                                )}
                            />
                            <ToggleButtonGroup size="small" exclusive value={view} onChange={(_, v) => v && setView(v)}>
                                <ToggleButton value="grid">
                                    <ViewListIcon fontSize="small" />
                                </ToggleButton>
                                <ToggleButton value="cards">
                                    <ViewModuleIcon fontSize="small" />
                                </ToggleButton>
                            </ToggleButtonGroup>
                        </Box>
                        <Box sx={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column" }}>
                            {reorderMode && canReorder ? (
                                <Box sx={{ flex: 1, minHeight: 0, overflow: "auto" }}>
                                    <ReorderableList<ReviewSessionEmployeeList>
                                        rows={rows}
                                        getRowId={(r) => r.id}
                                        getString={getString}
                                        onReorder={(ids) => reorderMut.mutate(ids)}
                                        renderRow={(r) => (
                                            <Stack direction="row" alignItems="center" spacing={1.5}>
                                                <Typography
                                                    fontSize={13}
                                                    fontWeight={600}
                                                    color="text.secondary"
                                                    sx={{ minWidth: 64 }}
                                                >
                                                    {r.employee_code}
                                                </Typography>
                                                <Typography fontSize={13} sx={{ flex: 1 }}>
                                                    {r.employee_name}
                                                </Typography>
                                                <Chip
                                                    label={rseStatusLabel(r.status, getString)}
                                                    color={rseStatusColor(r.status)}
                                                    size="small"
                                                    variant="outlined"
                                                />
                                            </Stack>
                                        )}
                                    />
                                </Box>
                            ) : view === "cards" ? (
                                <Box sx={{ ...(compact ? {} : { flex: 1, minHeight: 0, overflow: "auto" }) }}>
                                    <Box
                                        sx={{
                                            display: "grid",
                                            gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
                                            gap: 2,
                                            pb: 2,
                                        }}
                                    >
                                        {filteredRows.map((r) => {
                                            const { scorePct, factsPct, scoreColor, factsColor } = progressOf(r);
                                            return (
                                                <Card key={r.id} variant="outlined">
                                                    <CardActionArea
                                                        onClick={() =>
                                                            navigate({
                                                                to: "/people_review/$sessionId/employee/$employeeId",
                                                                params: {
                                                                    sessionId: String(sid),
                                                                    employeeId: String(r.employee_id),
                                                                },
                                                            })
                                                        }
                                                    >
                                                        <CardContent sx={{ p: 1.5, "&:last-child": { pb: 1.5 } }}>
                                                            <Stack direction="row" spacing={1.5} alignItems="center">
                                                                <EmployeeAvatar
                                                                    employeeId={r.employee_id}
                                                                    name={r.employee_name}
                                                                    scope="peopleReview"
                                                                    size={40}
                                                                />
                                                                <Box sx={{ minWidth: 0, flex: 1 }}>
                                                                    <Typography fontSize={13} fontWeight={600} noWrap>
                                                                        {r.employee_name}
                                                                    </Typography>
                                                                    <Typography fontSize={11.5} color="text.secondary">
                                                                        {r.employee_code}
                                                                    </Typography>
                                                                </Box>
                                                                <Chip
                                                                    label={rseStatusLabel(r.status, getString)}
                                                                    color={rseStatusColor(r.status)}
                                                                    size="small"
                                                                    variant="outlined"
                                                                />
                                                            </Stack>
                                                            <Stack spacing={0.6} mt={1.25}>
                                                                <Box
                                                                    sx={{
                                                                        height: 5,
                                                                        borderRadius: 3,
                                                                        bgcolor: `${scoreColor}22`,
                                                                        width: "100%",
                                                                    }}
                                                                >
                                                                    <Box
                                                                        sx={{
                                                                            height: "100%",
                                                                            borderRadius: 3,
                                                                            width: `${scorePct}%`,
                                                                            bgcolor: scoreColor,
                                                                            transition: "width 0.3s",
                                                                        }}
                                                                    />
                                                                </Box>
                                                                <Box
                                                                    sx={{
                                                                        height: 5,
                                                                        borderRadius: 3,
                                                                        bgcolor: `${factsColor}22`,
                                                                        width: "100%",
                                                                    }}
                                                                >
                                                                    <Box
                                                                        sx={{
                                                                            height: "100%",
                                                                            borderRadius: 3,
                                                                            width: `${factsPct}%`,
                                                                            bgcolor: factsColor,
                                                                            transition: "width 0.3s",
                                                                        }}
                                                                    />
                                                                </Box>
                                                            </Stack>
                                                        </CardContent>
                                                    </CardActionArea>
                                                </Card>
                                            );
                                        })}
                                    </Box>
                                </Box>
                            ) : (
                                <Paper
                                    elevation={0}
                                    sx={{
                                        border: "1px solid",
                                        borderColor: "divider",
                                        ...(compact ? {} : { flex: 1, minHeight: 0 }),
                                    }}
                                >
                                    <DataGrid
                                        rows={filteredRows}
                                        columns={columns}
                                        paginationModel={paginationModel}
                                        onPaginationModelChange={setPaginationModel}
                                        pageSizeOptions={[10, 25, 50]}
                                        disableRowSelectionOnClick
                                        rowHeight={compact ? 48 : 64}
                                        autoHeight={compact}
                                        columnHeaderHeight={compact ? 40 : undefined}
                                        getRowId={(row) => row.id}
                                        localeText={localeText}
                                        hideFooterSelectedRowCount
                                        onCellClick={(params) => {
                                            if (params.field === "actions") return;
                                            void navigate({
                                                to: "/people_review/$sessionId/employee/$employeeId",
                                                params: {
                                                    sessionId: String(sid),
                                                    employeeId: String(params.row.employee_id),
                                                },
                                            });
                                        }}
                                        sx={{
                                            ...(compact ? {} : { height: "100%" }),
                                            "& .MuiDataGrid-row": { cursor: "pointer" },
                                            "& .MuiDataGrid-cell": {
                                                display: "flex",
                                                alignItems: "center",
                                                py: compact ? 0.5 : 1,
                                            },
                                            ...(compact && {
                                                "& .MuiDataGrid-columnHeaderTitle": { fontSize: "0.75rem" },
                                                "& .MuiTablePagination-root": {
                                                    ".MuiTablePagination-selectLabel, .MuiTablePagination-displayedRows":
                                                        { fontSize: "0.75rem" },
                                                },
                                            }),
                                        }}
                                    />
                                </Paper>
                            )}
                        </Box>
                    </>
                )}

                <Dialog open={addOpen} onClose={() => setAddOpen(false)} maxWidth="xs" fullWidth>
                    <DialogTitle>{getString("addEmployeeToSession")}</DialogTitle>
                    <DialogContent sx={{ pt: 1 }}>
                        <Box sx={{ mt: 1 }}>
                            <EmployeeAutocomplete
                                value={addEmpId}
                                onChange={setAddEmpId}
                                label={getString("employee")}
                                excludeIds={rows.map((r) => r.employee_id)}
                                activeOnly
                            />
                        </Box>
                    </DialogContent>
                    <DialogActions sx={{ px: 3, pb: 2 }}>
                        <Button
                            onClick={() => {
                                setAddOpen(false);
                                setAddEmpId(null);
                            }}
                        >
                            {getString("cancel")}
                        </Button>
                        <Button
                            variant="contained"
                            onClick={() => addMut.mutate()}
                            disabled={addEmpId == null || addMut.isPending}
                        >
                            {addMut.isPending ? getString("adding") : getString("add")}
                        </Button>
                    </DialogActions>
                </Dialog>

                <Snackbar
                    open={snackbar.open}
                    autoHideDuration={6000}
                    onClose={() => setSnackbar((p) => ({ ...p, open: false }))}
                    anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
                >
                    <Alert
                        severity={snackbar.severity}
                        onClose={() => setSnackbar((p) => ({ ...p, open: false }))}
                        sx={{ width: "100%" }}
                    >
                        {snackbar.message}
                    </Alert>
                </Snackbar>
            </Box>
        </AppShell>
    );
}
