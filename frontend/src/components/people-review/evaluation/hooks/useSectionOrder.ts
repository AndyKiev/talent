import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useJsonSetting } from "../../../../hooks/useAppSetting";
import { setUserSetting } from "../../../user_settings/userSettingsApi";
import { EFFECTIVE_SETTINGS_QK, USER_SETTINGS_EFFECTIVE_QK } from "../../../../utils/queryKeys";
import { EvaluationSection, SECTION_ORDER_SETTING_KEY, normalizeSectionOrder } from "../sectionOrder";

interface Args {
    onError: (message: string) => void;
}

export function useSectionOrder({ onError }: Args) {
    const qc = useQueryClient();
    const { value } = useJsonSetting(SECTION_ORDER_SETTING_KEY);

    const [reorderMode, setReorderMode] = useState(false);

    const [localOrder, setLocalOrder] = useState<EvaluationSection[] | null>(null);
    const order = localOrder ?? normalizeSectionOrder(value);

    const saveMut = useMutation({
        mutationFn: setUserSetting,
        onSuccess: async () => {
            await qc.invalidateQueries({ queryKey: USER_SETTINGS_EFFECTIVE_QK });
            await qc.invalidateQueries({ queryKey: EFFECTIVE_SETTINGS_QK });
            setLocalOrder(null);
        },
        onError: (err: Error) => onError(err.message),
    });

    const setOrder = (next: EvaluationSection[]) => {
        setLocalOrder(next);
        saveMut.mutate({ key: SECTION_ORDER_SETTING_KEY, value: next });
    };

    return { order, setOrder, reorderMode, setReorderMode, saving: saveMut.isPending };
}
