import { useState, type Dispatch, type SetStateAction } from "react";
import { Box, Chip, FormControl, IconButton, MenuItem, Select, Stack, Tooltip, Typography } from "@mui/material";
import CakeOutlinedIcon from "@mui/icons-material/CakeOutlined";
import EditOutlinedIcon from "@mui/icons-material/EditOutlined";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import LanguageOutlinedIcon from "@mui/icons-material/LanguageOutlined";
import type { GetStringFn } from "../../../types/getStringFn";
import { useTheme } from "../../theme/useTheme";
import { formatDate } from "../../../utils/date";
import type { LanguageLevel, Sex, MaritalStatus } from "../peopleReviewApi";
import { FOREIGN_LANGUAGES } from "./evaluationHelpers";
import { FactItem } from "./FactItem";
import EducationBlock from "../education/EducationBlock";
import ChildrenBlock from "../children/ChildrenBlock";
import MaritalStatusBlock from "../personal-data/MaritalStatusBlock";

interface Props {
    employeeId: number | undefined;
    isEditable: boolean;
    getString: GetStringFn;
    birthDate: string | null | undefined;
    employeeAge: number | null;
    showEdit: boolean;
    onEditBirth: () => void;
    sex: Sex | null;
    maritalStatus: MaritalStatus | null;
    langLevels: LanguageLevel[];
    langSel: Record<string, number | null>;
    setLangSel: Dispatch<SetStateAction<Record<string, number | null>>>;
    onSuccess: (message: string) => void;
    onError: (message: string) => void;
    onSaved: () => Promise<void> | void;
}

export function PersonalInfoPanel({
    employeeId,
    isEditable,
    getString,
    birthDate,
    employeeAge,
    showEdit,
    onEditBirth,
    sex,
    maritalStatus,
    langLevels,
    langSel,
    setLangSel,
    onSuccess,
    onError,
    onSaved,
}: Props) {
    const { t } = useTheme();
    const [editingLang, setEditingLang] = useState<string | null>(null);

    const translatedOr = (key: string, fallback: string) => {
        const v = getString(key);
        return v && v !== key ? v : fallback;
    };
    const langLevelLabel = (code: string, fallback: string) => translatedOr(`langLevelLabel${code}`, fallback);
    const langLevelHint = (code: string, fallback: string) => translatedOr(`langLevelHint${code}`, fallback);

    return (
        <Box
            sx={{
                display: "grid",
                gap: 3,
                alignItems: "start",
                gridTemplateColumns: { xs: "1fr", sm: "repeat(2, 1fr)", lg: "repeat(4, 1fr)" },
            }}
        >
            <Box sx={{ minWidth: 0 }}>
                <Stack spacing={1.5}>
                    <FactItem
                        icon={<CakeOutlinedIcon sx={{ fontSize: 18, color: t.textMuted }} />}
                        label={getString("birthDate")}
                        value={
                            <>
                                {formatDate(birthDate ?? null)}
                                {employeeAge !== null && ` - ${getString("yearsOld", { age: employeeAge })}`}
                            </>
                        }
                        onEdit={showEdit ? onEditBirth : undefined}
                        editTitle={getString("editBirthDate")}
                    />
                    {employeeId && (
                        <MaritalStatusBlock
                            employeeId={employeeId}
                            sex={sex}
                            maritalStatus={maritalStatus}
                            isEditable={isEditable}
                            getString={getString}
                            onError={onError}
                            onSaved={onSaved}
                        />
                    )}
                </Stack>
            </Box>

            {employeeId && (
                <Box sx={{ minWidth: 0 }}>
                    <EducationBlock
                        employeeId={employeeId}
                        getString={getString}
                        isEditable={isEditable}
                        onSuccess={onSuccess}
                        onError={onError}
                    />
                </Box>
            )}

            {employeeId && (
                <Box sx={{ minWidth: 0 }}>
                    <ChildrenBlock
                        employeeId={employeeId}
                        getString={getString}
                        isEditable={isEditable}
                        onSuccess={onSuccess}
                        onError={onError}
                    />
                </Box>
            )}

            <Box sx={{ minWidth: 0 }}>
                <Stack direction="row" alignItems="center" spacing={0.75} sx={{ mb: 1 }}>
                    <LanguageOutlinedIcon sx={{ fontSize: 17 }} />
                    <Typography variant="subtitle2" fontWeight={700}>
                        {getString("foreignLanguages")}
                    </Typography>
                    {isEditable && (
                        <Tooltip title={getString("foreignLanguagesHint")} placement="top">
                            <InfoOutlinedIcon sx={{ fontSize: 15, color: t.textMuted, cursor: "help" }} />
                        </Tooltip>
                    )}
                </Stack>
                <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, alignItems: "flex-start" }}>
                    {FOREIGN_LANGUAGES.map(({ key, labelKey }) => {
                        const selId = langSel[key] ?? null;
                        const selected = langLevels.find((l) => l.id === selId);
                        const chipLabel = selected
                            ? langLevelLabel(selected.code, selected.label)
                                ? `${selected.code} - ${langLevelLabel(selected.code, selected.label)}`
                                : selected.code
                            : "-";
                        return (
                            <Stack key={key} spacing={0.25} alignItems="flex-start">
                                <Typography variant="caption" color={t.textMuted} sx={{ lineHeight: 1.1 }}>
                                    {getString(labelKey)}
                                </Typography>
                                {editingLang === key ? (
                                    <FormControl size="small" sx={{ width: 190 }}>
                                        <Select
                                            variant="outlined"
                                            defaultOpen
                                            value={selId == null ? "" : String(selId)}
                                            disabled={!isEditable}
                                            onChange={(e) => {
                                                const v = e.target.value;
                                                setLangSel((prev) => ({ ...prev, [key]: v === "" ? null : Number(v) }));
                                                setEditingLang(null);
                                            }}
                                            onClose={() => setEditingLang(null)}
                                            sx={{
                                                height: 24,
                                                fontSize: 13,
                                                "& .MuiSelect-select": { py: 0, display: "flex", alignItems: "center" },
                                            }}
                                            renderValue={() => {
                                                if (!selected) return "";
                                                const label = langLevelLabel(selected.code, selected.label);
                                                return label ? `${selected.code} - ${label}` : selected.code;
                                            }}
                                        >
                                            <MenuItem value="">
                                                <em>-</em>
                                            </MenuItem>
                                            {langLevels.map((l) => {
                                                const label = langLevelLabel(l.code, l.label);
                                                const hint = langLevelHint(l.code, l.hint);
                                                return (
                                                    <MenuItem key={l.id} value={String(l.id)}>
                                                        <Stack
                                                            direction="row"
                                                            alignItems="center"
                                                            spacing={1}
                                                            sx={{ width: "100%" }}
                                                        >
                                                            <span>
                                                                {l.code}
                                                                {label ? ` - ${label}` : ""}
                                                            </span>
                                                            {hint && (
                                                                <Tooltip title={hint} placement="top" arrow>
                                                                    <InfoOutlinedIcon
                                                                        fontSize="small"
                                                                        sx={{
                                                                            ml: "auto",
                                                                            color: t.textMuted,
                                                                            cursor: "help",
                                                                        }}
                                                                        onClick={(e) => e.stopPropagation()}
                                                                    />
                                                                </Tooltip>
                                                            )}
                                                        </Stack>
                                                    </MenuItem>
                                                );
                                            })}
                                        </Select>
                                    </FormControl>
                                ) : (
                                    <Stack direction="row" spacing={0.5} alignItems="center">
                                        <Chip
                                            size="small"
                                            label={chipLabel}
                                            sx={{
                                                fontWeight: 700,
                                                fontSize: 12,
                                                bgcolor: `${t.accent}18`,
                                                color: t.accent,
                                            }}
                                        />
                                        {isEditable && (
                                            <Tooltip title={getString("edit")} placement="top">
                                                <IconButton
                                                    size="small"
                                                    onClick={() => setEditingLang(key)}
                                                    sx={{ p: 0.2 }}
                                                >
                                                    <EditOutlinedIcon sx={{ fontSize: 14 }} />
                                                </IconButton>
                                            </Tooltip>
                                        )}
                                    </Stack>
                                )}
                            </Stack>
                        );
                    })}
                </Box>
            </Box>
        </Box>
    );
}
