import { useCallback, useState, type Dispatch, type SetStateAction } from "react";
import {
    createEmployeeFact,
    deleteEmployeeFact,
    linkEmployeeFact,
    reorderEmployeeFacts,
    unlinkEmployeeFact,
    updateEmployeeFact,
    FACT_KEY_FACT,
    FACT_KEY_IMPROVEMENT,
    type EmployeeFact,
    type EmployeeFactType,
} from "../../employeeFactApi";
import {
    DragItemKind,
    type LocalEval,
    type DraggedItem,
    type PendingMove,
    type PendingFactDelete,
} from "../evaluationHelpers";

interface Args {
    employeeId: number | null | undefined;
    factTypes: EmployeeFactType[];
    localEvals: LocalEval[];
    setLocalEvals: Dispatch<SetStateAction<LocalEval[]>>;
    onError: (message: string) => void;
    onPoolChanged: () => void;
}

const listKey = (kind: DragItemKind): "facts" | "improvements" =>
    kind === DragItemKind.Improvement ? "improvements" : "facts";

export function useDimensionFacts({ employeeId, factTypes, localEvals, setLocalEvals, onError, onPoolChanged }: Args) {
    const [newFactTexts, setNewFactTexts] = useState<Record<number, string>>({});
    const [newImprovementTexts, setNewImprovementTexts] = useState<Record<number, string>>({});
    const [draggedItem, setDraggedItem] = useState<DraggedItem | null>(null);
    const [dragOverTab, setDragOverTab] = useState<number | null>(null);
    const [dragOverFactIndex, setDragOverFactIndex] = useState<number | null>(null);
    const [pendingMove, setPendingMove] = useState<PendingMove | null>(null);
    const [pendingFactDelete, setPendingFactDelete] = useState<PendingFactDelete | null>(null);

    const typeIdOf = useCallback(
        (kind: DragItemKind): number | undefined => {
            const key = kind === DragItemKind.Improvement ? FACT_KEY_IMPROVEMENT : FACT_KEY_FACT;
            return factTypes.find((ft) => ft.key === key)?.id;
        },
        [factTypes],
    );

    const report = useCallback(
        (err: unknown) => {
            onError(err instanceof Error ? err.message : String(err));
        },
        [onError],
    );

    const replaceList = useCallback(
        (evalId: number, kind: DragItemKind, next: (current: EmployeeFact[]) => EmployeeFact[]) => {
            const key = listKey(kind);
            setLocalEvals((prev) => prev.map((e) => (e.id === evalId ? { ...e, [key]: next(e[key]) } : e)));
        },
        [setLocalEvals],
    );

    const findItem = useCallback(
        (evalId: number, kind: DragItemKind, index: number): EmployeeFact | undefined =>
            localEvals.find((e) => e.id === evalId)?.[listKey(kind)][index],
        [localEvals],
    );

    const addItem = useCallback(
        (evalId: number, kind: DragItemKind, text: string) => {
            const trimmed = text.trim();
            const typeId = typeIdOf(kind);
            if (!trimmed || employeeId == null || typeId == null) return;
            const setter = kind === DragItemKind.Improvement ? setNewImprovementTexts : setNewFactTexts;
            setter((prev) => ({ ...prev, [evalId]: "" }));
            void createEmployeeFact({
                employee_id: employeeId,
                employee_fact_type_id: typeId,
                text: trimmed,
                review_session_employee_evaluation_id: evalId,
            })
                .then((res) => replaceList(evalId, kind, (current) => [...current, res.data]))
                .catch(report);
        },
        [employeeId, typeIdOf, replaceList, report],
    );

    const removeItem = useCallback(
        (evalId: number, kind: DragItemKind, index: number) => {
            const item = findItem(evalId, kind, index);
            if (!item) return;
            void deleteEmployeeFact(item.id).catch(report);
            replaceList(evalId, kind, (current) => current.filter((_, i) => i !== index));
        },
        [findItem, replaceList, report],
    );

    const editItem = useCallback(
        (evalId: number, kind: DragItemKind, index: number, text: string) => {
            const trimmed = text.trim();
            const item = findItem(evalId, kind, index);
            if (!trimmed || !item) return;
            void updateEmployeeFact(item.id, { text: trimmed }).catch(report);
            replaceList(evalId, kind, (current) => current.map((f, i) => (i === index ? { ...f, text: trimmed } : f)));
        },
        [findItem, replaceList, report],
    );

    const reorderItem = useCallback(
        (evalId: number, kind: DragItemKind, from: number, toRow: number) => {
            const to = from < toRow ? toRow - 1 : toRow;
            if (from === to) return;
            const typeId = typeIdOf(kind);
            const current = localEvals.find((e) => e.id === evalId)?.[listKey(kind)];
            if (typeId == null || !current) return;
            const next = [...current];
            const [moved] = next.splice(from, 1);
            if (!moved) return;
            next.splice(to, 0, moved);
            void reorderEmployeeFacts(
                evalId,
                typeId,
                next.map((f) => f.id),
            ).catch(report);
            replaceList(evalId, kind, () => next);
        },
        [localEvals, replaceList, typeIdOf, report],
    );

    const moveItem = useCallback(
        (fromEvalId: number, kind: DragItemKind, index: number, toEvalId: number) => {
            const item = findItem(fromEvalId, kind, index);
            if (fromEvalId === toEvalId || !item) return;
            void linkEmployeeFact(item.id, toEvalId).catch(report);
            const key = listKey(kind);
            setLocalEvals((prev) =>
                prev.map((e) => {
                    if (e.id === fromEvalId) return { ...e, [key]: e[key].filter((_, i) => i !== index) };
                    if (e.id === toEvalId) return { ...e, [key]: [...e[key], item] };
                    return e;
                }),
            );
        },
        [setLocalEvals, findItem, report],
    );

    const linkFromPool = useCallback(
        (factId: number, toEvalId: number) => {
            void linkEmployeeFact(factId, toEvalId)
                .then((res) => {
                    const kind =
                        res.data.employee_fact_type_key === FACT_KEY_IMPROVEMENT
                            ? DragItemKind.Improvement
                            : DragItemKind.Fact;
                    replaceList(toEvalId, kind, (current) => [...current, res.data]);
                    onPoolChanged();
                })
                .catch(report);
        },
        [replaceList, onPoolChanged, report],
    );

    const createPoolFact = useCallback(
        (typeId: number, text: string) => {
            const trimmed = text.trim();
            if (employeeId == null || !trimmed) return;
            void createEmployeeFact({
                employee_id: employeeId,
                employee_fact_type_id: typeId,
                text: trimmed,
            })
                .then(onPoolChanged)
                .catch(report);
        },
        [employeeId, onPoolChanged, report],
    );

    const editPoolFact = useCallback(
        (factId: number, text: string) => {
            const trimmed = text.trim();
            if (!trimmed) return;
            void updateEmployeeFact(factId, { text: trimmed }).then(onPoolChanged).catch(report);
        },
        [onPoolChanged, report],
    );

    const changePoolFactType = useCallback(
        (factId: number, typeId: number) => {
            void updateEmployeeFact(factId, { employee_fact_type_id: typeId }).then(onPoolChanged).catch(report);
        },
        [onPoolChanged, report],
    );

    const deletePoolFact = useCallback(
        (factId: number) => {
            void deleteEmployeeFact(factId).then(onPoolChanged).catch(report);
        },
        [onPoolChanged, report],
    );

    const requestDeleteFromList = useCallback(
        (evalId: number, kind: DragItemKind, index: number) => {
            const item = findItem(evalId, kind, index);
            if (!item) return;
            setPendingFactDelete({
                text: item.text,
                source: "list",
                evalId,
                kind,
                index,
                factId: item.id,
            });
        },
        [findItem],
    );

    const requestDeleteFromPool = useCallback((fact: EmployeeFact) => {
        setPendingFactDelete({
            text: fact.text,
            source: "pool",
            evalId: null,
            kind: null,
            index: null,
            factId: fact.id,
        });
    }, []);

    const confirmFactDelete = useCallback(() => {
        const pending = pendingFactDelete;
        setPendingFactDelete(null);
        if (!pending) return;
        if (pending.source === "pool") {
            if (pending.factId != null) deletePoolFact(pending.factId);
            return;
        }
        if (pending.evalId != null && pending.kind != null && pending.index != null) {
            removeItem(pending.evalId, pending.kind, pending.index);
        }
    }, [pendingFactDelete, deletePoolFact, removeItem]);

    const unlinkToPool = useCallback(
        (evalId: number, kind: DragItemKind, index: number) => {
            const item = findItem(evalId, kind, index);
            if (!item) return;
            void unlinkEmployeeFact(item.id).then(onPoolChanged).catch(report);
            replaceList(evalId, kind, (current) => current.filter((_, i) => i !== index));
        },
        [findItem, replaceList, onPoolChanged, report],
    );

    const addFact = (evalId: number, text: string) => addItem(evalId, DragItemKind.Fact, text);
    const removeFact = (evalId: number, index: number) => requestDeleteFromList(evalId, DragItemKind.Fact, index);
    const editFact = (evalId: number, index: number, text: string) => editItem(evalId, DragItemKind.Fact, index, text);
    const reorderFact = (evalId: number, from: number, toRow: number) =>
        reorderItem(evalId, DragItemKind.Fact, from, toRow);
    const moveFact = (fromEvalId: number, index: number, toEvalId: number) =>
        moveItem(fromEvalId, DragItemKind.Fact, index, toEvalId);
    const unlinkFact = (evalId: number, index: number) => unlinkToPool(evalId, DragItemKind.Fact, index);

    const addImprovement = (evalId: number, text: string) => addItem(evalId, DragItemKind.Improvement, text);
    const removeImprovement = (evalId: number, index: number) =>
        requestDeleteFromList(evalId, DragItemKind.Improvement, index);
    const editImprovement = (evalId: number, index: number, text: string) =>
        editItem(evalId, DragItemKind.Improvement, index, text);
    const reorderImprovement = (evalId: number, from: number, toRow: number) =>
        reorderItem(evalId, DragItemKind.Improvement, from, toRow);
    const moveImprovement = (fromEvalId: number, index: number, toEvalId: number) =>
        moveItem(fromEvalId, DragItemKind.Improvement, index, toEvalId);
    const unlinkImprovement = (evalId: number, index: number) => unlinkToPool(evalId, DragItemKind.Improvement, index);

    return {
        newFactTexts,
        setNewFactTexts,
        newImprovementTexts,
        setNewImprovementTexts,
        draggedItem,
        setDraggedItem,
        dragOverTab,
        setDragOverTab,
        dragOverFactIndex,
        setDragOverFactIndex,
        pendingMove,
        setPendingMove,
        addFact,
        removeFact,
        editFact,
        reorderFact,
        addImprovement,
        removeImprovement,
        editImprovement,
        reorderImprovement,
        moveFact,
        moveImprovement,
        linkFromPool,
        unlinkFact,
        unlinkImprovement,
        createPoolFact,
        editPoolFact,
        changePoolFactType,
        requestDeleteFromPool,
        pendingFactDelete,
        setPendingFactDelete,
        confirmFactDelete,
    };
}
