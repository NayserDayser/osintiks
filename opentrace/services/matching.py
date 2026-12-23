import re
from rapidfuzz import fuzz

def normalize_name(value: str) -> str:
    value = (value or "").casefold().replace("ё", "е")
    value = re.sub(r"[^a-zа-я0-9]+", " ", value, flags=re.IGNORECASE)
    return " ".join(value.split())

def compare_names(query: str, candidate: str) -> tuple[float, str]:
    a, b = normalize_name(query), normalize_name(candidate)
    if not a or not b:
        return 0.0, "Недостаточно данных для сравнения"
    score = float(max(fuzz.ratio(a, b), fuzz.token_sort_ratio(a, b)))
    if a == b:
        reason = "Полное совпадение нормализованных названий"
    elif score >= 90:
        reason = "Очень близкое текстовое совпадение; требуется ручная проверка"
    elif score >= 75:
        reason = "Частичное текстовое совпадение; требуется ручная проверка"
    else:
        reason = "Слабое текстовое сходство"
    return score, reason
