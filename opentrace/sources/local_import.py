import csv, json
from pathlib import Path

ALLOWED_SUFFIXES = {".csv", ".json"}

def load_local_file(path: str) -> list[dict]:
    file = Path(path)
    if file.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Поддерживаются только CSV и JSON")
    if file.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Файл больше 10 МБ")
    if file.suffix.lower() == ".csv":
        with file.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        data = json.loads(file.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON должен содержать массив объектов")
        rows = data
    output = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not str(row.get("name", "")).strip():
            continue
        output.append({
            "name": str(row["name"])[:500],
            "description": str(row.get("description", ""))[:4000],
            "source": str(row.get("source", "Локальный импорт"))[:200],
            "source_url": str(row.get("source_url", ""))[:2000],
            "external_id": str(row.get("id", index))[:300],
            "is_organization": True,
        })
    return output
