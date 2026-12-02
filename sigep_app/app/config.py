"""Configuración global y rutas de la aplicación JB Reportes SIGEP."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "JB Reportes SIGEP"
APP_VERSION = "1.4.0"


def resource_path(rel: str) -> Path:
    """Ruta a recursos empaquetados (funciona en desarrollo y dentro del .exe de PyInstaller)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


def data_dir() -> Path:
    """Carpeta de datos del usuario (BD, respaldos, salidas). Se puede forzar con SIGEP_DATA_DIR."""
    env = os.environ.get("SIGEP_DATA_DIR")
    if env:
        p = Path(env)
    elif os.name == "nt":
        p = Path(os.environ.get("APPDATA", Path.home())) / "JBReportesSIGEP"
    else:
        p = Path.home() / ".jb_reportes_sigep"
    p.mkdir(parents=True, exist_ok=True)
    return p


DB_PATH = lambda: data_dir() / "sigep_consolida.db"          # noqa: E731
BACKUP_DIR = lambda: (data_dir() / "respaldos")              # noqa: E731
OUTPUT_DIR = lambda: (data_dir() / "salidas")                # noqa: E731

# Grupos del Clasificador por Objeto del Gasto (primer dígito de la partida)
GRUPOS_GASTO = {
    "1": "Servicios Personales",
    "2": "Servicios No Personales",
    "3": "Materiales y Suministros",
    "4": "Activos Reales",
    "5": "Activos Financieros",
    "6": "Servicio de la Deuda Pública y Disminución de Otros Pasivos",
    "7": "Transferencias",
    "8": "Impuestos, Regalías y Tasas",
    "9": "Otros Gastos",
}

TIPOS_REPORTE = {
    "R1": "Reporte 1 · Ejecución Presupuestaria de Gastos (Excel)",
    "R7": "Reporte 7 · Estructura / Catálogo Programático (Excel)",
    "R9": "Reporte 9 · Ejecución de Gastos Prev-Com-Dev-Pag (Excel)",
    "R10": "Reporte 10 · Pago a Beneficiarios por Cuenta (PDF Tesorería)",
    "CTRL": "PDF de control · Devengado por Categoría Programática (opcional)",
}
