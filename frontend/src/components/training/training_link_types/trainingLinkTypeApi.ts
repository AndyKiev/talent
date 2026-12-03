import { axiosInstance } from "../../../api/axiosInstance";
import { BASE_URL } from "../../../utils/eNums.ts";

const BASE = `${BASE_URL}/training_link_types`;

export interface TrainingLinkType {
    id: number;
    key: string;
    description: string | null;
    created_at: string;
}

export const fetchTrainingLinkTypes = async (): Promise<TrainingLinkType[]> => {
    const res = await axiosInstance.get<TrainingLinkType[]>(BASE);
    return res.data ?? [];
};
