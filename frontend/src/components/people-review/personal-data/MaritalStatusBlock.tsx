import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import {
    Button,
    Dialog,
    DialogActions,
    DialogContent,
    DialogTitle,
    FormControl,
    InputLabel,
    MenuItem,
    Select,
    Stack,
} from "@mui/material";
import FavoriteBorderOutlinedIcon from "@mui/icons-material/FavoriteBorderOutlined";
import { patchEmployeePersonalData, type MaritalStatus } from "../peopleReviewApi";
import { PersonSex, sexKeySuffix, sexShortLabelKey } from "../../admin/persons/personApi";
import type { GetStringFn } from "../../../types/getStringFn";
import { useTheme } from "../../theme/useTheme";
import { FactItem } from "../evaluation/FactItem";

const maritalWordKey = (sex: PersonSex, marital: MaritalStatus): string => {
    const suffix = sexKeySuffix(sex);
    return marital === "married" ? `maritalMarried${suffix}` : `maritalNotMarried${suffix}`;
};

export default function MaritalStatusBlock({
    employeeId,
    sex,
    maritalStatus,
    isEditable,
    getString,
    onError,
    onSaved,
}: {
    employeeId: number;
    sex: PersonSex | null;
    maritalStatus: MaritalStatus | null;
    isEditable: boolean;
    getString: GetStringFn;
    onError?: (message: string) => void;
    onSaved?: () => Promise<void> | void;
}) {
    const { t } = useTheme();
    const [open, setOpen] = useState(false);
    const [draftSex, setDraftSex] = useState<PersonSex | "">("");
    const [draftMarital, setDraftMarital] = useState<MaritalStatus | "">("");

    const openDialog = () => {
        setDraftSex(sex ?? "");
        setDraftMarital(maritalStatus ?? "");
        setOpen(true);
    };

    const mut = useMutation({
        mutationFn: () =>
            patchEmployeePersonalData(employeeId, {
                sex: draftSex || null,
                marital_status: draftMarital || null,
            }),
        onSuccess: async () => {
            await onSaved?.();
            setOpen(false);
        },
        onError: (err: Error) => onError?.(err.message),
    });

    const sexShort = sex ? getString(sexShortLabelKey(sex)) : null;
    const maritalWord = sex && maritalStatus ? getString(maritalWordKey(sex, maritalStatus)) : null;
    const display = [sexShort, maritalWord].filter(Boolean).join(" - ");

    if (!isEditable && !display) return null;

    return (
        <>
            <FactItem
                icon={<FavoriteBorderOutlinedIcon sx={{ fontSize: 18, color: t.textMuted }} />}
                label={getString("maritalStatus")}
                value={display || "-"}
                onEdit={isEditable ? openDialog : undefined}
                editTitle={getString("editMaritalStatus")}
            />

            <Dialog open={open} onClose={() => setOpen(false)} maxWidth="xs" fullWidth>
                <DialogTitle>{getString("editMaritalStatus")}</DialogTitle>
                <DialogContent>
                    <Stack spacing={2} sx={{ mt: 1 }}>
                        <FormControl size="small" fullWidth>
                            <InputLabel id="sex-label">{getString("sex")}</InputLabel>
                            <Select
                                variant="outlined"
                                labelId="sex-label"
                                label={getString("sex")}
                                value={draftSex}
                                onChange={(e) => setDraftSex(e.target.value as PersonSex)}
                            >
                                <MenuItem value={PersonSex.Male}>{getString("sexMale")}</MenuItem>
                                <MenuItem value={PersonSex.Female}>{getString("sexFemale")}</MenuItem>
                            </Select>
                        </FormControl>

                        <FormControl size="small" fullWidth disabled={!draftSex}>
                            <InputLabel id="marital-label">{getString("maritalStatus")}</InputLabel>
                            <Select
                                variant="outlined"
                                labelId="marital-label"
                                label={getString("maritalStatus")}
                                value={draftMarital}
                                onChange={(e) => setDraftMarital(e.target.value as MaritalStatus)}
                            >
                                <MenuItem value="married">
                                    {draftSex ? getString(maritalWordKey(draftSex, "married")) : ""}
                                </MenuItem>
                                <MenuItem value="not_married">
                                    {draftSex ? getString(maritalWordKey(draftSex, "not_married")) : ""}
                                </MenuItem>
                            </Select>
                        </FormControl>
                    </Stack>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setOpen(false)} disabled={mut.isPending}>
                        {getString("cancel")}
                    </Button>
                    <Button variant="contained" onClick={() => mut.mutate()} disabled={mut.isPending || !draftSex}>
                        {getString("save")}
                    </Button>
                </DialogActions>
            </Dialog>
        </>
    );
}
