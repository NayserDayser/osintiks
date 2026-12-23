"""Проверки перед запуском и окно диагностики."""
import hashlib, json, logging, platform, shutil, sqlite3, sys, time, traceback
from pathlib import Path
from opentrace.config import DATA_DIR, LOG_DIR, DB_PATH

APP = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent

class BootError(Exception):
    pass

def check_system():
    if sys.platform != "win32":
        return
    if platform.machine().upper() not in ("AMD64", "ARM64"):
        raise BootError("Нужна 64-разрядная Windows.")
    if sys.getwindowsversion().build < 17763:
        raise BootError("Нужна Windows 10 версии 1809 или новее.")

def prepare_dirs():
    try:
        for d in (DATA_DIR, LOG_DIR):
            d.mkdir(parents=True, exist_ok=True)
            probe = d / ".write"
            probe.write_text("ok")
            probe.unlink()
        logging.basicConfig(filename=LOG_DIR / "opentrace.log", level=logging.INFO, encoding="utf-8")
    except OSError as e:
        raise BootError(f"Нет доступа к рабочей папке {DATA_DIR.parent}.") from e

def check_files():
    manifest = APP / "manifest.json"
    if not getattr(sys, "frozen", False):
        return
    try:
        for name, digest in json.loads(manifest.read_text("utf-8")).items():
            if hashlib.sha256((APP / name).read_bytes()).hexdigest() != digest:
                raise ValueError(name)
    except (OSError, ValueError) as e:
        raise BootError("Файлы программы повреждены. Запустите установщик ещё раз.") from e

def prepare_db():
    """Создаёт базу; повреждённую сохраняет копией. Возвращает предупреждение или None."""
    warning = None
    if DB_PATH.exists():
        con = sqlite3.connect(DB_PATH)
        try:
            bad = con.execute("PRAGMA quick_check").fetchone()[0] != "ok"
        except sqlite3.OperationalError as e:
            raise BootError("База данных занята или недоступна.") from e
        except sqlite3.DatabaseError:
            bad = True
        finally:
            con.close()
        if bad:
            backup = DB_PATH.with_name(f"damaged-{int(time.time())}.sqlite3")
            shutil.move(DB_PATH, backup)
            warning = f"База была повреждена и создана заново. Копия: {backup}"
    try:
        from opentrace.db.database import init_db
        init_db()
    except Exception as e:
        raise BootError("Не удалось создать базу данных.") from e
    return warning

STEPS = [("Проверка Windows", check_system), ("Подготовка папок", prepare_dirs),
         ("Проверка файлов", check_files), ("База данных", prepare_db)]

def show_error(exc):
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication(sys.argv)
    report = f"OPENTRACE\n{platform.platform()}\nPython {platform.python_version()}\n" + \
             "".join(traceback.format_exception(exc))
    logging.error(report)
    text = str(exc) if isinstance(exc, BootError) else (
        "Отсутствует или повреждена библиотека. Переустановите программу."
        if isinstance(exc, ImportError) else "Произошла непредвиденная ошибка.")
    box = QMessageBox(QMessageBox.Critical, "OPENTRACE — диагностика", text)
    copy = box.addButton("Скопировать технический отчёт", QMessageBox.ActionRole)
    box.addButton("Закрыть", QMessageBox.RejectRole)
    copy.clicked.disconnect()  # окно не закрывается при копировании
    copy.clicked.connect(lambda: app.clipboard().setText(report))
    box.exec()
