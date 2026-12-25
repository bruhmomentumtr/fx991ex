"""Modern Dark (ClassWiz Obsidian) and Light (Wolfram Clean) QSS themes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    name: str
    is_dark: bool
    bg: str
    sidebar: str
    surface: str
    surface_alt: str
    border: str
    text: str
    text_muted: str
    accent: str
    accent_hover: str
    emerald: str
    amber: str
    rose: str
    danger: str
    plot_bg: str
    plot_grid: str


DARK_PALETTE = ThemePalette(
    name="dark",
    is_dark=True,
    bg="#0D111A",
    sidebar="#111725",
    surface="#161E2E",
    surface_alt="#1E293D",
    border="#283650",
    text="#F1F5F9",
    text_muted="#94A3B8",
    accent="#38BDF8",
    accent_hover="#0EA5E9",
    emerald="#10B981",
    amber="#F59E0B",
    rose="#F43F5E",
    danger="#EF4444",
    plot_bg="#121927",
    plot_grid="#26334D",
)

LIGHT_PALETTE = ThemePalette(
    name="light",
    is_dark=False,
    bg="#F4F7FB",
    sidebar="#FFFFFF",
    surface="#FFFFFF",
    surface_alt="#EDF2F8",
    border="#D6E0EE",
    text="#0F172A",
    text_muted="#475569",
    accent="#0284C7",
    accent_hover="#0369A1",
    emerald="#059669",
    amber="#D97706",
    rose="#E11D48",
    danger="#DC2626",
    plot_bg="#FFFFFF",
    plot_grid="#E2E8F0",
)

_CURRENT_PALETTE: ThemePalette = DARK_PALETTE


def get_palette() -> ThemePalette:
    return _CURRENT_PALETTE


def set_theme(dark: bool) -> ThemePalette:
    global _CURRENT_PALETTE
    _CURRENT_PALETTE = DARK_PALETTE if dark else LIGHT_PALETTE
    return _CURRENT_PALETTE


def build_stylesheet(p: ThemePalette) -> str:
    return f"""
    QMainWindow, QWidget {{
        background-color: {p.bg};
        color: {p.text};
        font-family: "Inter", "Segoe UI", "Ubuntu", "Helvetica Neue", sans-serif;
        font-size: 13px;
    }}

    QLabel {{
        background-color: transparent;
    }}

    QFrame#Sidebar {{
        background-color: {p.sidebar};
        border-right: 1px solid {p.border};
    }}

    QFrame#TopBar {{
        background-color: {p.sidebar};
        border-bottom: 1px solid {p.border};
    }}

    QFrame#Card, QFrame#PodCard, QFrame#StepCard {{
        background-color: {p.surface};
        border: 1px solid {p.border};
        border-radius: 12px;
    }}

    QFrame#StepRow {{
        background-color: {p.surface_alt};
        border: 1px solid {p.border};
        border-radius: 8px;
    }}

    QWidget#StepBody {{
        background-color: transparent;
    }}

    QFrame#PodCardHighlight {{
        background-color: {p.surface};
        border: 1.5px solid {p.accent};
        border-radius: 12px;
    }}

    QFrame#DisplayBox {{
        background-color: {p.surface};
        border: 1.5px solid {p.border};
        border-radius: 14px;
    }}

    QLabel#Muted {{
        color: {p.text_muted};
        font-size: 12px;
    }}

    QLabel#SectionTitle {{
        font-size: 15px;
        font-weight: 700;
        color: {p.text};
    }}

    QLabel#Badge {{
        background-color: {p.surface_alt};
        color: {p.accent};
        border: 1px solid {p.border};
        border-radius: 6px;
        padding: 2px 8px;
        font-size: 11px;
        font-weight: 700;
    }}

    QLabel#StepBadge {{
        background-color: {p.emerald};
        color: #FFFFFF;
        border-radius: 12px;
        font-weight: 700;
        font-size: 12px;
        min-width: 24px;
        max-width: 24px;
        min-height: 24px;
        max-height: 24px;
    }}

    QPushButton {{
        background-color: {p.surface_alt};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 6px 12px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        border-color: {p.accent};
        background-color: {p.surface};
    }}
    QPushButton:pressed {{
        background-color: {p.border};
    }}

    QPushButton#PrimaryBtn {{
        background-color: {p.accent};
        color: #FFFFFF;
        border: none;
        border-radius: 9px;
        padding: 8px 16px;
        font-weight: 700;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {p.accent_hover};
    }}

    QPushButton#EmeraldBtn {{
        background-color: {p.emerald};
        color: #FFFFFF;
        border: none;
        border-radius: 9px;
        padding: 8px 16px;
        font-weight: 700;
    }}

    QPushButton#SmallBtn {{
        padding: 4px 10px;
        font-size: 11px;
        border-radius: 6px;
    }}

    QPushButton#NavBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 10px;
        text-align: left;
        padding: 9px 12px;
        font-weight: 600;
        color: {p.text_muted};
    }}
    QPushButton#NavBtn:hover {{
        background-color: {p.surface_alt};
        color: {p.text};
    }}
    QPushButton#NavBtn[active="true"] {{
        background-color: {p.surface_alt};
        border: 1px solid {p.accent};
        color: {p.accent};
    }}

    QPushButton#ChipBtn {{
        background-color: {p.surface_alt};
        color: {p.text_muted};
        border: 1px solid {p.border};
        border-radius: 14px;
        padding: 4px 11px;
        font-size: 11px;
        font-weight: 600;
    }}
    QPushButton#ChipBtn:hover {{
        border-color: {p.accent};
        color: {p.text};
    }}

    /* Casio fx-991EX Keypad Styling */
    QPushButton#KeyNum {{
        background-color: {p.surface};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 4px 4px;
        font-size: 15px;
        font-weight: 700;
        min-height: 36px;
    }}
    QPushButton#KeyNum:hover {{
        border-color: {p.accent};
    }}
    QPushButton#KeyFn {{
        background-color: {p.surface_alt};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: 7px;
        padding: 4px 2px;
        font-size: 12px;
        font-weight: 600;
        min-height: 32px;
    }}
    QPushButton#KeyFn:hover {{
        border-color: {p.accent};
    }}
    QPushButton#KeyOp {{
        background-color: {p.surface_alt};
        color: {p.accent};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 4px 4px;
        font-size: 15px;
        font-weight: 700;
        min-height: 36px;
    }}
    QPushButton#KeyDanger {{
        background-color: {p.danger};
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        padding: 4px 4px;
        font-size: 13px;
        font-weight: 700;
        min-height: 36px;
    }}
    QPushButton#KeyShift {{
        background-color: {p.surface_alt};
        color: {p.amber};
        border: 1.5px solid {p.amber};
        border-radius: 8px;
        padding: 4px 4px;
        font-size: 11px;
        font-weight: 800;
        min-height: 32px;
    }}
    QPushButton#KeyShift[checked="true"] {{
        background-color: {p.amber};
        color: #0F172A;
    }}
    QPushButton#KeyAlpha {{
        background-color: {p.surface_alt};
        color: {p.rose};
        border: 1.5px solid {p.rose};
        border-radius: 8px;
        padding: 4px 4px;
        font-size: 11px;
        font-weight: 800;
        min-height: 32px;
    }}
    QPushButton#KeyAlpha[checked="true"] {{
        background-color: {p.rose};
        color: #FFFFFF;
    }}
    QPushButton#KeyEq {{
        background-color: {p.accent};
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        font-size: 16px;
        font-weight: 800;
        min-height: 36px;
    }}
    QPushButton#KeyEq:hover {{
        background-color: {p.accent_hover};
    }}

    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
        background-color: {p.surface_alt};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: 8px;
        padding: 7px 10px;
        selection-background-color: {p.accent};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
        border: 1.5px solid {p.accent};
    }}
    QLineEdit#SmartInput {{
        background-color: {p.surface};
        border: 2px solid {p.border};
        border-radius: 12px;
        padding: 11px 14px;
        font-size: 15px;
        font-family: "JetBrains Mono", "Fira Code", "Consolas", monospace;
    }}
    QLineEdit#SmartInput:focus {{
        border: 2px solid {p.accent};
    }}

    QTabWidget::pane {{
        border: 1px solid {p.border};
        border-radius: 10px;
        background-color: {p.surface};
        padding: 8px;
    }}
    QTabBar::tab {{
        background-color: {p.surface_alt};
        color: {p.text_muted};
        border: 1px solid {p.border};
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 8px 16px;
        margin-right: 4px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        background-color: {p.surface};
        color: {p.accent};
        border-color: {p.accent};
    }}

    QTableWidget, QTableView {{
        background-color: {p.surface};
        alternate-background-color: {p.surface_alt};
        color: {p.text};
        gridline-color: {p.border};
        border: 1px solid {p.border};
        border-radius: 8px;
    }}
    QHeaderView::section {{
        background-color: {p.surface_alt};
        color: {p.text_muted};
        border: 1px solid {p.border};
        padding: 5px 8px;
        font-weight: 700;
    }}

    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p.text_muted};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
