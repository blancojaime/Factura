"""Utilidades de interfaz compartidas."""
from __future__ import annotations

import functools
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
            log.error("Error inesperado: %s", traceback.format_exc())
            QMessageBox.critical(self, "Error inesperado", f"{type(e).__name__}: {e}\n\nSe registró el detalle en el archivo de log.")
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
