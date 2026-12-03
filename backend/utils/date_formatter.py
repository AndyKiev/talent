from datetime import date, datetime


class DateTimeFormatter:
    @staticmethod
    def format_datetime(dt: datetime | None) -> str | None:
        if not dt:
            return None
        return dt.strftime("%d.%m.%Y %H:%M:%S")

    @staticmethod
    def format_date(d: date | None) -> str | None:
        if not d:
            return None
        return d.strftime("%d.%m.%Y")
