from collections.abc import Iterable

FINGERPRINT_DELIMITER = "-"


def fingerprint(essence_ids: Iterable[int]) -> str:
    unique_sorted = sorted({int(eid) for eid in essence_ids})

    if not unique_sorted:
        raise ValueError("Cannot fingerprint an empty essence set.")
    if unique_sorted[0] <= 0:
        raise ValueError(f"Essence ids must be positive integers; got {unique_sorted[0]}.")

    return FINGERPRINT_DELIMITER.join(str(eid) for eid in unique_sorted)


def parse_fingerprint(fp: str) -> list[int]:
    if not fp:
        return []
    return [int(part) for part in fp.split(FINGERPRINT_DELIMITER)]
