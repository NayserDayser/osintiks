from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QPushButton,
                               QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QTextBrowser)
from opentrace.services.open_data import OpenDataRepository
from opentrace.services.storage import save_record

KINDS = [("Всё", None), ("Организации", "organization"), ("Госучреждения", "government_entity"),
         ("Населённые пункты", "settlement"), ("Муниципалитеты", "municipality"), ("Адреса", "address")]
LABELS = {"name": "Название", "full_address": "Адрес", "type": "Тип", "kind": "Вид", "region": "Регион", "address": "Адрес",
          "settlement_name": "Населённый пункт", "municipality_name": "Муниципалитет", "website": "Сайт", "oktmo": "ОКТМО",
          "okato": "ОКАТО", "postal_code": "Индекс", "lat": "Широта", "lon": "Долгота", "source_name": "Источник",
          "attribution": "Атрибуция", "data_license": "Лицензия", "updated_at": "Обновлено", "status_note": "Примечание"}

class OpenDataPage(QWidget):
    def __init__(self):
        super().__init__()
        self.repo, self.rows = None, []
        layout = QVBoxLayout(self)
        title = QLabel("Открытые данные РФ"); title.setStyleSheet("font-size:22pt;font-weight:600;"); layout.addWidget(title)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        row = QHBoxLayout(); layout.addLayout(row)
        self.query = QLineEdit(); self.query.setPlaceholderText("Название, населённый пункт, код ОКТМО…")
        self.kind, self.region = QComboBox(), QComboBox()
        for label, value in KINDS:
            self.kind.addItem(label, value)
        button = QPushButton("Найти")
        for w in (self.query, self.kind, self.region, button):
            row.addWidget(w)
        self.table = QTableWidget(0, 3); self.table.setHorizontalHeaderLabels(["Название", "Тип", "Регион"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.cellDoubleClicked.connect(lambda r, _: self.open_card(r))
        layout.addWidget(self.table)
        button.clicked.connect(self.run_search); self.query.returnPressed.connect(self.run_search)
        self.load()

    def load(self):
        try:
            self.repo = OpenDataRepository()
            self.region.clear(); self.region.addItem("Все регионы", None)
            for r in self.repo.regions():
                self.region.addItem(r["name"], r["id"])
            self.status.setText("Двойной щелчок по строке открывает карточку с источником.")
        except Exception as exc:
            self.repo = None
            self.status.setText(str(exc))

    def run_search(self):
        if not self.repo:
            self.load()
        if not self.repo:
            return
        self.rows = self.repo.search(self.query.text(), self.kind.currentData(), self.region.currentData())
        names = {v: k for k, v in KINDS}
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            for j, value in enumerate((r["name"], names[r["entity_type"]], r["region"] or "")):
                self.table.setItem(i, j, QTableWidgetItem(value))
        self.status.setText(f"Показано: {len(self.rows)} (не более 100)")

    def card_dialog(self, row):
        hit = self.rows[row]
        card = self.repo.card(hit["entity_type"], hit["entity_id"])
        lines = [f"{label}: {card[key]}" for key, label in LABELS.items() if card.get(key) not in (None, "")]
        lines += [f"{i['scheme']}: {i['value']}" for i in card["identifiers"]]
        dialog = QDialog(self); dialog.setWindowTitle(hit["name"]); dialog.resize(560, 420)
        box = QVBoxLayout(dialog)
        text = QTextBrowser(); text.setPlainText("\n".join(lines)); box.addWidget(text)
        source = QPushButton("Открыть источник")
        source.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(card["source_url"])))
        source.setEnabled(card["source_url"].startswith("https://"))
        keep = QPushButton("Сохранить в «Результаты»")
        keep.clicked.connect(lambda: (save_record(self.repo.as_record(hit["entity_type"], hit["entity_id"])), keep.setEnabled(False)))
        box.addWidget(source); box.addWidget(keep)
        return dialog

    def open_card(self, row):
        self.card_dialog(row).exec()
