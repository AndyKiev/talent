import { useQuery } from "@tanstack/react-query";
import { Alert } from "@mui/material";
import { fetchTargetCountByLink } from "../../employees/headcount_plan/headcountPlanApi";
import { HEADCOUNT_TARGET_COUNT_BY_LINK_QK } from "../../../utils/queryKeys";
import { useBooleanSetting } from "../../../hooks/useAppSetting";
import type { GetStringFn } from "../../../types/getStringFn";
import ConfirmDeleteDialog from "../../ui/ConfirmDeleteDialog";

interface Props {
    open: boolean;
    linkId: number;
    jobName: string;
    message?: string;
    getString: GetStringFn;
    onClose: () => void;
    onConfirm: () => void;
    isPending: boolean;
}

export function DepartmentTypeJobLinkDeleteDialog({
    open,
    linkId,
    jobName,
    message,
    getString,
    onClose,
    onConfirm,
    isPending,
}: Props) {
    const { enabled: headcountOn } = useBooleanSetting("headcount_plan_enabled");

    const { data: targetCount } = useQuery({
        queryKey: HEADCOUNT_TARGET_COUNT_BY_LINK_QK(linkId),
        queryFn: () => fetchTargetCountByLink(linkId),
        enabled: open && headcountOn,
    });

    const count = targetCount?.count ?? 0;

    return (
        <ConfirmDeleteDialog
            open={open}
            title={getString("removeLink")}
            message={message ?? getString("removeJobLinkConfirm", { jobName })}
            isDeleting={isPending}
            onConfirm={onConfirm}
            onClose={onClose}
            children={
                count > 0 ? (
                    <Alert severity="warning">{getString("planRowsCascadeWarning", { count })}</Alert>
                ) : undefined
            }
        />
    );
}
