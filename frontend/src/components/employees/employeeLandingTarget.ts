import { useIntegerSetting } from "../../hooks/useAppSetting";

export const EMPLOYEE_SELECT_TARGET_KEY = "employee_select_target";

export const EMPLOYEE_SELECT_TARGET_DEFAULT = 1;

export const EMPLOYEE_SELECT_TARGET_SEGMENT: Record<number, string> = {
    1: "summary",
    2: "events",
    3: "career_history",
};

export const EMPLOYEE_SELECT_TARGET_OPTIONS: { value: string; labelKey: string }[] = [
    { value: "1", labelKey: "summary" },
    { value: "2", labelKey: "events" },
    { value: "3", labelKey: "careerHistory" },
];

export function useEmployeeLandingSegment(): { segment: string; isLoading: boolean } {
    const { value, isLoading } = useIntegerSetting(EMPLOYEE_SELECT_TARGET_KEY, EMPLOYEE_SELECT_TARGET_DEFAULT);
    const segment =
        EMPLOYEE_SELECT_TARGET_SEGMENT[value] ?? EMPLOYEE_SELECT_TARGET_SEGMENT[EMPLOYEE_SELECT_TARGET_DEFAULT];
    return { segment, isLoading };
}
