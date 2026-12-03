import { useMutation, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "../../api/axiosInstance";
import { BASE_URL } from "../../utils/eNums";
import { updateEmployee, deleteEmployee, type Employee, type EmployeeUpdate } from "./employeeApi";
import { updatePerson, type PersonUpdate } from "../admin/persons/personApi";
import { createTalentAudit, createTalentAuditJob } from "./talent_audit/talentAuditApi";
import useString from "../../hooks/useString";
import { PERSON_QK } from "../../utils/queryKeys";
import type { EmployeeWithActivationPayload, EmployeeCreateResult } from "./EmployeeCreateDialog";

const TALENT_DEFAULT_STATUS_ID = 1;

type Snackbar = { open: boolean; message: string; severity: "success" | "error" };

export const EMPLOYEES_QK = ["employees"] as const;
export const SCOPE_DEPARTMENTS_QK = ["employees", "scope_departments"] as const;

interface Props {
    setSnackbar: (s: Snackbar) => void;
    onCreateSuccess?: () => void;
    onUpdateSuccess?: () => void;
    onDeleteSuccess?: () => void;
    onDeleteError?: () => void;
}

const createEmployeeWithActivation = async (payload: EmployeeWithActivationPayload): Promise<EmployeeCreateResult> => {
    const { talent_jobs, ...employeeFields } = payload;

    const res = await axiosInstance.post<Employee>(`${BASE_URL}/employees/with_activation`, employeeFields);
    const employee = res.data;

    let talentError: string | null = null;
    if (talent_jobs && talent_jobs.length > 0) {
        try {
            const auditRes = await createTalentAudit({
                employee_id: employee.id,
                status_id: TALENT_DEFAULT_STATUS_ID,
            });
            const auditId = auditRes.data.id;
            for (const tj of talent_jobs) {
                await createTalentAuditJob({
                    talent_audit_id: auditId,
                    target_job_id: tj.target_job_id,
                    status_id: TALENT_DEFAULT_STATUS_ID,
                    talent_status_period_link_id: tj.talent_status_period_link_id,
                });
            }
        } catch (err) {
            talentError = (err as Error).message;
        }
    }

    return { employee, talentError };
};

export function useEmployeeMutations({
    setSnackbar,
    onCreateSuccess,
    onUpdateSuccess,
    onDeleteSuccess,
    onDeleteError,
}: Props) {
    const qc = useQueryClient();
    const getString = useString();

    const invalidate = async () => {
        await qc.invalidateQueries({ queryKey: EMPLOYEES_QK });
        await qc.invalidateQueries({ queryKey: PERSON_QK });
    };

    const createMutation = useMutation({
        mutationFn: createEmployeeWithActivation,
        onSuccess: async ({ talentError }) => {
            await invalidate();
            if (talentError) {
                setSnackbar({
                    open: true,
                    message: getString("employeeCreatedTalentFailed", { error: talentError }),
                    severity: "error",
                });
            } else {
                setSnackbar({
                    open: true,
                    message: getString("employeeCreated") || "Employee created successfully",
                    severity: "success",
                });
            }
            onCreateSuccess?.();
        },
        onError: (err: Error) => {
            setSnackbar({ open: true, message: err.message, severity: "error" });
        },
    });

    const updateMutation = useMutation({
        mutationFn: async ({
            id,
            data,
            personId,
            personData,
        }: {
            id: number;
            data: EmployeeUpdate;
            personId?: number | null;
            personData?: PersonUpdate;
        }) => {
            if (personId && personData) {
                await updatePerson({ id: personId, data: personData });
            }
            return updateEmployee({ id, data });
        },
        onSuccess: async () => {
            await invalidate();
            setSnackbar({
                open: true,
                message: getString("employeeUpdated") || "Employee updated successfully",
                severity: "success",
            });
            onUpdateSuccess?.();
        },
        onError: (err: Error) => {
            setSnackbar({ open: true, message: err.message, severity: "error" });
        },
    });

    const deleteMutation = useMutation({
        mutationFn: ({ id, force }: { id: number; force?: boolean }) => deleteEmployee(id, force ?? false),
        onSuccess: async (res) => {
            await invalidate();
            setSnackbar({ open: true, message: res.detail, severity: "success" });
            onDeleteSuccess?.();
        },
        onError: (err: Error) => {
            setSnackbar({ open: true, message: err.message, severity: "error" });
            onDeleteError?.();
        },
    });

    return { createMutation, updateMutation, deleteMutation };
}
