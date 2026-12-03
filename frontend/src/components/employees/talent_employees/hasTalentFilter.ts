import type { GetStringFn } from "../../../types/getStringFn";

export enum HasTalentFilter {
    Yes = "yes",
    No = "no",
    All = "all",
}

export const HAS_TALENT_FILTERS = [HasTalentFilter.Yes, HasTalentFilter.No, HasTalentFilter.All];

const LABEL_KEY: Record<HasTalentFilter, string> = {
    [HasTalentFilter.Yes]: "yes",
    [HasTalentFilter.No]: "no",
    [HasTalentFilter.All]: "all",
};

export const hasTalentLabel = (v: HasTalentFilter, getString: GetStringFn) => getString(LABEL_KEY[v]);

export const hasTalentParam = (v: HasTalentFilter): boolean | undefined =>
    v === HasTalentFilter.All ? undefined : v === HasTalentFilter.Yes;
