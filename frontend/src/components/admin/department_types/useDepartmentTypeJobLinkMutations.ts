import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
    createDepartmentTypeJobLink,
    updateDepartmentTypeJobLink,
    deleteDepartmentTypeJobLink,
} from "./departmentTypeJobLinkApi";
import { DEPARTMENT_TYPE_QK, JOB_QK } from "../../../utils/queryKeys.ts";

type Snackbar = { open: boolean; message: string; severity: "success" | "error" };

const JOB_SIDE_KEYS = [JOB_QK, ["department_type_job_links"]] as const;

export const deptTypeJobsQK = (departmentTypeId: number) => ["department_type_jobs", departmentTypeId] as const;

interface Props {
    setSnackbar: (s: Snackbar) => void;
    onCreateSuccess?: () => void;
    onUpdateSuccess?: () => void;
    onDeleteSuccess?: () => void;
}

export function useDepartmentTypeJobLinkMutations({
    setSnackbar,
    onCreateSuccess,
    onUpdateSuccess,
    onDeleteSuccess,
}: Props) {
    const qc = useQueryClient();

    const createLinkMutation = useMutation({
        mutationFn: createDepartmentTypeJobLink,
        onSuccess: async (res, variables) => {
            await Promise.all([
                qc.invalidateQueries({
                    queryKey: deptTypeJobsQK(variables.department_type_id),
                }),
                qc.invalidateQueries({ queryKey: DEPARTMENT_TYPE_QK }),
                ...JOB_SIDE_KEYS.map((queryKey) => qc.invalidateQueries({ queryKey })),
            ]);
            setSnackbar({ open: true, message: res.detail, severity: "success" });
            onCreateSuccess?.();
        },
        onError: (err: Error) => {
            setSnackbar({ open: true, message: err.message, severity: "error" });
        },
    });

    const updateLinkMutation = useMutation({
        mutationFn: updateDepartmentTypeJobLink,
        onSuccess: async (res) => {
            await Promise.all([
                qc.invalidateQueries({ queryKey: ["department_type_jobs"] }),
                ...JOB_SIDE_KEYS.map((queryKey) => qc.invalidateQueries({ queryKey })),
            ]);
            setSnackbar({ open: true, message: res.detail, severity: "success" });
            onUpdateSuccess?.();
        },
        onError: (err: Error) => {
            setSnackbar({ open: true, message: err.message, severity: "error" });
        },
    });

    const deleteLinkMutation = useMutation({
        mutationFn: ({ linkId }: { linkId: number; departmentTypeId: number }) => deleteDepartmentTypeJobLink(linkId),
        onSuccess: async (res, variables) => {
            await Promise.all([
                qc.invalidateQueries({
                    queryKey: deptTypeJobsQK(variables.departmentTypeId),
                }),
                qc.invalidateQueries({ queryKey: DEPARTMENT_TYPE_QK }),
                ...JOB_SIDE_KEYS.map((queryKey) => qc.invalidateQueries({ queryKey })),
                qc.invalidateQueries({ queryKey: ["headcount_calc"] }),
                qc.invalidateQueries({ queryKey: ["headcount_targets"] }),
                qc.invalidateQueries({ queryKey: ["headcount_target_count_by_link"] }),
            ]);
            setSnackbar({ open: true, message: res.detail, severity: "success" });
            onDeleteSuccess?.();
        },
        onError: (err: Error) => {
            setSnackbar({ open: true, message: err.message, severity: "error" });
        },
    });

    return { createLinkMutation, updateLinkMutation, deleteLinkMutation };
}
