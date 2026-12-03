from pydantic import BaseModel, Field


class FkRef(BaseModel):
    table: str
    column: str


class ColumnInfo(BaseModel):
    name: str
    data_type: str
    nullable: bool = True
    is_primary_key: bool = False
    is_foreign_key: bool = False
    fk_ref: FkRef | None = None
    max_length: int | None = None


class TableStats(BaseModel):
    row_count: int = 0
    size_bytes: int = 0
    size_pretty: str = ""


class DbTableInfo(BaseModel):
    table_name: str
    sort_order: int = 0
    description_ru: str = ""
    sample_limit: int = 30
    columns: list[ColumnInfo] = Field(default_factory=list)
    current: TableStats = Field(default_factory=TableStats)
    previous: TableStats = Field(default_factory=TableStats)
    restore_row_count: int = 0


class DbTableInfoUpdate(BaseModel):
    description_ru: str | None = None
    sort_order: int | None = None
    sample_limit: int | None = None


class TableRowsResponse(BaseModel):
    columns: list[str]
    column_meta: list[ColumnInfo]
    rows: list[list]
    total_available: int


class ReorderRequest(BaseModel):
    ordered_table_names: list[str]


class ColumnPref(BaseModel):
    field: str
    hidden: bool = False
    sortable: bool = True
    filterable: bool = True
    width: int | None = None


class ColumnPrefsUpdate(BaseModel):
    prefs: list[ColumnPref]


class RowUpdateRequest(BaseModel):
    pk: dict[str, object]
    data: dict[str, object]


class RowDeleteRequest(BaseModel):
    pk: dict[str, object]


class TableDataFile(BaseModel):
    tables: list[DbTableInfo] = Field(default_factory=list)
    column_prefs: list[ColumnPref] = Field(default_factory=list)


class BackupResult(BaseModel):
    generated_at: str
    total_rows: int
    table_count: int
    files: dict[str, list[str]]
