"""Calculation History, Pinned Favorites & Markdown Export View."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...core.history import HistoryManager
from ...i18n import tr


class HistoryView(QWidget):
    """Searchable persistent calculation history with pinning and Markdown export."""

    rerun_query = Signal(str)

    def __init__(self, history: HistoryManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.history = history

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)

        top = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Geçmişte ara...")
        self.search_edit.textChanged.connect(self.refresh)
        top.addWidget(self.search_edit, stretch=1)

        pin_btn = QPushButton("★ Sabitle / Kaldır")
        pin_btn.clicked.connect(self._toggle_pin)
        top.addWidget(pin_btn)

        rerun_btn = QPushButton("↗ Tekrar Çöz")
        rerun_btn.setObjectName("PrimaryBtn")
        rerun_btn.clicked.connect(self._rerun_selected)
        top.addWidget(rerun_btn)

        exp_btn = QPushButton(tr("export_md"))
        exp_btn.clicked.connect(self._export_md)
        top.addWidget(exp_btn)

        clr_btn = QPushButton("Sabitlenmeyenleri Temizle")
        clr_btn.clicked.connect(self._clear_unpinned)
        top.addWidget(clr_btn)
        root.addLayout(top)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["★", "Zaman", "Mod", "Sorgu", "Sonuç"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self._rerun_selected())
        root.addWidget(self.table, stretch=1)

        self._visible_indices: list[int] = []
        self.refresh()

    def refresh(self) -> None:
        q = self.search_edit.text().strip().lower()
        self._visible_indices = []
        rows = []
        for idx, e in enumerate(self.history.entries):
            if not q or q in e.query.lower() or q in e.result.lower() or q in e.mode.lower():
                self._visible_indices.append(idx)
                rows.append(e)

        self.table.setRowCount(len(rows))
        for r, e in enumerate(rows):
            self.table.setItem(r, 0, QTableWidgetItem("★" if e.pinned else ""))
            self.table.setItem(r, 1, QTableWidgetItem(e.timestamp))
            self.table.setItem(r, 2, QTableWidgetItem(e.mode))
            self.table.setItem(r, 3, QTableWidgetItem(e.query))
            self.table.setItem(r, 4, QTableWidgetItem(e.result))

    def _toggle_pin(self) -> None:
        r = self.table.currentRow()
        if 0 <= r < len(self._visible_indices):
            self.history.toggle_pin(self._visible_indices[r])
            self.refresh()

    def _rerun_selected(self) -> None:
        r = self.table.currentRow()
        if 0 <= r < len(self._visible_indices):
            entry = self.history.entries[self._visible_indices[r]]
            self.rerun_query.emit(entry.query)

    def _clear_unpinned(self) -> None:
        self.history.clear_unpinned()
        self.refresh()

    def _export_md(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Markdown", "fx991ex_history.md", "Markdown (*.md)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.history.export_markdown())
