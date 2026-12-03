import { useMemo, useState } from "react";
import {
    Box,
    Button,
    Chip,
    Drawer,
    FormControl,
    IconButton,
    InputLabel,
    ListSubheader,
    Menu,
    MenuItem,
    Select,
    Stack,
    TextField,
    Tooltip,
    Typography,
} from "@mui/material";
import AddIcon from "@mui/icons-material/Add";
import CloseIcon from "@mui/icons-material/Close";
import DragIndicatorIcon from "@mui/icons-material/DragIndicator";
import PlaylistAddIcon from "@mui/icons-material/PlaylistAdd";
import type { GetStringFn } from "../../../types/getStringFn";
import { useTheme } from "../../theme/useTheme";
import { InlineEditField } from "./InlineEditField";
import { FACT_KEY_IMPROVEMENT, type EmployeeFact, type EmployeeFactType } from "../employeeFactApi";
import { DragItemKind, type DraggedItem } from "./evaluationHelpers";

interface Props {
    open: boolean;
    onClose: () => void;
    getString: GetStringFn;
    facts: EmployeeFact[];
    factTypes: EmployeeFactType[];
    isEditable: boolean;
    onCreate: (typeId: number, text: string) => void;
    onEdit: (factId: number, text: string) => void;
    onChangeType: (factId: number, typeId: number) => void;
    onDelete: (fact: EmployeeFact) => void;
    setDraggedItem: (item: DraggedItem | null) => void;
    competences: { evalId: number; name: string; color: string }[];
    onFileInto: (factId: number, evalId: number) => void;
}

const kindLabelKey = (key: string) =>
    key === FACT_KEY_IMPROVEMENT ? "directionsForImprovement" : "factsAndAchievements";

export function UnlinkedFactsDrawer({
    open,
    onClose,
    getString,
    facts,
    factTypes,
    isEditable,
    onCreate,
    onEdit,
    onChangeType,
    onDelete,
    setDraggedItem,
    competences,
    onFileInto,
}: Props) {
    const { t } = useTheme();
    const [newText, setNewText] = useState("");
    const [kindId, setKindId] = useState<number | "">("");
    const [editingId, setEditingId] = useState<number | null>(null);
    const [kindMenu, setKindMenu] = useState<{ el: HTMLElement; factId: number } | null>(null);
    const [fileMenu, setFileMenu] = useState<{ el: HTMLElement; factId: number } | null>(null);

    const countByType = useMemo(() => {
        const out: Record<number, number> = {};
        for (const f of facts) {
            out[f.employee_fact_type_id] = (out[f.employee_fact_type_id] ?? 0) + 1;
        }
        return out;
    }, [facts]);

    const activeKindId =
        kindId === "" ? (factTypes.find((ft) => (countByType[ft.id] ?? 0) > 0)?.id ?? factTypes[0]?.id) : kindId;

    const visible = useMemo(() => facts.filter((f) => f.employee_fact_type_id === activeKindId), [facts, activeKindId]);

    return (
        <Drawer
            anchor="right"
            open={open}
            onClose={onClose}
            variant="persistent"
            PaperProps={{
                sx: {
                    width: { xs: "100%", sm: 420, md: 520 },
                    maxWidth: "100vw",
                    p: 2,
                    bgcolor: t.cardBg,
                },
            }}
        >
            <Stack direction="row" alignItems="center" justifyContent="space-between" mb={1}>
                <Typography fontWeight={700} fontSize={15}>
                    {getString("unlinkedFacts")}
                </Typography>
                <IconButton size="small" onClick={onClose}>
                    <CloseIcon sx={{ fontSize: 18 }} />
                </IconButton>
            </Stack>
            <Typography fontSize={12} color={t.textMuted} mb={2}>
                {getString("unlinkedFactsHint")}
            </Typography>

            <FormControl size="small" fullWidth sx={{ mb: 1.5 }}>
                <InputLabel id="unfiled-fact-kind-label">{getString("factKind")}</InputLabel>
                <Select
                    variant="outlined"
                    labelId="unfiled-fact-kind-label"
                    label={getString("factKind")}
                    value={activeKindId ?? ""}
                    onChange={(e) => setKindId(Number(e.target.value))}
                    MenuProps={{ disableScrollLock: true }}
                >
                    {factTypes.map((ft) => (
                        <MenuItem key={ft.id} value={ft.id}>
                            {`${getString(kindLabelKey(ft.key))} (${countByType[ft.id] ?? 0})`}
                        </MenuItem>
                    ))}
                </Select>
            </FormControl>

            {isEditable && (
                <Stack spacing={1} mb={2}>
                    <TextField
                        size="small"
                        placeholder={getString("typeFactPlaceholder")}
                        value={newText}
                        onChange={(e) => setNewText(e.target.value)}
                        multiline
                        minRows={2}
                        fullWidth
                    />
                    <Button
                        variant="outlined"
                        size="small"
                        startIcon={<AddIcon />}
                        disabled={!newText.trim() || activeKindId == null}
                        onClick={() => {
                            if (activeKindId == null) return;
                            onCreate(activeKindId, newText);
                            setNewText("");
                        }}
                        sx={{ textTransform: "none" }}
                    >
                        {getString("registerFact")}
                    </Button>
                </Stack>
            )}

            {visible.length === 0 ? (
                <Typography fontSize={13} color={t.textMuted}>
                    {getString("noUnlinkedFacts")}
                </Typography>
            ) : (
                <Stack spacing={0.5}>
                    {visible.map((fact, idx) => (
                        <Stack
                            key={fact.id}
                            direction="row"
                            alignItems="flex-start"
                            spacing={0.5}
                            draggable={isEditable}
                            onDragStart={(e) => {
                                e.dataTransfer.effectAllowed = "move";
                                setDraggedItem({
                                    kind:
                                        fact.employee_fact_type_key === FACT_KEY_IMPROVEMENT
                                            ? DragItemKind.Improvement
                                            : DragItemKind.Fact,
                                    evalId: null,
                                    index: idx,
                                    factId: fact.id,
                                    text: fact.text,
                                });
                            }}
                            onDragEnd={() => setDraggedItem(null)}
                            sx={{
                                py: 0.5,
                                px: 0.75,
                                borderRadius: "6px",
                                border: `1px solid ${t.borderLight}`,
                                "&:hover": { bgcolor: t.borderLight },
                            }}
                        >
                            {editingId === fact.id ? (
                                <InlineEditField
                                    initialValue={fact.text}
                                    color={t.accent}
                                    getString={getString}
                                    onSave={(text) => {
                                        onEdit(fact.id, text);
                                        setEditingId(null);
                                    }}
                                    onCancel={() => setEditingId(null)}
                                />
                            ) : (
                                <>
                                    <Box sx={{ pt: "2px", cursor: isEditable ? "grab" : "default" }}>
                                        <DragIndicatorIcon sx={{ fontSize: 14, opacity: 0.6 }} />
                                    </Box>
                                    <Typography
                                        fontSize={13}
                                        sx={{ flex: 1, pt: "2px", wordBreak: "break-word" }}
                                        onDoubleClick={() => {
                                            if (isEditable) setEditingId(fact.id);
                                        }}
                                    >
                                        {fact.text}
                                    </Typography>
                                    <Tooltip
                                        title={getString(
                                            isEditable ? "changeFactType" : kindLabelKey(fact.employee_fact_type_key),
                                        )}
                                    >
                                        <Chip
                                            size="small"
                                            label={getString(kindLabelKey(fact.employee_fact_type_key))}
                                            onClick={
                                                isEditable
                                                    ? (e) => setKindMenu({ el: e.currentTarget, factId: fact.id })
                                                    : undefined
                                            }
                                            sx={{ height: 20, fontSize: 10, maxWidth: 160 }}
                                        />
                                    </Tooltip>
                                    {isEditable && competences.length > 0 && (
                                        <Tooltip title={getString("fileIntoCompetence")}>
                                            <IconButton
                                                size="small"
                                                onClick={(e) => setFileMenu({ el: e.currentTarget, factId: fact.id })}
                                                sx={{ p: 0.25 }}
                                            >
                                                <PlaylistAddIcon sx={{ fontSize: 16 }} />
                                            </IconButton>
                                        </Tooltip>
                                    )}
                                    {isEditable && (
                                        <Tooltip title={getString("deleteFact")}>
                                            <IconButton size="small" onClick={() => onDelete(fact)} sx={{ p: 0.25 }}>
                                                <CloseIcon sx={{ fontSize: 14 }} />
                                            </IconButton>
                                        </Tooltip>
                                    )}
                                </>
                            )}
                        </Stack>
                    ))}
                </Stack>
            )}

            <Menu
                open={kindMenu != null}
                anchorEl={kindMenu?.el ?? null}
                onClose={() => setKindMenu(null)}
                disableScrollLock
            >
                {factTypes.map((ft) => (
                    <MenuItem
                        key={ft.id}
                        onClick={() => {
                            if (kindMenu) onChangeType(kindMenu.factId, ft.id);
                            setKindMenu(null);
                        }}
                    >
                        {getString(kindLabelKey(ft.key))}
                    </MenuItem>
                ))}
            </Menu>

            <Menu
                open={fileMenu != null}
                anchorEl={fileMenu?.el ?? null}
                onClose={() => setFileMenu(null)}
                disableScrollLock
            >
                <ListSubheader sx={{ lineHeight: 1.6, py: 0.5, fontSize: 11 }}>
                    {getString(
                        kindLabelKey(facts.find((f) => f.id === fileMenu?.factId)?.employee_fact_type_key ?? ""),
                    )}
                </ListSubheader>
                {competences.map((c) => (
                    <MenuItem
                        key={c.evalId}
                        onClick={() => {
                            if (fileMenu) onFileInto(fileMenu.factId, c.evalId);
                            setFileMenu(null);
                        }}
                    >
                        <Box
                            sx={{
                                width: 8,
                                height: 8,
                                borderRadius: "50%",
                                bgcolor: c.color,
                                mr: 1,
                                flexShrink: 0,
                            }}
                        />
                        {c.name}
                    </MenuItem>
                ))}
            </Menu>
        </Drawer>
    );
}
