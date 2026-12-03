from dataclasses import dataclass


@dataclass(frozen=True)
class EncryptedColumn:
    table: str
    column: str
    kind: str
    note: str


ENCRYPTED_COLUMNS: tuple[EncryptedColumn, ...] = (
    EncryptedColumn(
        table="persons",
        column="birth_date",
        kind="date",
        note=(
            "Date of birth - personal data under GDPR-equivalent rules. Safe: no "
            "SQL reference anywhere (verified by grep for Person.birth_date); age "
            "is computed in Python and the UI filters it client-side."
        ),
    ),
    EncryptedColumn(
        table="persons",
        column="first_name",
        kind="string",
        note=(
            "Employee identity. NOT plainly safe - it was made safe: the unique "
            "constraint and the two namesake lookups moved onto the persons."
            "name_hash blind index, and display-name composition/sorting moved "
            "out of SQL into Python (see employee_minis.EMPLOYEE_NAME_COLUMNS)."
        ),
    ),
    EncryptedColumn(
        table="persons",
        column="last_name",
        kind="string",
        note="Employee identity. Same blind-index treatment as first_name.",
    ),
    EncryptedColumn(
        table="persons",
        column="patronymic",
        kind="string",
        note=(
            "Employee identity. Safe as-is: zero SQL references anywhere - it is "
            "never part of the composed display name, only shown on the card."
        ),
    ),
    EncryptedColumn(
        table="employee_children",
        column="birth_date",
        kind="date",
        note=(
            "Date of birth of an employee's child - a third party, and a minor. "
            "Safe as-is: zero SQL references; ages are computed in Python."
        ),
    ),
    EncryptedColumn(
        table="recruitment_candidates",
        column="first_name",
        kind="string",
        note=(
            "Candidate identity - people outside the company who never consented "
            "to being in an HR system. Safe: selected as a plain column in "
            "recruitment_application_service and recruitment_interview_service, "
            "never sorted or filtered in SQL."
        ),
    ),
    EncryptedColumn(
        table="recruitment_candidates",
        column="last_name",
        kind="string",
        note="Candidate identity. Same evidence as first_name.",
    ),
)

ENCRYPTED_COLUMN_NAMES: frozenset[str] = frozenset(c.column for c in ENCRYPTED_COLUMNS)


def is_encrypted_column(table: str, column: str) -> bool:
    return any(c.table == table and c.column == column for c in ENCRYPTED_COLUMNS)
