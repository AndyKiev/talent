import type { Mission } from "./missionApi";
import type { GetStringFn } from "../../types/getStringFn";
import ConfirmDeleteDialog from "../ui/ConfirmDeleteDialog";

interface Props {
    open: boolean;
    mission: Mission | null;
    getString: GetStringFn;
    onClose: () => void;
    onConfirm: () => void;
    isDeleting: boolean;
}

export function MissionDeleteDialog({ open, mission, getString, onClose, onConfirm, isDeleting }: Props) {
    return (
        <ConfirmDeleteDialog
            open={open}
            title={getString("deleteMission")}
            message={getString("deleteMissionConfirm")}
            itemLabel={mission?.text}
            isDeleting={isDeleting}
            onConfirm={onConfirm}
            onClose={onClose}
        />
    );
}
