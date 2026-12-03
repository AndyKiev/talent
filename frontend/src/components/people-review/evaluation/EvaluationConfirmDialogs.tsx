import { type Dispatch, type SetStateAction } from "react";
import {
    Button,
    Dialog,
    DialogActions,
    DialogContent,
    DialogContentText,
    DialogTitle,
    Stack,
    Typography,
} from "@mui/material";
import type { GetStringFn } from "../../../types/getStringFn";
import { useTheme } from "../../theme/useTheme";
import type { PendingMove, PendingFlip, DimensionSide } from "./evaluationHelpers";
import {
    dimensionSideLabelKey,
    dimensionSideFlipKey,
    dragItemTitleKey,
    dragItemConfirmKey,
    DragItemKind,
} from "./evaluationHelpers";

interface Props {
    getString: GetStringFn;
    pendingMove: PendingMove | null;
    setPendingMove: Dispatch<SetStateAction<PendingMove | null>>;
    moveFact: (fromEvalId: number, index: number, toEvalId: number) => void;
    moveImprovement: (fromEvalId: number, index: number, toEvalId: number) => void;
    linkFromPoolById: (factId: number, toEvalId: number) => void;
    setActiveTab: Dispatch<SetStateAction<number>>;
    pendingFlip: PendingFlip | null;
    setPendingFlip: Dispatch<SetStateAction<PendingFlip | null>>;
    confirmFlip: () => void;
    pendingSummaryReconcile: { key: string; name: string; side: DimensionSide }[] | null;
    setPendingSummaryReconcile: Dispatch<SetStateAction<{ key: string; name: string; side: DimensionSide }[] | null>>;
    confirmSummaryReconcile: () => void;
}

export function EvaluationConfirmDialogs({
    getString,
    pendingMove,
    setPendingMove,
    moveFact,
    moveImprovement,
    linkFromPoolById,
    setActiveTab,
    pendingFlip,
    setPendingFlip,
    confirmFlip,
    pendingSummaryReconcile,
    setPendingSummaryReconcile,
    confirmSummaryReconcile,
}: Props) {
    const { t } = useTheme();

    return (
        <>
            <Dialog open={pendingMove != null} onClose={() => setPendingMove(null)} maxWidth="xs" fullWidth>
                <DialogTitle>{pendingMove && getString(dragItemTitleKey(pendingMove.kind))}</DialogTitle>
                <DialogContent>
                    <DialogContentText sx={{ mb: 1 }}>
                        {pendingMove && getString(dragItemConfirmKey(pendingMove.kind), { target: pendingMove.toName })}
                    </DialogContentText>
                    {pendingMove && (
                        <Typography
                            fontSize={13}
                            sx={{ fontStyle: "italic", color: t.textMuted, wordBreak: "break-word" }}
                        >
                            «{pendingMove.text}»
                        </Typography>
                    )}
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setPendingMove(null)} sx={{ textTransform: "none" }}>
                        {getString("cancel")}
                    </Button>
                    <Button
                        variant="contained"
                        onClick={() => {
                            if (pendingMove) {
                                if (pendingMove.fromEvalId == null) {
                                    linkFromPoolById(pendingMove.factId, pendingMove.toEvalId);
                                } else if (pendingMove.kind === DragItemKind.Improvement) {
                                    moveImprovement(pendingMove.fromEvalId, pendingMove.index, pendingMove.toEvalId);
                                } else {
                                    moveFact(pendingMove.fromEvalId, pendingMove.index, pendingMove.toEvalId);
                                }
                                setActiveTab(pendingMove.toTabIndex);
                            }
                            setPendingMove(null);
                        }}
                        sx={{ textTransform: "none" }}
                    >
                        {getString("move")}
                    </Button>
                </DialogActions>
            </Dialog>

            <Dialog open={pendingFlip != null} onClose={() => setPendingFlip(null)} maxWidth="xs" fullWidth>
                <DialogTitle>{getString("flipCompetenceTitle")}</DialogTitle>
                <DialogContent>
                    <DialogContentText>
                        {pendingFlip &&
                            getString(dimensionSideFlipKey(pendingFlip.side), { competence: pendingFlip.name })}
                    </DialogContentText>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setPendingFlip(null)} sx={{ textTransform: "none" }}>
                        {getString("cancel")}
                    </Button>
                    <Button
                        variant="contained"
                        color="error"
                        onClick={() => {
                            void confirmFlip();
                        }}
                        sx={{ textTransform: "none" }}
                    >
                        {getString("flipCompetenceConfirm")}
                    </Button>
                </DialogActions>
            </Dialog>

            <Dialog
                open={pendingSummaryReconcile != null}
                onClose={() => setPendingSummaryReconcile(null)}
                maxWidth="xs"
                fullWidth
            >
                <DialogTitle>{getString("reconcileSummaryTitle")}</DialogTitle>
                <DialogContent>
                    <DialogContentText sx={{ mb: 1 }}>{getString("reconcileSummaryBody")}</DialogContentText>
                    <Stack spacing={0.5} sx={{ mt: 1 }}>
                        {pendingSummaryReconcile?.map((m) => (
                            <Typography
                                key={`${m.side}-${m.key}`}
                                fontSize={13}
                                fontWeight={600}
                                sx={{ wordBreak: "break-word" }}
                            >
                                - {m.name} - {getString(dimensionSideLabelKey(m.side))}
                            </Typography>
                        ))}
                    </Stack>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setPendingSummaryReconcile(null)} sx={{ textTransform: "none" }}>
                        {getString("cancel")}
                    </Button>
                    <Button
                        variant="contained"
                        color="error"
                        onClick={confirmSummaryReconcile}
                        sx={{ textTransform: "none" }}
                    >
                        {getString("reconcileSummaryConfirm")}
                    </Button>
                </DialogActions>
            </Dialog>
        </>
    );
}
