import { useMemo, useState, type ReactNode } from "react";
import { Box, Button, IconButton, Stack, TextField, Tooltip, Typography } from "@mui/material";
import { ResponsiveTabs, type TabItem } from "../../ui/ResponsiveTabs";
import AddIcon from "@mui/icons-material/Add";
import CloseIcon from "@mui/icons-material/Close";
import DragIndicatorIcon from "@mui/icons-material/DragIndicator";
import EditIcon from "@mui/icons-material/Edit";
import DoneIcon from "@mui/icons-material/Done";
import type { GetStringFn } from "../../../types/getStringFn";
import { useTheme } from "../../theme/useTheme";
import { EmployeeTrainingsPanel } from "../../employees/trainings/EmployeeTrainingsPanel";
import { RecommendedTrainingsPanel } from "../../employees/trainings/RecommendedTrainingsPanel";
import { useBooleanSetting } from "../../../hooks/useAppSetting";

function SectionHeader({
    title,
    editable,
    editing,
    onToggle,
    getString,
}: {
    title: string;
    editable: boolean;
    editing: boolean;
    onToggle: () => void;
    getString: GetStringFn;
}) {
    const { t } = useTheme();
    return (
        <Stack direction="row" alignItems="center" justifyContent="space-between" mb={1}>
            <Typography fontSize={13} fontWeight={600} color={t.textSecondary}>
                {title}
            </Typography>
            {editable && (
                <Tooltip title={getString(editing ? "doneEditing" : "edit")}>
                    <IconButton size="small" onClick={onToggle} sx={{ p: 0.25 }}>
                        {editing ? <DoneIcon sx={{ fontSize: 16 }} /> : <EditIcon sx={{ fontSize: 15 }} />}
                    </IconButton>
                </Tooltip>
            )}
        </Stack>
    );
}

function TextSection({
    title,
    value,
    onChange,
    editable,
    editing,
    onToggle,
    getString,
}: {
    title: string;
    value: string;
    onChange: (value: string) => void;
    editable: boolean;
    editing: boolean;
    onToggle: () => void;
    getString: GetStringFn;
}) {
    const { t } = useTheme();
    return (
        <Box>
            <SectionHeader
                title={title}
                editable={editable}
                editing={editing}
                onToggle={onToggle}
                getString={getString}
            />
            {editable && editing ? (
                <TextField value={value} onChange={(e) => onChange(e.target.value)} fullWidth multiline minRows={5} />
            ) : (
                <Typography
                    fontSize={13}
                    sx={{ whiteSpace: "pre-wrap", wordBreak: "break-word", color: value ? t.text : t.textMuted }}
                >
                    {value || "-"}
                </Typography>
            )}
        </Box>
    );
}

interface Props {
    dataTab: number;
    onDataTabChange: (value: number) => void;
    isEditable: boolean;
    getString: GetStringFn;
    personalInfo: ReactNode;
    jobInfo: ReactNode;
    employeeFeedback: string;
    onEmployeeFeedbackChange: (value: string) => void;
    employeeFeedbackEditable: boolean;
    managerFeedback: string;
    onManagerFeedbackChange: (value: string) => void;
    managerFeedbackEditable: boolean;
    results: string[];
    newResultText: string;
    onNewResultTextChange: (value: string) => void;
    onAddResult: (text: string) => void;
    onRemoveResult: (index: number) => void;
    onReorderResult: (from: number, toRow: number) => void;
    employeeId: number | undefined;
}

export function EmployeeDataTabs({
    dataTab,
    onDataTabChange,
    isEditable,
    getString,
    personalInfo,
    jobInfo,
    employeeFeedback,
    onEmployeeFeedbackChange,
    employeeFeedbackEditable,
    managerFeedback,
    onManagerFeedbackChange,
    managerFeedbackEditable,
    results,
    newResultText,
    onNewResultTextChange,
    onAddResult,
    onRemoveResult,
    onReorderResult,
    employeeId,
}: Props) {
    const { t } = useTheme();
    const { enabled: trainingModuleOn } = useBooleanSetting("training_module_enabled");
    const { enabled: showTrainingsInReview } = useBooleanSetting("people_review_show_trainings");
    const [editSections, setEditSections] = useState<Record<string, boolean>>({});
    const [resultDragIndex, setResultDragIndex] = useState<number | null>(null);
    const [resultDragOverIndex, setResultDragOverIndex] = useState<number | null>(null);
    const toggle = (key: string) => setEditSections((p) => ({ ...p, [key]: !p[key] }));

    const tabSx = { textTransform: "none", fontWeight: 600, fontSize: 12 } as const;

    const TAB_ITEMS: TabItem[] = useMemo(
        () => [
            { label: getString("personalInfo"), value: "0", sx: tabSx },
            { label: getString("jobInfo"), value: "1", sx: tabSx },
            { label: getString("employeeFeedback"), value: "2", sx: tabSx },
            { label: getString("managerFeedback"), value: "3", sx: tabSx },
            { label: getString("resultsAchievements"), value: "4", sx: tabSx },
            { label: getString("trainings"), value: "5", sx: tabSx },
        ],
        [getString, tabSx],
    );

    return (
        <Box
            sx={{
                mb: 3,
                border: `1px solid ${t.borderLight}`,
                borderRadius: "12px",
                overflow: "hidden",
                background: t.cardBg,
            }}
        >
            <ResponsiveTabs
                tabs={TAB_ITEMS}
                activeTab={String(dataTab)}
                onChange={(v) => onDataTabChange(Number(v))}
                tabsProps={{ sx: { borderBottom: `1px solid ${t.borderLight}` } }}
            />

            <Box sx={{ p: 3 }}>
                {dataTab === 0 && personalInfo}

                {dataTab === 1 && jobInfo}

                {dataTab === 2 && (
                    <TextSection
                        title={getString("employeeFeedback")}
                        value={employeeFeedback}
                        onChange={onEmployeeFeedbackChange}
                        editable={employeeFeedbackEditable}
                        editing={!!editSections.employeeFeedback}
                        onToggle={() => toggle("employeeFeedback")}
                        getString={getString}
                    />
                )}

                {dataTab === 3 && (
                    <TextSection
                        title={getString("managerFeedback")}
                        value={managerFeedback}
                        onChange={onManagerFeedbackChange}
                        editable={managerFeedbackEditable}
                        editing={!!editSections.managerFeedback}
                        onToggle={() => toggle("managerFeedback")}
                        getString={getString}
                    />
                )}

                {dataTab === 4 &&
                    (() => {
                        const editing = isEditable && !!editSections.results;
                        return (
                            <Box>
                                <SectionHeader
                                    title={getString("resultsAchievements")}
                                    editable={isEditable}
                                    editing={!!editSections.results}
                                    onToggle={() => toggle("results")}
                                    getString={getString}
                                />
                                {results.length > 0 ? (
                                    <Box sx={{ mb: 1.5 }}>
                                        {results.map((item, idx) => (
                                            <Stack
                                                key={`result-${idx}`}
                                                direction="row"
                                                alignItems="flex-start"
                                                spacing={0.5}
                                                onDragOver={(e) => {
                                                    if (resultDragIndex == null || resultDragIndex === idx) return;
                                                    e.preventDefault();
                                                    if (resultDragOverIndex !== idx) setResultDragOverIndex(idx);
                                                }}
                                                onDragLeave={() => {
                                                    if (resultDragOverIndex === idx) setResultDragOverIndex(null);
                                                }}
                                                onDrop={(e) => {
                                                    e.preventDefault();
                                                    if (resultDragIndex != null && resultDragIndex !== idx)
                                                        onReorderResult(resultDragIndex, idx);
                                                    setResultDragIndex(null);
                                                    setResultDragOverIndex(null);
                                                }}
                                                sx={{
                                                    mb: 0.5,
                                                    py: 0.5,
                                                    px: 0.75,
                                                    borderRadius: "6px",
                                                    "&:hover": { bgcolor: t.accent + "10" },
                                                    opacity: resultDragIndex === idx ? 0.4 : 1,
                                                    borderTop:
                                                        resultDragOverIndex === idx
                                                            ? `2px solid ${t.accent}`
                                                            : undefined,
                                                }}
                                            >
                                                {editing && (
                                                    <Tooltip title={getString("dragToReorder")}>
                                                        <Box
                                                            draggable
                                                            onDragStart={(e) => {
                                                                e.dataTransfer.effectAllowed = "move";
                                                                setResultDragIndex(idx);
                                                            }}
                                                            onDragEnd={() => {
                                                                setResultDragIndex(null);
                                                                setResultDragOverIndex(null);
                                                            }}
                                                            sx={{
                                                                display: "flex",
                                                                alignItems: "center",
                                                                cursor: "grab",
                                                                color: t.accent,
                                                                pt: "2px",
                                                                "&:active": { cursor: "grabbing" },
                                                            }}
                                                        >
                                                            <DragIndicatorIcon sx={{ fontSize: 15 }} />
                                                        </Box>
                                                    </Tooltip>
                                                )}
                                                <Typography
                                                    fontSize={12}
                                                    fontWeight={700}
                                                    color={t.accent}
                                                    sx={{ minWidth: 22, pt: "2px" }}
                                                >
                                                    {idx + 1}.
                                                </Typography>
                                                <Typography
                                                    fontSize={13}
                                                    sx={{ flex: 1, pt: "2px", wordBreak: "break-word" }}
                                                >
                                                    {item}
                                                </Typography>
                                                {editing && (
                                                    <Tooltip title={getString("deleteFact")}>
                                                        <IconButton
                                                            size="small"
                                                            onClick={() => onRemoveResult(idx)}
                                                            sx={{ p: 0.25, mt: "-2px" }}
                                                        >
                                                            <CloseIcon sx={{ fontSize: 14 }} />
                                                        </IconButton>
                                                    </Tooltip>
                                                )}
                                            </Stack>
                                        ))}
                                    </Box>
                                ) : (
                                    !editing && (
                                        <Typography fontSize={13} color={t.textMuted}>
                                            -
                                        </Typography>
                                    )
                                )}
                                {editing && (
                                    <Stack direction="row" spacing={1}>
                                        <TextField
                                            size="small"
                                            placeholder={getString("typeFactPlaceholder")}
                                            value={newResultText}
                                            onChange={(e) => onNewResultTextChange(e.target.value)}
                                            onKeyDown={(e) => {
                                                if (e.key === "Enter" && !e.shiftKey) {
                                                    e.preventDefault();
                                                    onAddResult(newResultText);
                                                }
                                            }}
                                            fullWidth
                                        />
                                        <Button
                                            variant="outlined"
                                            size="small"
                                            startIcon={<AddIcon />}
                                            onClick={() => onAddResult(newResultText)}
                                            disabled={!newResultText.trim()}
                                            sx={{ textTransform: "none", whiteSpace: "nowrap" }}
                                        >
                                            {getString("addFact")}
                                        </Button>
                                    </Stack>
                                )}
                            </Box>
                        );
                    })()}

                {dataTab === 5 &&
                    (() => {
                        const trainingsEditing = isEditable && !!editSections.trainings;
                        return (
                            <Box>
                                <SectionHeader
                                    title={getString("trainings")}
                                    editable={isEditable}
                                    editing={trainingsEditing}
                                    onToggle={() => toggle("trainings")}
                                    getString={getString}
                                />

                                {trainingModuleOn && showTrainingsInReview && employeeId && (
                                    <Box sx={{ mb: 3 }}>
                                        <EmployeeTrainingsPanel
                                            employeeId={employeeId}
                                            isEditable={trainingsEditing}
                                            getString={getString}
                                            compact
                                        />
                                    </Box>
                                )}

                                {employeeId && (
                                    <RecommendedTrainingsPanel employeeId={employeeId} isEditable={trainingsEditing} />
                                )}
                            </Box>
                        );
                    })()}
            </Box>
        </Box>
    );
}
