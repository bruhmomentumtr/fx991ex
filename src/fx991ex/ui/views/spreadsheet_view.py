"""Interactive Casio fx-991EX Mode 8 Spreadsheet View with Formula Bar & CSV Export."""

from __future__ import annotations

import csv

from fx991ex.ui.qt_compat import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...core.spreadsheet import SpreadsheetEngine, col_index_to_letter
from ...i18n import tr


class SpreadsheetView(QWidget):
    """Mini-Excel spreadsheet supporting =SUM(A1:A5), =AVG(...), =A1*2+B1, CSV I/O."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine = SpreadsheetEngine(rows=25, cols=8)
        self._updating = False

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)

        # Formula bar
        bar = QHBoxLayout()
        self.cell_lbl = QLabel("A1")
        self.cell_lbl.setObjectName("Badge")
        self.cell_lbl.setMinimumWidth(42)
        bar.addWidget(self.cell_lbl)

        bar.addWidget(QLabel("fx:"))
        self.formula_edit = QLineEdit()
        self.formula_edit.setPlaceholderText("Değer veya formül yazın: =SUM(A1:A5), =AVG(B1:B5), =A1^2 + 3")
        self.formula_edit.returnPressed.connect(self._apply_formula_bar)
        bar.addWidget(self.formula_edit, stretch=1)

        recalc_btn = QPushButton("⚡ Yeniden Hesapla")
        recalc_btn.setObjectName("PrimaryBtn")
        recalc_btn.clicked.connect(self._recalc_all)
        bar.addWidget(recalc_btn)

        imp_btn = QPushButton(tr("import_csv"))
        imp_btn.clicked.connect(self._import_csv)
        bar.addWidget(imp_btn)

        exp_btn = QPushButton(tr("export_csv"))
        exp_btn.clicked.connect(self._export_csv)
        bar.addWidget(exp_btn)
        root.addLayout(bar)

        self.table = QTableWidget(self.engine.rows, self.engine.cols)
        self.table.setHorizontalHeaderLabels([col_index_to_letter(c) for c in range(self.engine.cols)])
        self.table.currentCellChanged.connect(self._on_cell_selected)
        self.table.cellChanged.connect(self._on_cell_edited)
        root.addWidget(self.table, stretch=1)

        self._seed_demo_data()

    def _seed_demo_data(self) -> None:
        demo = {
            (0, 0): "x",
            (0, 1): "x²",
            (0, 2): "2x+1",
            (1, 0): "1",
            (2, 0): "2",
            (3, 0): "3",
            (4, 0): "4",
            (5, 0): "5",
            (1, 1): "=A2^2",
            (2, 1): "=A3^2",
            (3, 1): "=A4^2",
            (4, 1): "=A5^2",
            (5, 1): "=A6^2",
            (1, 2): "=2*A2+1",
            (2, 2): "=2*A3+1",
            (3, 2): "=2*A4+1",
            (4, 2): "=2*A5+1",
            (5, 2): "=2*A6+1",
            (6, 0): "SUM",
            (6, 1): "=SUM(B2:B6)",
            (6, 2): "=SUM(C2:C6)",
            (7, 0): "AVG",
            (7, 1): "=AVG(B2:B6)",
            (7, 2): "=AVG(C2:C6)",
        }
        for (r, c), val in demo.items():
            self.engine.set_cell(r, c, val)
        self._recalc_all()

    def _on_cell_selected(self, row: int, col: int, _pr: int, _pc: int) -> None:
        if row < 0 or col < 0:
            return
        self.cell_lbl.setText(f"{col_index_to_letter(col)}{row + 1}")
        self.formula_edit.setText(self.engine.get_raw(row, col))

    def _apply_formula_bar(self) -> None:
        r = max(0, self.table.currentRow())
        c = max(0, self.table.currentColumn())
        self.engine.set_cell(r, c, self.formula_edit.text())
        self._recalc_all()

    def _on_cell_edited(self, row: int, col: int) -> None:
        if self._updating:
            return
        it = self.table.item(row, col)
        txt = it.text() if it else ""
        self.engine.set_cell(row, col, txt)
        self._recalc_all()

    def _recalc_all(self) -> None:
        self._updating = True
        try:
            self.engine.recalculate()
            for r in range(self.engine.rows):
                for c in range(self.engine.cols):
                    disp = self.engine.get_display(r, c)
                    it = self.table.item(r, c)
                    if disp:
                        if it is None:
                            self.table.setItem(r, c, QTableWidgetItem(disp))
                        else:
                            it.setText(disp)
                    elif it is not None:
                        it.setText("")
        finally:
            self._updating = False

    def _import_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import CSV", "", "CSV (*.csv)")
        if not path:
            return
        self.engine.raw.clear()
        with open(path, encoding="utf-8") as fh:
            for r, row in enumerate(csv.reader(fh)):
                if r >= self.engine.rows:
                    break
                for c, val in enumerate(row):
                    if c < self.engine.cols:
                        self.engine.set_cell(r, c, val)
        self._recalc_all()

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "spreadsheet.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            for r in range(self.engine.rows):
                row_vals = [self.engine.get_display(r, c) for c in range(self.engine.cols)]
                if any(row_vals):
                    writer.writerow(row_vals)
