import type { GetStringFn } from "../../../../types/getStringFn";

export enum TypePaletteSort {
    NAME = "name",
    USAGE = "usage",
}

const LABEL_KEY: Record<TypePaletteSort, string> = {
    [TypePaletteSort.NAME]: "deptTypeOrgSortName",
    [TypePaletteSort.USAGE]: "deptTypeOrgSortUsage",
};

export const typePaletteSortLabel = (sort: TypePaletteSort, getString: GetStringFn): string =>
    getString(LABEL_KEY[sort]);

export enum TypePaletteUsage {
    ALL = "all",
    USED = "used",
    UNUSED = "unused",
}

const USAGE_LABEL_KEY: Record<TypePaletteUsage, string> = {
    [TypePaletteUsage.ALL]: "deptTypeOrgUsageAll",
    [TypePaletteUsage.USED]: "deptTypeOrgUsageUsed",
    [TypePaletteUsage.UNUSED]: "deptTypeOrgUsageUnused",
};

export const typePaletteUsageLabel = (usage: TypePaletteUsage, getString: GetStringFn): string =>
    getString(USAGE_LABEL_KEY[usage]);
