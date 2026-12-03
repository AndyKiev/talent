import { useCallback, useRef, useState } from "react";

export function useElementWidth<T extends HTMLElement>() {
    const [width, setWidth] = useState(0);
    const observerRef = useRef<ResizeObserver | null>(null);

    const ref = useCallback((node: T | null) => {
        observerRef.current?.disconnect();
        observerRef.current = null;
        if (!node) return;
        const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
        observer.observe(node);
        observerRef.current = observer;
    }, []);

    return { ref, width };
}
