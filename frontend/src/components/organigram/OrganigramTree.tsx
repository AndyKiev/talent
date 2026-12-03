import { useLayoutEffect, useRef, useState, type MouseEvent, type ReactNode } from "react";
import { Box, useTheme } from "@mui/material";
import { OrganigramOrientation } from "./organigramOrientation";

export interface OrgTreeNode<N> {
    key: string;
    children: N[];
}

export interface OrgCardSlot {
    emphasis: boolean;
    isFocus: boolean;
    layout?: { mode: OrganigramOrientation; onChange: (mode: OrganigramOrientation) => void };
}

interface TreeConfig<N extends OrgTreeNode<N>> {
    overrides: Record<number, OrganigramOrientation>;
    onLayoutChange: (layoutId: number, mode: OrganigramOrientation, inherited: OrganigramOrientation) => void;
    layoutIdOf: (node: N) => number;
    isDashed: (node: N) => boolean;
    renderCard: (node: N, slot: OrgCardSlot) => ReactNode;
}

type Arrangement = "fan" | "stack" | "side";

interface Edge {
    parentKey: string;
    childKey: string;
    arrangement: Arrangement;
    dashed: boolean;
}

const STACK_INDENT = 32;
const STACK_RAIL = 16;

const arrangementOf = <N extends OrgTreeNode<N>>(node: N, mode: OrganigramOrientation): Arrangement =>
    mode === OrganigramOrientation.LEFT_RIGHT
        ? "side"
        : node.children.every((c) => c.children.length === 0)
          ? "stack"
          : "fan";

function collectEdges<N extends OrgTreeNode<N>>(
    node: N,
    mode: OrganigramOrientation,
    cfg: TreeConfig<N>,
    out: Edge[],
): Edge[] {
    const own = cfg.overrides[cfg.layoutIdOf(node)] ?? mode;
    const arrangement = arrangementOf(node, own);
    for (const c of node.children) {
        out.push({ parentKey: node.key, childKey: c.key, arrangement, dashed: cfg.isDashed(c) });
        collectEdges(c, own, cfg, out);
    }
    return out;
}

function edgePath(p: DOMRect, c: DOMRect, arrangement: Arrangement): string {
    if (arrangement === "side") {
        const x1 = p.right;
        const y1 = p.top + p.height / 2;
        const x2 = c.left;
        const y2 = c.top + c.height / 2;
        const mx = x1 + (x2 - x1) / 2;
        return `M${x1},${y1} H${mx} V${y2} H${x2}`;
    }
    if (arrangement === "stack") {
        const x = p.left + STACK_RAIL;
        return `M${x},${p.bottom} V${c.top + c.height / 2} H${c.left}`;
    }
    const x1 = p.left + p.width / 2;
    const x2 = c.left + c.width / 2;
    const my = p.bottom + (c.top - p.bottom) / 2;
    return `M${x1},${p.bottom} V${my} H${x2} V${c.top}`;
}

function scrollCardIntoView(box: HTMLElement, el: HTMLElement, anchor: "top" | "left" | "center", smooth = false) {
    const b = box.getBoundingClientRect();
    const r = el.getBoundingClientRect();
    const x = box.scrollLeft + r.left - b.left;
    const y = box.scrollTop + r.top - b.top;
    const left = anchor === "left" ? x - 16 : x - (box.clientWidth - r.width) / 2;
    const top = anchor === "top" ? y - 16 : y - (box.clientHeight - r.height) / 2;
    box.scrollTo({ left: Math.max(0, left), top: Math.max(0, top), behavior: smooth ? "smooth" : "auto" });
}

interface NodeProps<N extends OrgTreeNode<N>> {
    node: N;
    mode: OrganigramOrientation;
    cfg: TreeConfig<N>;
    top?: boolean;
    isFocus?: boolean;
}

function TreeNode<N extends OrgTreeNode<N>>({ node, mode, cfg, top = false, isFocus = false }: NodeProps<N>) {
    const layoutId = cfg.layoutIdOf(node);
    const own = cfg.overrides[layoutId] ?? mode;
    const arrangement = arrangementOf(node, own);
    const hasChildren = node.children.length > 0;

    const card = cfg.renderCard(node, {
        emphasis: top,
        isFocus,
        layout: hasChildren ? { mode: own, onChange: (m) => cfg.onLayoutChange(layoutId, m, mode) } : undefined,
    });
    if (!hasChildren) return <>{card}</>;

    const children = node.children.map((c) => <TreeNode key={c.key} node={c} mode={own} cfg={cfg} />);

    if (arrangement === "side")
        return (
            <Box sx={{ display: "flex", alignItems: "center", gap: "48px" }}>
                {card}
                <Box sx={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: "12px" }}>
                    {children}
                </Box>
            </Box>
        );
    if (arrangement === "stack")
        return (
            <Box sx={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: "12px" }}>
                {card}
                <Box
                    sx={{
                        display: "flex",
                        flexDirection: "column",
                        alignItems: "flex-start",
                        gap: "10px",
                        pl: `${STACK_INDENT}px`,
                    }}
                >
                    {children}
                </Box>
            </Box>
        );
    return (
        <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "40px" }}>
            {card}
            <Box sx={{ display: "flex", alignItems: "flex-start", gap: "16px" }}>{children}</Box>
        </Box>
    );
}

export function OrganigramTree<N extends OrgTreeNode<N>>({
    focus,
    roots,
    orientation,
    highlightKey,
    overrides,
    setLayoutOverride,
    layoutIdOf,
    isDashed,
    renderCard,
}: {
    focus: N | null;
    roots: N[];
    orientation: OrganigramOrientation;
    highlightKey: string | null;
    overrides: Record<number, OrganigramOrientation>;
    setLayoutOverride: (layoutId: number, mode: OrganigramOrientation | null) => void;
    layoutIdOf: (node: N) => number;
    isDashed: (node: N) => boolean;
    renderCard: (node: N, slot: OrgCardSlot) => ReactNode;
}) {
    const theme = useTheme();

    const boxRef = useRef<HTMLDivElement>(null);
    const contentRef = useRef<HTMLDivElement>(null);
    const pan = useRef<{ x: number; y: number; left: number; top: number } | null>(null);
    const [paths, setPaths] = useState<{ d: string; dashed: boolean }[]>([]);
    const [size, setSize] = useState({ w: 0, h: 0 });

    const side = orientation === OrganigramOrientation.LEFT_RIGHT;
    const tops = focus ? [focus] : roots;

    const cfg: TreeConfig<N> = {
        overrides,
        onLayoutChange: (layoutId, mode, inherited) => setLayoutOverride(layoutId, mode === inherited ? null : mode),
        layoutIdOf,
        isDashed,
        renderCard,
    };

    useLayoutEffect(() => {
        const content = contentRef.current;
        if (!content) return;
        const measure = () => {
            const origin = content.getBoundingClientRect();
            const rects = new Map<string, DOMRect>();
            content.querySelectorAll<HTMLElement>("[data-org-key]").forEach((el) => {
                const r = el.getBoundingClientRect();
                rects.set(el.dataset.orgKey!, new DOMRect(r.left - origin.left, r.top - origin.top, r.width, r.height));
            });
            const edges = tops.flatMap((t) => collectEdges(t, orientation, cfg, []));
            const next = edges.flatMap((e) => {
                const p = rects.get(e.parentKey);
                const c = rects.get(e.childKey);
                return p && c ? [{ d: edgePath(p, c, e.arrangement), dashed: e.dashed }] : [];
            });
            setPaths((prev) =>
                prev.length === next.length && prev.every((x, i) => x.d === next[i].d && x.dashed === next[i].dashed)
                    ? prev
                    : next,
            );
            let w = 0;
            let h = 0;
            rects.forEach((r) => {
                w = Math.max(w, r.right);
                h = Math.max(h, r.bottom);
            });
            setSize((prev) => (prev.w === w && prev.h === h ? prev : { w, h }));
        };
        measure();
        const ro = new ResizeObserver(measure);
        ro.observe(content);
        return () => ro.disconnect();
    });

    const topKey = tops[0]?.key;
    const viewKey = `${focus?.key ?? "top"}|${orientation}|${roots.length}`;
    useLayoutEffect(() => {
        const box = boxRef.current;
        const el = topKey ? box?.querySelector<HTMLElement>(`[data-org-key="${topKey}"]`) : null;
        if (!box || !el) return;
        scrollCardIntoView(box, el, side ? "left" : "top");
    }, [viewKey, side, topKey]);

    useLayoutEffect(() => {
        const box = boxRef.current;
        const el = highlightKey ? box?.querySelector<HTMLElement>(`[data-org-key="${highlightKey}"]`) : null;
        if (box && el) scrollCardIntoView(box, el, "center", true);
    }, [highlightKey]);

    const onMouseDown = (e: MouseEvent<HTMLDivElement>) => {
        const box = boxRef.current;
        if (!box || e.button !== 0 || (e.target as HTMLElement).closest(".org-card")) return;
        pan.current = { x: e.clientX, y: e.clientY, left: box.scrollLeft, top: box.scrollTop };
        e.preventDefault();
    };
    const onMouseMove = (e: MouseEvent<HTMLDivElement>) => {
        const box = boxRef.current;
        if (!box || !pan.current) return;
        box.scrollLeft = pan.current.left - (e.clientX - pan.current.x);
        box.scrollTop = pan.current.top - (e.clientY - pan.current.y);
    };
    const stopPan = () => {
        pan.current = null;
    };

    const stroke = theme.palette.text.disabled;

    return (
        <Box
            ref={boxRef}
            onMouseDown={onMouseDown}
            onMouseMove={onMouseMove}
            onMouseUp={stopPan}
            onMouseLeave={stopPan}
            sx={{
                overflow: "auto",
                maxHeight: "calc(100vh - 220px)",
                minHeight: 320,
                pb: 1,
                cursor: "grab",
                "&:active": { cursor: "grabbing" },
            }}
        >
            <Box
                ref={contentRef}
                sx={{
                    position: "relative",
                    width: "max-content",
                    mx: "auto",
                    p: 1,
                    display: "flex",
                    flexDirection: side ? "column" : "row",
                    alignItems: "flex-start",
                    gap: "48px",
                }}
            >
                <svg
                    width={size.w}
                    height={size.h}
                    style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none", zIndex: 0 }}
                >
                    {paths.map((p, i) => (
                        <path
                            key={i}
                            d={p.d}
                            fill="none"
                            stroke={stroke}
                            strokeWidth={1}
                            strokeDasharray={p.dashed ? "4 3" : undefined}
                        />
                    ))}
                </svg>
                {tops.map((t) => (
                    <TreeNode key={t.key} node={t} mode={orientation} cfg={cfg} top isFocus={focus != null} />
                ))}
            </Box>
        </Box>
    );
}
