"""Utilidades de interfaz compartidas."""
from __future__ import annotations

import functools
import os
import logging
import traceback

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QHeaderView, QLabel, QMessageBox, QTableWidget, QTableWidgetItem, QWidget)

from .. import seguridad as S
from ..servicios import ValidacionError

log = logging.getLogger("anpe")
ROJO, VERDE, AMBAR, GRIS = QColor("#FFC7CE"), QColor("#C6EFCE"), QColor("#FFEB9C"), QColor("#EDEDED")


def seguro(fn):
    """Convierte excepciones en mensajes claros; no deja caer la aplicación."""
    @functools.wraps(fn)
    def w(self, *a, **k):
        try:
            return fn(self, *a, **k)
        except (ValidacionError, S.AccesoDenegado, ValueError, S.AuthError) as e:
            QMessageBox.warning(self, "Atención", str(e))
        except Exception as e:  # noqa
            if type(e).__name__ == "Cancelado":
                return None
            log.error("Error inesperado: %s", traceback.format_exc())
            tb = traceback.extract_tb(e.__traceback__)
            donde = f"{os.path.basename(tb[-1].filename)}:{tb[-1].lineno} ({tb[-1].name})" if tb else ""
            QMessageBox.critical(self, "Error inesperado", f"{type(e).__name__}: {e}\n\nDónde: {donde}\n\nSe registró el detalle en %APPDATA%\\EvaluadorANPE\\evaluador.log")
    return w


def tabla(encabezados, anchos=None, solo_lectura=True, seleccion_fila=True) -> QTableWidget:
    t = QTableWidget(0, len(encabezados))
    t.setHorizontalHeaderLabels(encabezados)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setStretchLastSection(True)
    if anchos:
        for i, w in enumerate(anchos):
            t.setColumnWidth(i, w)
    if solo_lectura:
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    if seleccion_fila:
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setWordWrap(True)
    return t


def item(texto="", color=None, editable=False, dato=None, negrita=False) -> QTableWidgetItem:
    it = QTableWidgetItem("" if texto is None else str(texto))
    if color:
        it.setBackground(QBrush(color))
    if not editable:
        it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
    if dato is not None:
        it.setData(Qt.ItemDataRole.UserRole, dato)
    if negrita:
        f = it.font()
        f.setBold(True)
        it.setFont(f)
    return it


def color_estado(txt: str):
    t = (txt or "").upper()
    if "DESCALIFICA" in t or t in ("NO CUMPLE", "NO PRESENTÓ"):
        return ROJO
    if "PENDIENTE" in t or "REVISAR" in t:
        return AMBAR
    if t in ("CONTINÚA", "CUMPLE", "PRESENTÓ", "HABILITADA"):
        return VERDE
    return None


def combo(opciones: list, actual=None) -> QComboBox:
    """opciones: [(valor, etiqueta)]"""
    c = QComboBox()
    for v, e in opciones:
        c.addItem(e, v)
    if actual is not None:
        i = c.findData(actual)
        if i >= 0:
            c.setCurrentIndex(i)
    return c


def aviso(texto: str, color="#7a4b00", fondo="#fff4d6") -> QLabel:
    l = QLabel(texto)
    l.setWordWrap(True)
    l.setStyleSheet(f"background:{fondo};color:{color};border:1px solid #e0c36a;padding:6px;border-radius:4px;")
    return l


def soft(widget: QWidget, habilitado: bool):
    widget.setEnabled(habilitado)


# ---------------------------------------------------------------- aspecto institucional
ESTILO = """
* { font-family: "Segoe UI", "Noto Sans", sans-serif; font-size: 10pt; color: #1f2933; }
QMainWindow, QDialog { background: #eef2f7; }
QMenuBar { background: #12304f; color: #ffffff; padding: 2px; }
QMenuBar::item { background: transparent; color: #ffffff; padding: 6px 12px; }
QMenuBar::item:selected { background: #1f4e79; }
QMenu { background: #ffffff; border: 1px solid #b8c4d2; }
QMenu::item { padding: 6px 24px; }
QMenu::item:selected { background: #dbe7f5; color: #12304f; }
QMenu::item:disabled { color: #9aa5b1; }
QStatusBar { background: #12304f; color: #ffffff; }
QStatusBar QLabel { color: #ffffff; }
QLabel { background: transparent; }
QTabWidget::pane { border: 1px solid #b8c4d2; background: #ffffff; top: -1px; }
QTabBar::tab { background: #dde5ef; color: #34495e; padding: 8px 14px; border: 1px solid #b8c4d2; border-bottom: none; margin-right: 2px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
QTabBar::tab:selected { background: #ffffff; color: #12304f; font-weight: bold; border-top: 3px solid #1f6fb2; }
QTabBar::tab:hover:!selected { background: #cfdbea; }
QPushButton { background: #1f4e79; color: #ffffff; border: 1px solid #163a5c; border-radius: 4px; padding: 6px 14px; }
QPushButton:hover { background: #2a68a0; }
QPushButton:pressed { background: #163a5c; }
QPushButton:disabled { background: #c9d2dc; color: #7b8794; border-color: #b8c4d2; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit, QPlainTextEdit, QTextEdit { background: #ffffff; border: 1px solid #aebccb; border-radius: 3px; padding: 4px 6px; selection-background-color: #1f6fb2; selection-color: #ffffff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus, QTextEdit:focus { border: 1px solid #1f6fb2; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QPlainTextEdit:disabled { background: #f1f4f8; color: #7b8794; }
QGroupBox { background: #ffffff; border: 1px solid #b8c4d2; border-radius: 5px; margin-top: 14px; padding-top: 10px; font-weight: bold; color: #12304f; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; color: #12304f; }
QTableWidget, QTableView, QListWidget { background: #ffffff; alternate-background-color: #f4f7fb; gridline-color: #d5dde7; border: 1px solid #b8c4d2; selection-background-color: #cfe2f6; selection-color: #12304f; }
QListWidget::item { padding: 6px; border-bottom: 1px solid #e3e9f0; }
QListWidget::item:selected { background: #1f4e79; color: #ffffff; }
QHeaderView::section { background: #12304f; color: #ffffff; padding: 6px; border: 0; border-right: 1px solid #2a4d73; font-weight: bold; }
QScrollBar:vertical { background: #eef2f7; width: 12px; }
QScrollBar::handle:vertical { background: #aebccb; border-radius: 5px; min-height: 24px; }
QScrollBar:horizontal { background: #eef2f7; height: 12px; }
QScrollBar::handle:horizontal { background: #aebccb; border-radius: 5px; min-width: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QCheckBox { spacing: 6px; }
QToolTip { background: #12304f; color: #ffffff; border: 0; padding: 4px; }
QSplitter::handle { background: #cfd8e3; }
"""
