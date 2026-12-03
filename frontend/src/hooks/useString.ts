import { useMemo } from "react";
import { defaultLangShortName } from "../utils/eNums.ts";
import { useTranslationsStore } from "../store/useTranslationsStore.ts";
import { useAuthStore } from "../store/authStore.ts";

export interface StringResource {
    [key: string]: {
        [language: string]: string;
    };
}

interface UseStringParams {
    exrStr?: StringResource;
    str?: StringResource;
}

type UseStringReturn = (stringKey: string, variables?: Record<string, unknown>) => string;

const snakeToCamel = (key: string): string => key.replace(/_([a-z0-9])/g, (_, c: string) => c.toUpperCase());

const useString = ({ exrStr, str }: UseStringParams = {}): UseStringReturn => {
    const userLang = useAuthStore((state) => state.user?.lang?.short_name || defaultLangShortName);
    const strings = useTranslationsStore((state) => state.strings);

    const getString = useMemo(() => {
        return (stringKey: string, variables: Record<string, unknown> = {}): string => {
            if (typeof stringKey !== "string" || stringKey.trim().length === 0) {
                return "";
            }
            const camel = snakeToCamel(stringKey);
            const candidates = camel === stringKey ? [stringKey] : [stringKey, camel];

            let baseString: string | undefined;
            for (const key of candidates) {
                if (strings?.[key]) {
                    baseString = strings[key][userLang] || strings[key][defaultLangShortName];
                }
                if (!baseString && exrStr?.[key]) {
                    baseString = exrStr[key][userLang] || exrStr[key][defaultLangShortName];
                }
                if (!baseString && str?.[key]) {
                    baseString = str[key][userLang] || str[key][defaultLangShortName];
                }
                if (baseString) break;
            }

            if (!baseString) {
                console.warn(`String key "${stringKey}" not found in any string source for language "${userLang}".`);
                return stringKey;
            }

            if (Object.keys(variables).length === 0) {
                return baseString;
            }

            return baseString.replace(/\$\{(\w+)\}/g, (match, variableName) => {
                const variableValue = variables[variableName];

                if (variableValue === undefined || variableValue === null) {
                    return match; // Keep the original placeholder
                }

                return String(variableValue);
            });
        };
    }, [userLang, exrStr, str, strings]);

    return getString;
};

export default useString;
