"""Formato y lectura numérica. Visualización boliviana: 1.250.430,50 (miles '.', decimales ',')."""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime

_NUM_RE = re.compile(r"^[\-+]?\d+(\.\d+)?$")


def fmt_bo(value, dec: int = 2, blank_zero: bool = False) -> str:
    """Formatea con estándar boliviano. None/NaN -> ''."""
    if value is None:
        return ""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isnan(v):
        return ""
    if blank_zero and v == 0:
        return ""
    s = f"{abs(v):,.{dec}f}"                       # 1,250,430.50
    s = s.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    return ("-" + s) if v < 0 and float(s.replace(".", "").replace(",", ".")) != 0 else s


def fmt_pct(value, dec: int = 2) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    return fmt_bo(value, dec) + "%"


def fmt_fecha(d) -> str:
    if d is None or (isinstance(d, float) and math.isnan(d)):
        return ""
    if isinstance(d, (datetime, date)):
        return d.strftime("%d/%m/%Y")
    try:
        return d.strftime("%d/%m/%Y")  # pandas Timestamp / NaT
    except Exception:  # noqa: BLE001
        return str(d)


def parse_amount(x, style: str = "auto"):
    """Convierte texto/numero a float. Admite '(1,234.50)' negativo, '1.234,50' (bo) y '1,234.50' (us).
    style: 'us' | 'bo' | 'auto'. Devuelve None si no es numérico."""
    if x is None:
        return None
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return None if (isinstance(x, float) and math.isnan(x)) else float(x)
    s = str(x).strip().replace("\xa0", "").replace(" ", "")
    if not s or s in {"-", "--"}:
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    if s.endswith("-"):
        neg, s = True, s[:-1]
    s = s.replace("Bs.", "").replace("Bs", "").replace("%", "")
    if s.startswith("-"):
        neg, s = not neg, s[1:]
    if not re.fullmatch(r"[\d.,]+", s):
        return None
    if style == "us":
        s = s.replace(",", "")
    elif style == "bo":
        s = s.replace(".", "").replace(",", ".")
    else:
        if "," in s and "." in s:
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif "," in s:
            tail = s.split(",")[-1]
            s = s.replace(",", ".") if (s.count(",") == 1 and len(tail) in (1, 2)) else s.replace(",", "")
        elif s.count(".") > 1:
            s = s.replace(".", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def norm_key(s) -> str:
    """Clave de comparación de encabezados: minúsculas, sin tildes, solo alfanumérico ('Nº Prev.' -> 'nprev')."""
    if s is None:
        return ""
    t = strip_accents(str(s)).lower().replace("º", "").replace("°", "")
    return re.sub(r"[^a-z0-9]+", "", t)


def clean_text(s) -> str | None:
    """Normaliza saltos de línea y espacios múltiples dentro de una celda."""
    if s is None:
        return None
    t = re.sub(r"\s+", " ", str(s).replace("\n", " ").replace("\r", " ")).strip()
    return t or None
