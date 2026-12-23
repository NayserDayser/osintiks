import asyncio
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox, QFileDialog,
    QStackedWidget, QListWidget, QListWidgetItem, QHeaderView, QSpinBox
)
from opentrace.db.database import init_db
from opentrace.db.models import AuditEvent
from opentrace.services.audit import log_event
from opentrace.services.matching import normalize_name, compare_names
from opentrace.services.storage import save_record, all_records, delete_record, purge_old
from opentrace.sources.wikidata import WikidataOrganizations
from opentrace.sources.local_import import load_local_file
from opentrace.services.exporter import export_csv, export_pdf
from opentrace.db.database import SessionLocal
from opentrace.ui.open_data_page import OpenDataPage

STYLE = '''
QWidget { background:#111827; color:#e5e7eb; font-family:Segoe UI; font-size:10pt; }
QListWidget { background:#0b1220; border:0; padding:8px; }
QListWidget::item { padding:12px; border-radius:6px; }
QListWidget::item:selected { background:#263449; color:#60a5fa; }
QPushButton { background:#2563eb; border:0; border-radius:6px; padding:9px 14px; color:white; }
QPushButton:hover { background:#1d4ed8; }
QLineEdit, QSpinBox { background:#1f2937; border:1px solid #374151; border-radius:5px; padding:9px; }
QTableWidget { background:#172033; gridline-color:#374151; border:1px solid #374151; }
QHeaderView::section { background:#263449; padding:7px; border:0; }
QLabel#muted { color:#9ca3af; }
'''

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        init_db()
        self.setWindowTitle("OPENTRACE — OSINT Search Platform")
        self.resize(1180, 760)
        self.setStyleSheet(STYLE)
        self.selected_ids = []
        self.root = QWidget(); self.setCentralWidget(self.root)
        outer = QHBoxLayout(self.root)
        self.nav = QListWidget()
        self.nav.setFixedWidth(190)
        for name in ["Dashboard", "Search", "Sources", "Results", "Reports", "Settings", "Activity Log", "Открытые данные"]:
            self.nav.addItem(QListWidgetItem(name))
        outer.addWidget(self.nav)
        self.pages = QStackedWidget(); outer.addWidget(self.pages, 1)
        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.search_page())
        self.pages.addWidget(self.sources_page())
        self.pages.addWidget(self.results_page())
        self.pages.addWidget(self.reports_page())
        self.pages.addWidget(self.settings_page())
        self.pages.addWidget(self.audit_page())
        self.pages.addWidget(OpenDataPage())
        self.nav.currentRowChanged.connect(self.change_page)
        self.nav.setCurrentRow(0)
        self.refresh_results()

    def change_page(self, index):
        self.pages.setCurrentIndex(max(0, index))
        if index == 0: self.refresh_dashboard()
        if index == 3: self.refresh_results()
        if index == 6: self.refresh_audit()

    def heading(self, title, subtitle=""):
        box = QVBoxLayout()
        label = QLabel(title); label.setStyleSheet("font-size:22pt;font-weight:600;")
        box.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle); sub.setObjectName("muted"); box.addWidget(sub)
        return box

    def dashboard_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("OPENTRACE", "Локальная лаборатория публичных данных"))
        self.stats = QLabel(); self.stats.setStyleSheet("font-size:14pt;padding:18px;background:#172033;border-radius:8px;")
        l.addWidget(self.stats)
        note = QLabel("Безопасный режим: поиск организаций и анализ разрешённых пользовательских наборов. Поиск частных лиц по чувствительным идентификаторам не поддерживается.")
        note.setWordWrap(True); note.setObjectName("muted"); l.addWidget(note); l.addStretch()
        return w

    def refresh_dashboard(self):
        records = all_records()
        self.stats.setText(f"Сохранённых записей: {len(records)}     Источников: 2     Последнее обновление: {datetime.now():%d.%m.%Y %H:%M}")

    def search_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("Поиск организаций", "Поиск выполняется только по публичным данным об организациях."))
        self.query = QLineEdit(); self.query.setPlaceholderText("Название организации…")
        l.addWidget(self.query)
        row = QHBoxLayout()
        btn = QPushButton("Искать в Wikidata"); btn.clicked.connect(self.run_search); row.addWidget(btn)
        imp = QPushButton("Импорт CSV / JSON"); imp.clicked.connect(self.import_file); row.addWidget(imp)
        l.addLayout(row)
        self.search_status = QLabel("Введите название организации или импортируйте разрешённый набор данных.")
        self.search_status.setWordWrap(True); self.search_status.setObjectName("muted"); l.addWidget(self.search_status)
        l.addStretch(); return w

    def sources_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("Источники", "Подключённые адаптеры и их назначение."))
        for title, desc in [
            ("Wikidata — организации", "Публичный SPARQL API. Поиск ограничен сущностями организаций."),
            ("Локальный импорт", "CSV/JSON-файлы, предоставленные пользователем на законном основании.")
        ]:
            card = QLabel(f"{title}\n{desc}"); card.setStyleSheet("background:#172033;padding:18px;border-radius:8px;"); l.addWidget(card)
        l.addStretch(); return w

    def results_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("Результаты", "Оценка текстового сходства не подтверждает личность или юридическую связь."))
        row = QHBoxLayout()
        refresh = QPushButton("Обновить"); refresh.clicked.connect(self.refresh_results); row.addWidget(refresh)
        delete = QPushButton("Удалить выбранную запись"); delete.clicked.connect(self.remove_selected); row.addWidget(delete)
        l.addLayout(row)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Название", "Источник", "Оценка", "Описание", "URL"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        l.addWidget(self.table); return w

    def reports_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("Отчёты", "Экспорт сохранённых результатов."))
        a = QPushButton("Экспорт CSV"); a.clicked.connect(lambda: self.do_export("csv")); l.addWidget(a)
        b = QPushButton("Экспорт PDF"); b.clicked.connect(lambda: self.do_export("pdf")); l.addWidget(b)
        l.addStretch(); return w

    def settings_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("Настройки", "Политика хранения локальных результатов."))
        l.addWidget(QLabel("Удалять результаты старше (дней):"))
        self.retention = QSpinBox(); self.retention.setRange(1, 3650); self.retention.setValue(30); l.addWidget(self.retention)
        btn = QPushButton("Применить очистку"); btn.clicked.connect(self.apply_retention); l.addWidget(btn)
        warn = QLabel("Базовая SQLite-сборка не шифрует файл БД. Используйте защиту диска и учётной записи Windows; не сохраняйте секретные данные.")
        warn.setWordWrap(True); warn.setObjectName("muted"); l.addWidget(warn); l.addStretch(); return w

    def audit_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.addLayout(self.heading("Журнал действий", "Локальный аудит операций приложения."))
        self.audit_table = QTableWidget(0, 3); self.audit_table.setHorizontalHeaderLabels(["Время", "Действие", "Подробности"])
        self.audit_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch); l.addWidget(self.audit_table); return w

    def run_search(self):
        query = self.query.text().strip()
        if len(query) < 2:
            QMessageBox.warning(self, "Поиск", "Введите не менее двух символов."); return
        self.search_status.setText("Выполняется запрос к Wikidata…")
        try:
            results = asyncio.run(WikidataOrganizations().search(query))
            for item in results:
                score, reason = compare_names(query, item["name"])
                item["normalized_name"] = normalize_name(item["name"])
                item["score"] = score
                item["description"] = (item.get("description", "") + " | " + reason).strip(" |")
                save_record(item)
            log_event("search", f"Wikidata organizations; query length={len(query)}; results={len(results)}")
            self.search_status.setText(f"Получено результатов: {len(results)}. Сохранено в локальную базу.")
            self.refresh_results()
        except Exception as exc:
            self.search_status.setText(f"Источник недоступен или вернул ошибку: {exc}")
            log_event("source_error", type(exc).__name__)

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите CSV или JSON", "", "Data files (*.csv *.json)")
        if not path: return
        try:
            rows = load_local_file(path)
            for item in rows:
                item["normalized_name"] = normalize_name(item["name"])
                item["score"] = 0.0
                save_record(item)
            log_event("local_import", f"Imported rows={len(rows)}")
            self.search_status.setText(f"Импортировано записей: {len(rows)}")
            self.refresh_results()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка импорта", str(exc))

    def refresh_results(self):
        if not hasattr(self, "table"): return
        rows = all_records(); self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            values = [str(r.id), r.name, r.source, f"{r.score:.1f}", r.description, r.source_url]
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(value))

    def remove_selected(self):
        row = self.table.currentRow()
        if row < 0: return
        record_id = int(self.table.item(row, 0).text())
        delete_record(record_id); log_event("delete_record", f"id={record_id}")
        self.refresh_results()

    def do_export(self, kind):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", f"opentrace_report.{kind}", f"{kind.upper()} files (*.{kind})")
        if not path: return
        records = all_records()
        (export_csv if kind == "csv" else export_pdf)(records, path)
        log_event("export", f"{kind}; records={len(records)}")
        QMessageBox.information(self, "Экспорт", f"Отчёт сохранён: {path}")

    def apply_retention(self):
        count = purge_old(self.retention.value()); log_event("retention_cleanup", f"deleted={count}")
        QMessageBox.information(self, "Очистка", f"Удалено записей: {count}")
        self.refresh_results()

    def refresh_audit(self):
        with SessionLocal() as s:
            rows = s.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(500).all()
        self.audit_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            vals = [str(r.created_at), r.action, r.details]
            for j, v in enumerate(vals): self.audit_table.setItem(i, j, QTableWidgetItem(v))
