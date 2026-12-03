import { axiosInstance } from "./axiosInstance";
import type { MutationResponse } from "../types/mutationResponse";

export interface CrudApi<T, TCreate, TUpdate, TListParams extends object> {
    fetchAll: (params?: TListParams) => Promise<T[]>;
    fetchList: () => Promise<T[]>;
    create: (body: TCreate) => Promise<MutationResponse<T>>;
    update: (args: { id: number; data: TUpdate }) => Promise<MutationResponse<T>>;
    remove: (id: number) => Promise<MutationResponse<null>>;
}

export function createCrudApi<T, TCreate, TUpdate, TListParams extends object = Record<string, never>>(
    base: string,
): CrudApi<T, TCreate, TUpdate, TListParams> {
    return {
        fetchAll: async (params?: TListParams): Promise<T[]> => {
            const res = await axiosInstance.get<T[]>(base, { params });
            return res.data ?? [];
        },
        fetchList: async (): Promise<T[]> => {
            const res = await axiosInstance.get<T[]>(base);
            return res.data ?? [];
        },
        create: async (body: TCreate): Promise<MutationResponse<T>> => {
            const res = await axiosInstance.post<MutationResponse<T>>(base, body);
            return res.data;
        },
        update: async ({ id, data }: { id: number; data: TUpdate }): Promise<MutationResponse<T>> => {
            const res = await axiosInstance.patch<MutationResponse<T>>(`${base}/${id}`, data);
            return res.data;
        },
        remove: async (id: number): Promise<MutationResponse<null>> => {
            const res = await axiosInstance.delete<MutationResponse<null>>(`${base}/${id}`);
            return res.data;
        },
    };
}
