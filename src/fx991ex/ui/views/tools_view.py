"""All-in-One Scientific Constants (47 CODATA), Unit Converter, Chemistry & Engineering View."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.chemistry import ELEMENTS, analyze_molar_mass
from ...core.constants import search_constants
from ...core.engineering import compound_interest, loan_payment, ohms_law, parallel_resistors, rlc_resonance
from ...core.smart_solver import ResultPod
from ...core.units import UNIT_CATEGORIES, convert_unit
from ...i18n import tr
from ..widgets.result_cards import ResultPodCard


class ToolsView(QWidget):
    """47 CODATA Constants, Unit Converter, Chemistry Molar Mass/Periodic Table & Engineering."""

    send_to_calc = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)

        tabs = QTabWidget()
        tabs.addTab(self._build_constants_tab(), "47 CODATA Sabitleri")
        tabs.addTab(self._build_units_tab(), "Birim Dönüştürücü")
        tabs.addTab(self._build_chemistry_tab(), "Kimya && Periyodik Tablo")
        tabs.addTab(self._build_engineering_tab(), "Elektronik && Finans")
        root.addWidget(tabs)

    @staticmethod
    def _clear_box(lay: QVBoxLayout) -> None:
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    # --- Tab 1: 47 Scientific Constants ---
    def _build_constants_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        top = QHBoxLayout()
        self.const_search = QLineEdit()
        self.const_search.setPlaceholderText("Sabit ara (örn. Planck, c, Avogadro, g, Boltzmann)...")
        self.const_search.textChanged.connect(self._populate_constants)
        top.addWidget(self.const_search, stretch=1)

        ins_btn = QPushButton(f"↗ {tr('insert_to_calc')}")
        ins_btn.setObjectName("PrimaryBtn")
        ins_btn.clicked.connect(self._send_selected_constant)
        top.addWidget(ins_btn)
        lay.addLayout(top)

        self.const_table = QTableWidget(0, 6)
        self.const_table.setHorizontalHeaderLabels(["#", "Sembol", "İsim (TR)", "Name (EN)", "Değer", "Birim"])
        self.const_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.const_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.const_table.cellDoubleClicked.connect(lambda _r, _c: self._send_selected_constant())
        lay.addWidget(self.const_table, stretch=1)

        self._populate_constants("")
        return w

    def _populate_constants(self, query: str) -> None:
        items = search_constants(query)
        self.const_table.setRowCount(len(items))
        for r, c in enumerate(items):
            self.const_table.setItem(r, 0, QTableWidgetItem(str(c.index)))
            self.const_table.setItem(r, 1, QTableWidgetItem(c.symbol))
            self.const_table.setItem(r, 2, QTableWidgetItem(c.name_tr))
            self.const_table.setItem(r, 3, QTableWidgetItem(c.name_en))
            self.const_table.setItem(r, 4, QTableWidgetItem(f"{c.value:.10g}"))
            self.const_table.setItem(r, 5, QTableWidgetItem(c.unit))

    def _send_selected_constant(self) -> None:
        r = self.const_table.currentRow()
        if r >= 0:
            it = self.const_table.item(r, 4)
            if it:
                self.send_to_calc.emit(it.text())

    # --- Tab 2: Unit Converter ---
    def _build_units_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Kategori:"))
        self.unit_cat = QComboBox()
        self.unit_cat.addItems(list(UNIT_CATEGORIES.keys()))
        self.unit_cat.currentTextChanged.connect(self._on_unit_cat)
        r1.addWidget(self.unit_cat, stretch=1)
        lay.addLayout(r1)

        r2 = QHBoxLayout()
        self.unit_val = QLineEdit("100")
        self.unit_val.setObjectName("SmartInput")
        self.unit_val.textChanged.connect(self._convert_units)
        r2.addWidget(self.unit_val)

        self.unit_from = QComboBox()
        self.unit_from.currentTextChanged.connect(self._convert_units)
        r2.addWidget(self.unit_from)

        swap_btn = QPushButton("⇄")
        swap_btn.clicked.connect(self._swap_units)
        r2.addWidget(swap_btn)

        self.unit_to = QComboBox()
        self.unit_to.currentTextChanged.connect(self._convert_units)
        r2.addWidget(self.unit_to)
        lay.addLayout(r2)

        self.unit_pod_box = QVBoxLayout()
        lay.addLayout(self.unit_pod_box)
        lay.addStretch()

        self._on_unit_cat(self.unit_cat.currentText())
        return w

    def _on_unit_cat(self, cat: str) -> None:
        units = list(UNIT_CATEGORIES[cat].keys())
        self.unit_from.blockSignals(True)
        self.unit_to.blockSignals(True)
        self.unit_from.clear()
        self.unit_to.clear()
        self.unit_from.addItems(units)
        self.unit_to.addItems(units)
        if len(units) > 1:
            self.unit_to.setCurrentIndex(1)
        self.unit_from.blockSignals(False)
        self.unit_to.blockSignals(False)
        self._convert_units()

    def _swap_units(self) -> None:
        i1, i2 = self.unit_from.currentIndex(), self.unit_to.currentIndex()
        self.unit_from.setCurrentIndex(i2)
        self.unit_to.setCurrentIndex(i1)

    def _convert_units(self) -> None:
        self._clear_box(self.unit_pod_box)
        try:
            v = float(self.unit_val.text().strip() or "0")
            cat = self.unit_cat.currentText()
            fu = self.unit_from.currentText()
            tu = self.unit_to.currentText()
            if not fu or not tu:
                return
            out = convert_unit(v, fu, tu, category=cat)
            self.unit_pod_box.addWidget(
                ResultPodCard(
                    ResultPod(
                        "Dönüşüm Sonucu",
                        latex=f"{v:g}\\,\\text{{{fu}}} = {out:.10g}\\,\\text{{{tu}}}",
                        plain=f"{v:g} {fu} = {out:.10g} {tu}",
                        highlight=True,
                        badge=cat.split("/")[0].strip(),
                    )
                )
            )
        except Exception as exc:
            self.unit_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 3: Chemistry Molar Mass & Periodic Table ---
    def _build_chemistry_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Kimyasal Formül:"))
        self.chem_edit = QLineEdit("CuSO4·5H2O")
        self.chem_edit.setObjectName("SmartInput")
        self.chem_edit.returnPressed.connect(self._calc_chem)
        r1.addWidget(self.chem_edit, stretch=1)
        btn = QPushButton("⚡ Mol Kütlesi Hesapla")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._calc_chem)
        r1.addWidget(btn)
        lay.addLayout(r1)

        self.chem_pod_box = QVBoxLayout()
        lay.addLayout(self.chem_pod_box)

        self.el_table = QTableWidget(len(ELEMENTS), 5)
        self.el_table.setHorizontalHeaderLabels(["Z", "Sembol", "Element", "Atom Kütlesi (g/mol)", "Kategori"])
        self.el_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for r, el in enumerate(ELEMENTS):
            self.el_table.setItem(r, 0, QTableWidgetItem(str(el.number)))
            self.el_table.setItem(r, 1, QTableWidgetItem(el.symbol))
            self.el_table.setItem(r, 2, QTableWidgetItem(el.name))
            self.el_table.setItem(r, 3, QTableWidgetItem(f"{el.mass:.4f}"))
            self.el_table.setItem(r, 4, QTableWidgetItem(el.category))
        lay.addWidget(self.el_table, stretch=1)

        self._calc_chem()
        return w

    def _calc_chem(self) -> None:
        self._clear_box(self.chem_pod_box)
        try:
            rep = analyze_molar_mass(self.chem_edit.text().strip())
            comp = "   |   ".join(f"{el}×{cnt}: {rep.percentages[el]:.2f}%" for el, cnt in rep.counts.items())
            self.chem_pod_box.addWidget(
                ResultPodCard(
                    ResultPod(
                        f"Mol Kütlesi — {rep.formula}",
                        latex=f"M = {rep.molar_mass:.4f}\\ \\text{{g/mol}}",
                        plain=f"{rep.molar_mass:.4f} g/mol\n{comp}",
                        highlight=True,
                        badge="CHEM",
                    )
                )
            )
        except Exception as exc:
            self.chem_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 4: Electronics & Finance ---
    def _build_engineering_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        # Ohm's Law
        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Ohm Yasası (2 değer girin) — V:"))
        self.ohm_v = QLineEdit("12")
        self.ohm_v.setFixedWidth(65)
        r1.addWidget(self.ohm_v)
        r1.addWidget(QLabel("I (A):"))
        self.ohm_i = QLineEdit("")
        self.ohm_i.setFixedWidth(65)
        r1.addWidget(self.ohm_i)
        r1.addWidget(QLabel("R (Ω):"))
        self.ohm_r = QLineEdit("100")
        self.ohm_r.setFixedWidth(65)
        r1.addWidget(self.ohm_r)
        r1.addWidget(QLabel("P (W):"))
        self.ohm_p = QLineEdit("")
        self.ohm_p.setFixedWidth(65)
        r1.addWidget(self.ohm_p)
        b_ohm = QPushButton("Ohm Hesapla")
        b_ohm.setObjectName("PrimaryBtn")
        b_ohm.clicked.connect(self._calc_ohm)
        r1.addWidget(b_ohm)
        r1.addStretch()
        lay.addLayout(r1)

        # Parallel R + RLC
        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Paralel Dirençler (Ω):"))
        self.par_r = QLineEdit("100, 220, 330")
        r2.addWidget(self.par_r)
        b_par = QPushButton("R_eq")
        b_par.clicked.connect(self._calc_par_r)
        r2.addWidget(b_par)

        r2.addWidget(QLabel("RLC — L(mH):"))
        self.rlc_l = QLineEdit("10")
        self.rlc_l.setFixedWidth(60)
        r2.addWidget(self.rlc_l)
        r2.addWidget(QLabel("C(µF):"))
        self.rlc_c = QLineEdit("1")
        self.rlc_c.setFixedWidth(60)
        r2.addWidget(self.rlc_c)
        b_rlc = QPushButton("Rezonans f₀")
        b_rlc.clicked.connect(self._calc_rlc)
        r2.addWidget(b_rlc)
        lay.addLayout(r2)

        # Finance: Loan & Compound Interest
        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Finans — Anapara:"))
        self.fin_p = QLineEdit("100000")
        self.fin_p.setFixedWidth(90)
        r3.addWidget(self.fin_p)
        r3.addWidget(QLabel("Yıllık Faiz (%):"))
        self.fin_r = QLineEdit("18")
        self.fin_r.setFixedWidth(60)
        r3.addWidget(self.fin_r)
        r3.addWidget(QLabel("Süre (Yıl / Ay):"))
        self.fin_t = QLineEdit("24")
        self.fin_t.setFixedWidth(60)
        r3.addWidget(self.fin_t)
        b_loan = QPushButton("Kredi Taksit (Ay)")
        b_loan.setObjectName("EmeraldBtn")
        b_loan.clicked.connect(self._calc_loan)
        r3.addWidget(b_loan)
        b_comp = QPushButton("Bileşik Faiz (Yıl)")
        b_comp.clicked.connect(self._calc_compound)
        r3.addWidget(b_comp)
        r3.addStretch()
        lay.addLayout(r3)

        self.eng_pod_box = QVBoxLayout()
        lay.addLayout(self.eng_pod_box)
        lay.addStretch()
        return w

    def _show_eng_dict(self, title: str, data: dict[str, float]) -> None:
        self._clear_box(self.eng_pod_box)
        txt = "   |   ".join(f"{k}: {v:.6g}" for k, v in data.items())
        self.eng_pod_box.addWidget(ResultPodCard(ResultPod(title, plain=txt, highlight=True, badge="ENG")))

    def _calc_ohm(self) -> None:
        try:
            def _opt(ed: QLineEdit) -> float | None:
                return float(ed.text().strip()) if ed.text().strip() else None

            res = ohms_law(_opt(self.ohm_v), _opt(self.ohm_i), _opt(self.ohm_r), _opt(self.ohm_p))
            self._show_eng_dict("Ohm Yasası Sonucu", res)
        except Exception as exc:
            self._clear_box(self.eng_pod_box)
            self.eng_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _calc_par_r(self) -> None:
        try:
            vals = [float(t) for t in self.par_r.text().replace(",", " ").split() if t.strip()]
            req = parallel_resistors(vals)
            self._show_eng_dict("Paralel Eşdeğer Direnç", {"R_eq (Ω)": req, "Series Sum (Ω)": sum(vals)})
        except Exception as exc:
            self._clear_box(self.eng_pod_box)
            self.eng_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _calc_rlc(self) -> None:
        try:
            l_h = float(self.rlc_l.text().strip()) * 1e-3
            c_f = float(self.rlc_c.text().strip()) * 1e-6
            self._show_eng_dict("LC / RLC Rezonans", rlc_resonance(l_h, c_f))
        except Exception as exc:
            self._clear_box(self.eng_pod_box)
            self.eng_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _calc_loan(self) -> None:
        try:
            res = loan_payment(float(self.fin_p.text()), float(self.fin_r.text()), int(float(self.fin_t.text())))
            self._show_eng_dict("Aylık Kredi / Taksit Planı", res)
        except Exception as exc:
            self._clear_box(self.eng_pod_box)
            self.eng_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _calc_compound(self) -> None:
        try:
            res = compound_interest(float(self.fin_p.text()), float(self.fin_r.text()), float(self.fin_t.text()))
            self._show_eng_dict("Bileşik Faiz Hesabı", res)
        except Exception as exc:
            self._clear_box(self.eng_pod_box)
            self.eng_pod_box.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))
