"""WolframAlpha-style Result Pods and Photomath-style Step-by-Step solution widgets."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...core.smart_solver import ResultPod
from ...core.steps import SolutionStep
from ...i18n import tr
from ..math_render import render_latex_pixmap
from ..theme import get_palette


class MathLabel(QLabel):
    """Displays a LaTeX math formula as a crisp HiDPI pixmap, with clean plain fallback."""

    def __init__(self, latex: str = "", plain: str = "", fontsize: int = 14, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.setWordWrap(True)
        self._latex = latex
        self._plain = plain
        self._fontsize = fontsize
        self.set_math(latex, plain)

    def set_math(self, latex: str, plain: str = "") -> None:
        self._latex = latex
        self._plain = plain
        p = get_palette()
        if latex:
            pix = render_latex_pixmap(latex, color=p.text, fontsize=self._fontsize)
            if pix is not None:
                self.setText("")
                self.setPixmap(pix)
                logical_h = max(24, int(pix.height() / pix.devicePixelRatio()) + 6)
                self.setMinimumHeight(logical_h)
                return
        self.clear()
        self.setMinimumHeight(20)
        self.setText(plain or latex)
        self.setStyleSheet(f"font-family: 'JetBrains Mono', 'Consolas', monospace; font-size: {self._fontsize}px; color: {p.text};")

    def refresh_theme(self) -> None:
        self.set_math(self._latex, self._plain)


class ResultPodCard(QFrame):
    """Single WolframAlpha-style output pod with rendered LaTeX + Copy buttons."""

    def __init__(self, pod: ResultPod, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.pod = pod
        self.setObjectName("PodCardHighlight" if pod.highlight else "PodCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(6)

        header = QHBoxLayout()
        title_lbl = QLabel(pod.title)
        title_lbl.setObjectName("Muted")
        title_lbl.setStyleSheet("font-weight: 700; font-size: 12px;")
        header.addWidget(title_lbl)

        if pod.badge:
            badge = QLabel(pod.badge)
            badge.setObjectName("Badge")
            header.addWidget(badge)

        header.addStretch()

        if pod.plain:
            copy_btn = QPushButton(tr("copy_btn"))
            copy_btn.setObjectName("SmallBtn")
            copy_btn.clicked.connect(lambda: self._copy_text(pod.plain, copy_btn))
            header.addWidget(copy_btn)

        if pod.latex:
            copy_tex = QPushButton("LaTeX")
            copy_tex.setObjectName("SmallBtn")
            copy_tex.clicked.connect(lambda: self._copy_text(pod.latex, copy_tex))
            header.addWidget(copy_tex)

        layout.addLayout(header)

        if pod.latex:
            math_lbl = MathLabel(pod.latex, pod.plain, fontsize=16 if pod.highlight else 13)
            layout.addWidget(math_lbl)
        if pod.plain and (not pod.latex or pod.plain != pod.latex):
            plain_lbl = QLabel(pod.plain)
            plain_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            plain_lbl.setWordWrap(True)
            if pod.latex:
                plain_lbl.setObjectName("Muted")
            else:
                plain_lbl.setStyleSheet("font-size: 14px; font-weight: 600;")
            layout.addWidget(plain_lbl)

    @staticmethod
    def _copy_text(text: str, btn: QPushButton) -> None:
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(text)
        orig = btn.text()
        btn.setText("✓")
        btn.setToolTip(tr("copied"))
        btn.setProperty("orig", orig)


class StepByStepWidget(QFrame):
    """Photomath-style expandable step-by-step solution viewer."""

    def __init__(self, steps: list[SolutionStep], expanded: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StepCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._expanded = expanded

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 12)
        root.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel(f"✦ {tr('steps_title')} ({len(steps)})")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.toggle_btn = QPushButton(tr("hide_steps") if expanded else tr("show_steps"))
        self.toggle_btn.setObjectName("SmallBtn")
        self.toggle_btn.clicked.connect(self._toggle)
        header.addWidget(self.toggle_btn)
        root.addLayout(header)

        self.body = QWidget()
        self.body.setObjectName("StepBody")
        self.body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        body_lay = QVBoxLayout(self.body)
        body_lay.setContentsMargins(0, 4, 0, 0)
        body_lay.setSpacing(8)

        for idx, step in enumerate(steps, start=1):
            row_frame = QFrame()
            row_frame.setObjectName("StepRow")
            row_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            row_lay = QHBoxLayout(row_frame)
            row_lay.setContentsMargins(10, 8, 10, 8)
            row_lay.setSpacing(10)

            num_badge = QLabel(str(idx))
            num_badge.setObjectName("StepBadge")
            num_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_lay.addWidget(num_badge, alignment=Qt.AlignmentFlag.AlignTop)

            content = QVBoxLayout()
            content.setContentsMargins(0, 0, 0, 0)
            content.setSpacing(4)
            st_title = QLabel(step.title)
            st_title.setStyleSheet("font-weight: 700; font-size: 13px;")
            content.addWidget(st_title)

            if step.explanation:
                exp_lbl = QLabel(step.explanation)
                exp_lbl.setObjectName("Muted")
                exp_lbl.setWordWrap(True)
                content.addWidget(exp_lbl)

            if step.latex:
                math_lbl = MathLabel(step.latex, step.plain, fontsize=13)
                content.addWidget(math_lbl)

            row_lay.addLayout(content, stretch=1)
            body_lay.addWidget(row_frame)

        self.body.setVisible(expanded)
        root.addWidget(self.body)

    def _toggle(self) -> None:
        self._expanded = not self._expanded
        self.body.setVisible(self._expanded)
        self.toggle_btn.setText(tr("hide_steps") if self._expanded else tr("show_steps"))
