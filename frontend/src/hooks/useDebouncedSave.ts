import { useCallback, useEffect, useRef } from "react";

export function useDebouncedSave(save: () => Promise<void>, delayMs: number) {
    const saveRef = useRef(save);
    saveRef.current = save;

    const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const inFlightRef = useRef<Promise<void> | null>(null);
    const dirtyRef = useRef(false);

    const clearTimer = () => {
        if (timerRef.current) {
            clearTimeout(timerRef.current);
            timerRef.current = null;
        }
    };

    const run = useCallback(async (): Promise<void> => {
        clearTimer();
        if (!dirtyRef.current) return; // nothing to save
        if (inFlightRef.current) return; // a save owns the turn; it re-checks dirty when done
        dirtyRef.current = false; // claim the current edits
        let ok = false;
        const work = (async () => {
            try {
                await saveRef.current();
                ok = true;
            } catch {
                dirtyRef.current = true;
            } finally {
                inFlightRef.current = null;
            }
        })();
        inFlightRef.current = work;
        await work;
        if (ok && dirtyRef.current && !timerRef.current) void run();
    }, []);

    const schedule = useCallback(() => {
        dirtyRef.current = true;
        clearTimer();
        timerRef.current = setTimeout(() => {
            void run();
        }, delayMs);
    }, [delayMs, run]);

    const flush = useCallback(async () => {
        clearTimer();
        if (inFlightRef.current) await inFlightRef.current;
        await run();
        if (inFlightRef.current) await inFlightRef.current;
    }, [run]);

    const cancel = useCallback(() => {
        clearTimer();
        dirtyRef.current = false;
    }, []);

    useEffect(() => () => clearTimer(), []);

    return { schedule, flush, cancel };
}
