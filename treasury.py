"""НЕ ИНТЕГРИРОВАНО: парсер не написан, потому что ни одного реального файла получить не удалось."""
import httpx

def files():
    httpx.get("https://roskazna.gov.ru/opendata/", timeout=15, follow_redirects=True).raise_for_status()
    raise NotImplementedError("Сайт отвечает, но импортёр данных ещё не реализован")

def load(run, paths):
    raise NotImplementedError
