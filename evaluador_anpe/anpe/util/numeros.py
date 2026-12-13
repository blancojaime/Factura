"""Utilidades numéricas: montos en formato boliviano y monto literal -> número."""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


def D(x) -> Decimal:
    if x is None or x == "":
        return Decimal("0")
    if isinstance(x, Decimal):
        return x
    if isinstance(x, float):
        return Decimal(repr(x))
    try:
        return Decimal(str(x))
    except InvalidOperation:
        return parse_monto(str(x)) or Decimal("0")


def r2(x) -> Decimal:
    return D(x).quantize(Decimal("0.01"), ROUND_HALF_UP)


def fmt(x, dec: int = 2) -> str:
    """Formato boliviano: 1.234.567,89"""
    q = Decimal(1).scaleb(-dec)
    s = f"{D(x).quantize(q, ROUND_HALF_UP):,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", sin_acentos(s or "").lower()).strip()


def parse_monto(s: str):
    """'Bs. 1.234.567,89' / '1,234,567.89' / '1234.5' -> Decimal (o None)."""
    if s is None:
        return None
    t = re.sub(r"[^\d.,\-]", "", str(s))
    if not re.search(r"\d", t):
        return None
    neg = t.startswith("-")
    t = t.lstrip("-")
    if "." in t and "," in t:
        dec_sep = "," if t.rfind(",") > t.rfind(".") else "."
        mil = "." if dec_sep == "," else ","
        t = t.replace(mil, "").replace(dec_sep, ".")
    elif "," in t:
        # una sola coma = decimal (formato boliviano); varias = separador de miles
        t = t.replace(",", "") if t.count(",") > 1 else t.replace(",", ".")
    elif "." in t:
        partes = t.split(".")
        if len(partes) > 2 or (len(partes) == 2 and len(partes[1]) == 3):
            t = t.replace(".", "")  # separador de miles boliviano
    try:
        v = Decimal(t)
    except InvalidOperation:
        return None
    return -v if neg else v


# ---------------------------------------------------------------- literal -> número
_UNI = {
    "cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
    "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14,
    "quince": 15, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
    "veintiun": 21, "veintiuno": 21, "veintiuna": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24,
    "veinticinco": 25, "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
    "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90,
    "cien": 100, "ciento": 100, "doscientos": 200, "doscientas": 200, "trescientos": 300, "trescientas": 300,
    "cuatrocientos": 400, "cuatrocientas": 400, "quinientos": 500, "quinientas": 500, "seiscientos": 600,
    "seiscientas": 600, "setecientos": 700, "setecientas": 700, "ochocientos": 800, "ochocientas": 800,
    "novecientos": 900, "novecientas": 900,
}


def literal_a_numero(texto: str):
    """'Son: Diez mil quinientos 50/100 Bolivianos' -> Decimal('10500.50'). None si no reconoce nada."""
    t = norm(texto)
    centavos = Decimal("0")
    m = re.search(r"(\d{1,2})\s*/\s*100", t)
    if m:
        centavos = Decimal(m.group(1)) / 100
        t = t[: m.start()] + " " + t[m.end():]
    total = 0
    actual = 0
    reconocio = False
    for tok in re.findall(r"[a-z]+", t):
        if tok in _UNI:
            actual += _UNI[tok]
            reconocio = True
        elif tok == "mil":
            actual = (actual or 1) * 1000
            total += actual
            actual = 0
            reconocio = True
        elif tok in ("millon", "millones"):
            actual = (actual or 1) * 1_000_000
            total += actual
            actual = 0
            reconocio = True
    if not reconocio:
        return None
    return Decimal(total + actual) + centavos


# ---------------------------------------------------------------- número -> literal
_U = ["cero", "un", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece",
      "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiún", "veintidós", "veintitrés",
      "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_DEC = ["", "", "", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa"]
_CEN = ["", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos", "seiscientos", "setecientos", "ochocientos", "novecientos"]


def _menor_mil(n: int) -> str:
    if n == 0:
        return ""
    if n == 100:
        return "cien"
    c, r = divmod(n, 100)
    partes = [_CEN[c]] if c else []
    if r < 30 and r:
        partes.append(_U[r])
    elif r:
        d, u = divmod(r, 10)
        partes.append(_DEC[d] + (f" y {_U[u]}" if u else ""))
    return " ".join(partes)


def numero_a_literal(valor, moneda: str = "Bolivianos") -> str:
    """Decimal('140250.5') -> 'Ciento cuarenta mil doscientos cincuenta 50/100 Bolivianos'."""
    v = r2(valor)
    ent, cent = int(v), int((v - int(v)) * 100)
    if ent == 0:
        txt = "cero"
    else:
        mill, resto = divmod(ent, 1_000_000)
        miles, uni = divmod(resto, 1000)
        partes = []
        if mill:
            partes.append("un millón" if mill == 1 else f"{_menor_mil(mill)} millones")
        if miles:
            partes.append("mil" if miles == 1 else f"{_menor_mil(miles)} mil")
        if uni:
            partes.append(_menor_mil(uni) if uni != 1 else "un")
        txt = " ".join(partes)
    return f"{txt.capitalize()} {cent:02d}/100 {moneda}"
