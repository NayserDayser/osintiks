"""Visual investigation board for public organization records."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPen, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGraphicsView,
    QGraphicsScene, QGraphicsRectItem, QGraphicsTextItem, QMessageBox,
    QInputDialog
)
from sqlalchemy import select
from opentrace.db.database import SessionLocal
from opentrace.db.models import Record, BoardLink


class RecordCard(QGraphicsRectItem):
    def __init__(self, record, x, y, theme="dark"):
        super().__init__(0, 0, 250, 112)
        self.record_id = record.id
        self.theme = theme
        self.setPos(x, y)
        self.setBrush(QBrush(QColor("#1b2940" if theme == "dark" else "#ffffff")))
        self.setPen(QPen(QColor("#49617f" if theme == "dark" else "#94a3b8"), 1.5))
        self.setFlags(
            QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsRectItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        title = QGraphicsTextItem(record.name, self)
        title.setDefaultTextColor(QColor("#f1f5f9" if theme == "dark" else "#172033"))
        title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        title.setTextWidth(226)
        title.setPos(12, 9)
        meta = QGraphicsTextItem(
            f"{record.source}  •  запись #{record.id}\n{record.description[:105]}",
            self
        )
        meta.setDefaultTextColor(QColor("#a8b7cc" if theme == "dark" else "#475569"))
        meta.setFont(QFont("Segoe UI", 8))
        meta.setTextWidth(226)
        meta.setPos(12, 49)


class InvestigationBoard(QWidget):
    """Links are explicit analyst annotations, never inferred relationships."""

    def __init__(self, parent=None, theme="dark"):
        super().__init__(parent)
        self.theme = theme
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel("Доска расследования")
        title.setStyleSheet("font-size:20pt;font-weight:600;")
        header.addWidget(title)
        header.addStretch()
        self.connect_button = QPushButton("Связать выбранные карточки")
        self.connect_button.clicked.connect(self.create_link)
        header.addWidget(self.connect_button)
        refresh = QPushButton("Обновить")
        refresh.clicked.connect(self.reload)
        header.addWidget(refresh)
        layout.addLayout(header)
        self.hint = QLabel(
            "Перетаскивайте карточки. Выберите две и добавьте связь с источником. "
            "Связи — заметки пользователя, а не автоматически установленные факты."
        )
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        layout.addWidget(self.view, 1)
        self.status = QLabel("")
        layout.addWidget(self.status)
        self.apply_theme(theme)
        self.reload()

    def apply_theme(self, theme):
        self.theme = theme
        dark = theme != "light"
        bg = "#0b1220" if dark else "#f1f5f9"
        fg = "#e5e7eb" if dark else "#172033"
        muted = "#9ca3af" if dark else "#475569"
        self.scene.setBackgroundBrush(QBrush(QColor(bg)))
        self.view.setStyleSheet(f"QGraphicsView{{background:{bg};border:1px solid {'#263449' if dark else '#cbd5e1'};border-radius:8px;}}")
        self.setStyleSheet(f"QWidget{{background:{bg};color:{fg};}} QPushButton{{background:{'#2563eb' if dark else '#2563eb'};color:white;padding:8px 12px;border:0;border-radius:5px;}}")
        self.hint.setStyleSheet(f"color:{muted};padding:4px;")
        self.status.setStyleSheet(f"color:{muted};")
        self.reload()

    def reload(self):
        self.scene.clear()
        with SessionLocal() as session:
            records = list(session.scalars(select(Record).order_by(Record.id)).all())
            links = list(session.scalars(select(BoardLink)).all())
        cards = {}
        for index, record in enumerate(records):
            card = RecordCard(record, 35 + (index % 3) * 300, 35 + (index // 3) * 155, self.theme)
            self.scene.addItem(card)
            cards[record.id] = card
        for link in links:
            left, right = cards.get(link.left_record_id), cards.get(link.right_record_id)
            if not left or not right:
                continue
            line = self.scene.addLine(0, 0, 0, 0, QPen(QColor("#d97757"), 2))
            line.setZValue(-1)
            line.setLine(
                left.sceneBoundingRect().center().x(), left.sceneBoundingRect().center().y(),
                right.sceneBoundingRect().center().x(), right.sceneBoundingRect().center().y()
            )
            label = self.scene.addText(link.label or "Связь")
            label.setDefaultTextColor(QColor("#f4b183"))
            label.setPos(
                (left.sceneBoundingRect().center().x() + right.sceneBoundingRect().center().x()) / 2,
                (left.sceneBoundingRect().center().y() + right.sceneBoundingRect().center().y()) / 2
            )
            label.setToolTip(f"{link.evidence_note}\n{link.evidence_url}")
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-80, -80, 80, 80))
        self.status.setText(f"Карточек: {len(records)} · подтверждения связей хранятся отдельно")

    def create_link(self):
        selected = [item for item in self.scene.selectedItems() if isinstance(item, RecordCard)]
        if len(selected) != 2:
            QMessageBox.information(self, "Связь", "Выберите ровно две карточки.")
            return
        label, ok = QInputDialog.getText(self, "Тип связи", "Краткая подпись связи:")
        if not ok or not label.strip():
            return
        url, ok = QInputDialog.getText(self, "Источник", "URL публичного источника, подтверждающего связь:")
        if not ok or not url.strip() or not url.strip().startswith(("https://", "http://")):
            QMessageBox.warning(self, "Источник", "Укажите HTTP(S)-ссылку на источник.")
            return
        note, ok = QInputDialog.getMultiLineText(self, "Пояснение", "Что именно подтверждает источник?")
        if not ok or not note.strip():
            return
        left_id, right_id = sorted([selected[0].record_id, selected[1].record_id])
        with SessionLocal() as session:
            existing = session.scalar(select(BoardLink).where(
                BoardLink.left_record_id == left_id,
                BoardLink.right_record_id == right_id,
                BoardLink.evidence_url == url.strip()
            ))
            if existing:
                QMessageBox.information(self, "Связь", "Такая связь с этим источником уже существует.")
                return
            session.add(BoardLink(
                left_record_id=left_id, right_record_id=right_id,
                label=label.strip(), evidence_url=url.strip(), evidence_note=note.strip()
            ))
            session.commit()
        self.reload()
