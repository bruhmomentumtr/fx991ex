"""Qt6 compatibility layer supporting both PySide6 and PyQt6 (for Raspberry Pi ARMv6/ARMv7)."""

from __future__ import annotations

import os

QT_BINDING: str = ""

try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
    from PySide6.QtGui import (
        QAction,
        QColor,
        QFont,
        QFontMetricsF,
        QImage,
        QKeyEvent,
        QKeySequence,
        QMouseEvent,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
    )
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFileDialog,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSpinBox,
        QSplitter,
        QStackedWidget,
        QTableWidget,
        QTableWidgetItem,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    QT_BINDING = "PySide6"
    os.environ.setdefault("QT_API", "pyside6")
except ImportError:
    os.environ["QT_API"] = "pyqt6"
    from PyQt6 import QtCore, QtGui, QtWidgets  # type: ignore[no-redef]
    from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer  # type: ignore[no-redef]
    from PyQt6.QtCore import pyqtSignal as Signal  # type: ignore[no-redef]
    from PyQt6.QtGui import (  # type: ignore[no-redef]
        QAction,
        QColor,
        QFont,
        QFontMetricsF,
        QImage,
        QKeyEvent,
        QKeySequence,
        QMouseEvent,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
    )
    from PyQt6.QtWidgets import (  # type: ignore[no-redef]
        QApplication,
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFileDialog,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSpinBox,
        QSplitter,
        QStackedWidget,
        QTableWidget,
        QTableWidgetItem,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    QT_BINDING = "PyQt6"

__all__ = [
    "QT_BINDING",
    "QtCore",
    "QtGui",
    "QtWidgets",
    "QPointF",
    "QRectF",
    "Qt",
    "QTimer",
    "Signal",
    "QAction",
    "QColor",
    "QFont",
    "QFontMetricsF",
    "QImage",
    "QKeyEvent",
    "QKeySequence",
    "QMouseEvent",
    "QPainter",
    "QPainterPath",
    "QPen",
    "QPixmap",
    "QApplication",
    "QCheckBox",
    "QComboBox",
    "QDoubleSpinBox",
    "QFileDialog",
    "QFrame",
    "QGridLayout",
    "QHBoxLayout",
    "QHeaderView",
    "QLabel",
    "QLineEdit",
    "QMainWindow",
    "QMessageBox",
    "QPlainTextEdit",
    "QPushButton",
    "QScrollArea",
    "QSizePolicy",
    "QSpinBox",
    "QSplitter",
    "QStackedWidget",
    "QTableWidget",
    "QTableWidgetItem",
    "QTabWidget",
    "QVBoxLayout",
    "QWidget",
]
