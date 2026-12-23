import json, zipfile
from pathlib import Path
import pytest
from src.common import Run, connect
from src.importers.fias import load_gar
from opentrace.services.open_data import OpenDataRepository

META = dict(name="test", url="https://example.org", license="test", attribution="t", coverage="t")

def test_upsert_search_and_gar(tmp_path):
    path = tmp_path / "t.sqlite3"
    db = connect(path)
    first = Run(db, "t", META).upsert("organizations", "1", name="Тестовая библиотека")
    assert Run(db, "t", META).upsert("organizations", "1", name="Тестовая библиотека") == first
    archive = tmp_path / "gar.zip"   # синтетика только для теста разбора
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("01/AS_ADDR_OBJ_20260101_x.XML", '<ADDRESSOBJECTS><OBJECT OBJECTID="7" NAME="Тестовая" TYPENAME="ул" LEVEL="8" ISACTUAL="1" ISACTIVE="1"/></ADDRESSOBJECTS>')
    load_gar(Run(db, "g", META), archive)
    db.execute("INSERT INTO search_index SELECT name,'','organization',id,region_id FROM organizations")
    db.commit(); db.close()
    repo = OpenDataRepository(path)
    assert repo.search("тестов")[0]["entity_id"] == first
    assert repo.as_record("organization", first)["is_organization"]
    assert repo.card("address", 1)["full_address"] == "ул Тестовая"

REAL = Path(__file__).resolve().parents[1] / "rf_open_data.sqlite3"

@pytest.mark.skipif(not REAL.exists(), reason="нет собранной базы")
def test_real_database_and_ui(monkeypatch):
    monkeypatch.setenv("OPENTRACE_OPEN_DB", str(REAL))
    from opentrace.config import DATA_DIR
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    from PySide6.QtWidgets import QApplication
    from opentrace.ui.open_data_page import OpenDataPage
    app = QApplication.instance() or QApplication([])
    page = OpenDataPage()
    page.query.setText("Донецк"); page.run_search()
    assert page.rows
    assert page.card_dialog(0) is not None
    from opentrace.ui.main_window import MainWindow
    assert MainWindow().nav.count() == 8
