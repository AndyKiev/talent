from pydantic import BaseModel


class BulkImportResult(BaseModel):
    success_count: int
    error_count: int
    total_processed: int
    errors: list[str] | None = None
