from datetime import date, datetime

from fastapi import HTTPException, status


def parse_day_month(value: str) -> tuple[int, int]:
    value = value.strip()

    for separator in ["_", "-", "."]:
        if separator in value:
            parts = value.split(separator)
            if len(parts) == 2:
                try:
                    day = int(parts[0])
                    month = int(parts[1])

                    if 1 <= day <= 31 and 1 <= month <= 12:
                        return day, month
                except ValueError:
                    continue

    raise ValueError(f"Invalid day_month format: {value}. Use format like '15_04'")


def format_day_month(day: int, month: int) -> str:
    return f"{day:02d}_{month:02d}"


def get_full_date_from_day_month(day_month_value: str) -> date:
    try:
        day, month = parse_day_month(day_month_value)
        current_year = datetime.now().year
        return date(current_year, month, day)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid date format in parameter: {e!s}",
        )


def get_full_date_with_custom_year(day_month_value: str, year: int) -> date:
    day, month = parse_day_month(day_month_value)
    return date(year, month, day)
