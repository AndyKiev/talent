_SEPARATORS = ("-", "'", "'", "`")

UKRAINIAN_MALE_NAMES = frozenset(
    {
        "Анатолій",
        "Андрій",
        "Артем",
        "Богдан",
        "Валентин",
        "Василь",
        "Віктор",
        "Віталій",
        "Володимир",
        "В'ячеслав",
        "Григорій",
        "Данило",
        "Денис",
        "Дмитро",
        "Євген",
        "Ігор",
        "Іван",
        "Леонід",
        "Максим",
        "Марко",
        "Микола",
        "Михайло",
        "Назар",
        "Олег",
        "Олександр",
        "Остап",
        "Павло",
        "Петро",
        "Роман",
        "Ростислав",
        "Сергій",
        "Степан",
        "Тарас",
        "Юрій",
        "Ярослав",
    }
)
UKRAINIAN_FEMALE_NAMES = frozenset(
    {
        "Алла",
        "Анна",
        "Богдана",
        "Валентина",
        "Василиса",
        "Вікторія",
        "Галина",
        "Дарина",
        "Даяна",
        "Зоряна",
        "Інна",
        "Ірина",
        "Катерина",
        "Лариса",
        "Людмила",
        "Марія",
        "Мирослава",
        "Надія",
        "Наталія",
        "Оксана",
        "Олена",
        "Ольга",
        "Світлана",
        "Соломія",
        "Софія",
        "Тетяна",
        "Христина",
        "Юлія",
    }
)
UKRAINIAN_GIVEN_NAMES = UKRAINIAN_MALE_NAMES | UKRAINIAN_FEMALE_NAMES


def sex_from_patronymic(patronymic: str | None) -> str | None:
    if not patronymic:
        return None
    p = patronymic.strip().lower()
    if p.endswith(("ович", "йович", "ич")):
        return "male"
    if p.endswith(("івна", "ївна", "чна")):
        return "female"
    return None


def sex_from_given_name(given_name: str | None) -> str | None:
    if not given_name:
        return None
    name = given_name.strip()
    if name in UKRAINIAN_MALE_NAMES:
        return "male"
    if name in UKRAINIAN_FEMALE_NAMES:
        return "female"
    return None


def normalize_name_part(raw: str | None) -> str | None:
    if raw is None:
        return None
    part = raw.strip()
    if not part:
        return None
    chars: list[str] = []
    capitalize_next = True
    for ch in part.lower():
        if capitalize_next and ch.isalpha():
            chars.append(ch.upper())
            capitalize_next = False
        else:
            chars.append(ch)
        if ch in _SEPARATORS:
            capitalize_next = True
    return "".join(chars)


def split_employee_full_name(
    full: str | None,
) -> tuple[str | None, str | None, str | None]:
    if not full:
        return None, None, None
    tokens = full.split()
    if not tokens:
        return None, None, None
    last = tokens[0]
    first = tokens[1] if len(tokens) > 1 else None
    patronymic = " ".join(tokens[2:]) if len(tokens) > 2 else None
    return last, first, patronymic


def compose_display_name(
    first_name: str | None,
    last_name: str | None,
    surname_first: bool = True,
) -> str:
    parts = (last_name, first_name) if surname_first else (first_name, last_name)
    return " ".join(p for p in parts if p).strip()
