import asyncio
import json
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QSettings, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QPalette
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox, QFileDialog,
    QStackedWidget, QListWidget, QListWidgetItem, QHeaderView, QSpinBox,
    QComboBox
)
from opentrace.db.database import init_db, SessionLocal
from opentrace.db.models import AuditEvent
from opentrace.services.audit import log_event
from opentrace.services.matching import normalize_name, compare_names
from opentrace.services.storage import save_record, all_records, delete_record, purge_old
from opentrace.sources.wikidata import WikidataOrganizations
from opentrace.sources.osm import OpenStreetMapSearch
from opentrace.sources.local_import import load_local_file
from opentrace.services.exporter import export_csv, export_pdf
from opentrace.ui.board import InvestigationBoard

DARK_STYLE = """
QWidget { background:#111827; color:#e5e7eb; font-family:Segoe UI; font-size:10pt; }
QListWidget { background:#0b1220; border:0; padding:8px; }
QListWidget::item { padding:12px; border-radius:6px; }
QListWidget::item:selected { background:#263449; color:#60a5fa; }
QPushButton { background:#2563eb; border:0; border-radius:6px; padding:9px 14px; color:white; }
QPushButton:hover { background:#1d4ed8; }
QLineEdit, QSpinBox, QComboBox { background:#1f2937; border:1px solid #374151; border-radius:5px; padding:9px; }
QTableWidget { background:#172033; gridline-color:#374151; border:1px solid #374151; }
QHeaderView::section { background:#263449; padding:7px; border:0; }
QLabel#muted { color:#9ca3af; }
"""
LIGHT_STYLE = """
QWidget { background:#f8fafc; color:#172033; font-family:Segoe UI; font-size:10pt; }
QListWidget { background:#e2e8f0; border:0; padding:8px; }
QListWidget::item { padding:12px; border-radius:6px; }
QListWidget::item:selected { background:#bfdbfe; color:#1d4ed8; }
QPushButton { background:#2563eb; border:0; border-radius:6px; padding:9px 14px; color:white; }
QPushButton:hover { background:#1d4ed8; }
QLineEdit, QSpinBox, QComboBox { background:#ffffff; color:#172033; border:1px solid #cbd5e1; border-radius:5px; padding:9px; }
QTableWidget { background:#ffffff; color:#172033; gridline-color:#cbd5e1; border:1px solid #cbd5e1; }
QHeaderView::section { background:#e2e8f0; color:#172033; padding:7px; border:0; }
QLabel#muted { color:#64748b; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        init_db()
        self.settings = QSettings("NayserDayser", "OPENTRACE")
        self.theme = self.settings.value("theme", "Системная")
        self.board_window = None
        self.setWindowTitle("OPENTRACE — OSINT Search Platform")
        self.resize(1180, 760)
        self.apply_theme(self.theme)
        self.selected_ids = []
        self.root = QWidget()
        self.setCentralWidget(self.root)
        outer = QHBoxLayout(self.root)
        self.nav = QListWidget()
        self.nav.setFixedWidth(190)
        for name in ["Dashboard", "Search", "Sources", "Results", "Reports", "Settings", "Доска", "Activity Log"]:
            self.nav.addItem(QListWidgetItem(name))
        outer.addWidget(self.nav)
        self.pages = QStackedWidget()
        outer.addWidget(self.pages, 1)
        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.search_page())
        self.pages.addWidget(self.sources_page())
        self.pages.addWidget(self.results_page())
        self.pages.addWidget(self.reports_page())
        self.pages.addWidget(self.settings_page())
        self.pages.addWidget(self.board_page())
        self.pages.addWidget(self.audit_page())
        self.nav.currentRowChanged.connect(self.change_page)
        self.nav.setCurrentRow(0)
        self.refresh_results()

    def apply_theme(self, theme):
        self.theme = theme
        if theme == "Тёмная":
            style = DARK_STYLE
            board_theme = "dark"
        elif theme == "Светлая":
            style = LIGHT_STYLE
            board_theme = "light"
        else:
            palette = QGuiApplication.palette()
            is_dark = palette.color(QPalette.ColorRole.Window).value() < 128
            style = DARK_STYLE if is_dark else LIGHT_STYLE
            board_theme = "dark" if is_dark else "light"
        app = QApplication.instance()
        if app:
            app.setStyleSheet(style)
        if self.board_window is not None:
            self.board_window.board.apply_theme(board_theme)

    def change_theme(self, theme):
        self.settings.setValue("theme", theme)
        self.apply_theme(theme)

    def change_page(self, index):
        self.pages.setCurrentIndex(max(0, index))
        if index == 0:
            self.refresh_dashboard()
        if index == 3:
            self.refresh_results()
        if index == 6:
            self.open_board()
        if index == 7:
            self.refresh_audit()

    def heading(self, title, subtitle=""):
        box = QVBoxLayout()
        label = QLabel(title)
        label.setStyleSheet("font-size:22pt;font-weight:600;")
        box.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("muted")
            box.addWidget(sub)
        return box

    def dashboard_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("OPENTRACE", "Локальная лаборатория публичных данных"))
        self.stats = QLabel()
        self.stats.setStyleSheet("font-size:14pt;padding:18px;border-radius:8px;")
        l.addWidget(self.stats)
        note = QLabel("Безопасный режим: поиск организаций и анализ разрешённых пользовательских наборов. Поиск частных лиц по чувствительным идентификаторам не поддерживается.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        l.addWidget(note)
        l.addStretch()
        return w

    def refresh_dashboard(self):
        records = all_records()
        l = len(self.load_catalog())
        self.stats.setText(f"Сохранённых записей: {len(records)}     API-поиск: 2     Каталог порталов: {l}     Последнее обновление: {datetime.now():%d.%m.%Y %H:%M}")

    def search_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Поиск организаций", "Поиск выполняется только по публичным данным об организациях и объектах инфраструктуры."))
        self.query = QLineEdit()
        self.query.setPlaceholderText("Название организации или учреждения…")
        l.addWidget(self.query)
        row = QHBoxLayout()
        btn = QPushButton("Искать в Wikidata")
        btn.clicked.connect(self.run_search)
        row.addWidget(btn)
        osm = QPushButton("Искать в OpenStreetMap")
        osm.clicked.connect(self.run_osm_search)
        row.addWidget(osm)
        imp = QPushButton("Импорт CSV / JSON")
        imp.clicked.connect(self.import_file)
        row.addWidget(imp)
        l.addLayout(row)
        self.search_status = QLabel("Доступны два сетевых API-поиска и импорт собственных CSV/JSON наборов.")
        self.search_status.setWordWrap(True)
        self.search_status.setObjectName("muted")
        l.addWidget(self.search_status)
        l.addStretch()
        return w

    def load_catalog(self):
        path = Path(__file__).resolve().parents[2] / "data" / "sources_catalog.json"
        try:
            return json.loads(path.read_text(encoding="utf-8")).get("sources", [])
        except (OSError, json.JSONDecodeError):
            return []

    def sources_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Каталог источников", "Сетевые адаптеры отмечены отдельно от порталов, которые пока открываются для ручного поиска."))
        self.source_list = QListWidget()
        for source in self.load_catalog():
            active = source.get("id") in {"wikidata", "osm"}
            status = "API подключён" if active else "Портал · ручной поиск"
            item = QListWidgetItem(f"{source.get('name', 'Источник')}  —  {status}")
            item.setData(Qt.ItemDataRole.UserRole, source.get("url", ""))
            self.source_list.addItem(item)
        self.source_list.itemDoubleClicked.connect(self.open_selected_source)
        l.addWidget(self.source_list, 1)
        row = QHBoxLayout()
        open_btn = QPushButton("Открыть выбранный портал")
        open_btn.clicked.connect(self.open_selected_source)
        row.addWidget(open_btn)
        import_btn = QPushButton("Импортировать набор CSV / JSON")
        import_btn.clicked.connect(self.import_file)
        row.addWidget(import_btn)
        l.addLayout(row)
        note = QLabel("Подключены сетевые адаптеры Wikidata SPARQL и OpenStreetMap Overpass. Остальные записи каталога — официальные/публичные веб-порталы, а не загружаемые приложением базы. Они не выдаются за синхронизируемые API.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        l.addWidget(note)
        return w

    def open_selected_source(self, *_):
        item = self.source_list.currentItem()
        if not item:
            return
        url = item.data(Qt.ItemDataRole.UserRole)
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def board_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Доска расследования", "Доска открывается в отдельном окне и может находиться на другом мониторе."))
        open_btn = QPushButton("Открыть отдельное окно доски")
        open_btn.clicked.connect(self.open_board)
        l.addWidget(open_btn)
        l.addStretch()
        return w

    def open_board(self):
        if self.board_window is None:
            from PySide6.QtWidgets import QMainWindow
            self.board_window = QMainWindow(self, Qt.WindowType.Window)
            self.board_window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
            self.board_window.setWindowTitle("OPENTRACE — Доска расследования")
            self.board_window.resize(1200, 800)
            self.board_window.board = InvestigationBoard(theme=self.current_board_theme())
            self.board_window.setCentralWidget(self.board_window.board)
        self.board_window.show()
        self.board_window.raise_()
        self.board_window.activateWindow()

    def current_board_theme(self):
        if self.theme == "Тёмная":
            return "dark"
        if self.theme == "Светлая":
            return "light"
        return "dark" if QGuiApplication.palette().color(QPalette.ColorRole.Window).value() < 128 else "light"

    def results_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Результаты", "Оценка текстового сходства не подтверждает личность или юридическую связь."))
        row = QHBoxLayout()
        refresh = QPushButton("Обновить")
        refresh.clicked.connect(self.refresh_results)
        row.addWidget(refresh)
        delete = QPushButton("Удалить выбранную запись")
        delete.clicked.connect(self.remove_selected)
        row.addWidget(delete)
        l.addLayout(row)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Название", "Источник", "Оценка", "Описание", "URL"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        l.addWidget(self.table)
        return w

    def reports_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Отчёты", "Экспорт сохранённых результатов."))
        a = QPushButton("Экспорт CSV")
        a.clicked.connect(lambda: self.do_export("csv"))
        l.addWidget(a)
        b = QPushButton("Экспорт PDF")
        b.clicked.connect(lambda: self.do_export("pdf"))
        l.addWidget(b)
        l.addStretch()
        return w

    def settings_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Настройки", "Внешний вид и политика хранения локальных результатов."))
        l.addWidget(QLabel("Тема приложения:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Системная", "Светлая", "Тёмная"])
        self.theme_combo.setCurrentText(self.theme if self.theme in ["Системная", "Светлая", "Тёмная"] else "Системная")
        self.theme_combo.currentTextChanged.connect(self.change_theme)
        l.addWidget(self.theme_combo)
        l.addWidget(QLabel("Удалять результаты старше (дней):"))
        self.retention = QSpinBox()
        self.retention.setRange(1, 3650)
        self.retention.setValue(30)
        l.addWidget(self.retention)
        btn = QPushButton("Применить очистку")
        btn.clicked.connect(self.apply_retention)
        l.addWidget(btn)
        warn = QLabel("Базовая SQLite-сборка не шифрует файл БД. Используйте защиту диска и учётной записи Windows; не сохраняйте секретные данные.")
        warn.setWordWrap(True)
        warn.setObjectName("muted")
        l.addWidget(warn)
        l.addStretch()
        return w

    def audit_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addLayout(self.heading("Журнал действий", "Локальный аудит операций приложения."))
        self.audit_table = QTableWidget(0, 3)
        self.audit_table.setHorizontalHeaderLabels(["Время", "Действие", "Подробности"])
        self.audit_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        l.addWidget(self.audit_table)
        return w

    def save_results(self, results, query, source_name):
        for item in results:
            score, reason = compare_names(query, item["name"])
            item["normalized_name"] = normalize_name(item["name"])
            item["score"] = score
            item["description"] = (item.get("description", "") + " | " + reason).strip(" |")
            save_record(item)
        log_event("search", f"{source_name}; query length={len(query)}; results={len(results)}")
        self.search_status.setText(f"{source_name}: получено и сохранено результатов: {len(results)}.")
        self.refresh_results()

    def run_search(self):
        query = self.query.text().strip()
        if len(query) < 2:
            QMessageBox.warning(self, "Поиск", "Введите не менее двух символов.")
            return
        self.search_status.setText("Выполняется запрос к Wikidata…")
        try:
            results = asyncio.run(WikidataOrganizations().search(query))
            self.save_results(results, query, "Wikidata")
        except Exception as exc:
            self.search_status.setText(f"Wikidata недоступна или вернула ошибку: {exc}")
            log_event("source_error", f"Wikidata: {type(exc).__name__}")

    def run_osm_search(self):
        query = self.query.text().strip()
        if len(query) < 2:
            QMessageBox.warning(self, "Поиск", "Введите не менее двух символов.")
            return
        self.search_status.setText("Выполняется запрос к OpenStreetMap Overpass…")
        try:
            results = asyncio.run(OpenStreetMapSearch().search(query))
            self.save_results(results, query, "OpenStreetMap")
        except Exception as exc:
            self.search_status.setText(f"OpenStreetMap недоступен или вернул ошибку: {exc}")
            log_event("source_error", f"OpenStreetMap: {type(exc).__name__}")

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите CSV или JSON", "", "Data files (*.csv *.json)")
        if not path:
            return
        try:
            rows = load_local_file(path)
            for item in rows:
                item["normalized_name"] = normalize_name(item["name"])
                item["score"] = 0.0
                save_record(item)
            log_event("local_import", f"Imported rows={len(rows)}")
            if hasattr(self, "search_status"):
                self.search_status.setText(f"Импортировано записей: {len(rows)}")
            self.refresh_results()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка импорта", str(exc))

    def refresh_results(self):
        if not hasattr(self, "table"):
            return
        rows = all_records()
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            values = [str(r.id), r.name, r.source, f"{r.score:.1f}", r.description, r.source_url]
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(value))

    def remove_selected(self):
        row = self.table.currentRow()
        if row < 0:
            return
        record_id = int(self.table.item(row, 0).text())
        delete_record(record_id)
        log_event("delete_record", f"id={record_id}")
        self.refresh_results()

    def do_export(self, kind):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", f"opentrace_report.{kind}", f"{kind.upper()} files (*.{kind})")
        if not path:
            return
        records = all_records()
        (export_csv if kind == "csv" else export_pdf)(records, path)
        log_event("export", f"{kind}; records={len(records)}")
        QMessageBox.information(self, "Экспорт", f"Отчёт сохранён: {path}")

    def apply_retention(self):
        count = purge_old(self.retention.value())
        log_event("retention_cleanup", f"deleted={count}")
        QMessageBox.information(self, "Очистка", f"Удалено записей: {count}")
        self.refresh_results()

    def refresh_audit(self):
        with SessionLocal() as session:
            rows = session.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(500).all()
        self.audit_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            vals = [str(r.created_at), r.action, r.details]
            for j, value in enumerate(vals):
                self.audit_table.setItem(i, j, QTableWidgetItem(value))
