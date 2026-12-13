"""Cruce asistido EE.TT./TDR (DBC) ↔ propuesta (C-1/C-2). Heurística determinista y explicable:
NO reemplaza el juicio de la Comisión; produce una SUGERENCIA con evidencia y confianza que el
evaluador confirma. Soporta mínimos/máximos numéricos con unidad y detecta mejoras beneficiosas."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..util.numeros import norm, parse_monto

_STOP = set("""de la el los las un una unos unas y o u en con para por del al se que su sus como mas menos sea ser
debe deben contar tener tendra cumplir segun minimo maxima maximo minima igual mayor menor nacional bolivia
cada todo toda todos todas este esta estos estas lo le les es son han sera seran""".split())

_MIN = r"(?:minim[oa]s?|al menos|no menor(?:es)? (?:a|de|que)|igual o mayor (?:a|de|que)|mayor o igual (?:a|de|que)|>=|desde|como minimo)"
_MAX = r"(?:maxim[oa]s?|no mayor(?:es)? (?:a|de|que)|igual o menor (?:a|de|que)|menor o igual (?:a|de|que)|<=|hasta|como maximo)"
_NUM = r"(\d+(?:[.,]\d+)*)\s*([a-zA-Z%°/²³]{0,12}(?:\s?[a-zA-Z]{1,6})?)?"


@dataclass
class Sugerencia:
    resultado: str  # CUMPLE | NO CUMPLE | REVISAR
    confianza: float  # 0..1
    evidencia: str
    nota: str = ""
    mejora: bool = False
    ofertado: str = ""


def _tokens(s: str) -> set:
    return {t for t in re.findall(r"[a-z0-9]+", norm(s)) if len(t) > 3 and t not in _STOP and not t.isdigit()}


def _restricciones(req: str):
    """[(tipo 'min'|'max'|'eq', valor, unidad)]"""
    t = norm(req)
    res = []
    for tipo, rx in (("min", _MIN), ("max", _MAX)):
        for m in re.finditer(rx + r"\s*:?\s*" + _NUM, t):
            v = parse_monto(m.group(1))
            if v is not None:
                res.append((tipo, float(v), (m.group(2) or "").strip()))
    if not res:
        for m in re.finditer(r"(?<![\w.])" + _NUM, t):
            v = parse_monto(m.group(1))
            u = (m.group(2) or "").strip()
            if v is not None and u and u not in ("de", "a", "y", "en", "o"):
                res.append(("eq", float(v), u))
    return res


def _ventanas(texto: str) -> list:
    """Líneas sueltas primero, luego pares y ternas (en ese orden: ante empate gana la más corta,
    así los valores numéricos no se mezclan con los de requisitos vecinos)."""
    lineas = [l.strip() for l in re.split(r"\n+", texto) if l.strip()]
    out = []
    for ancho in (1, 2, 3):
        out += [" ".join(lineas[i:i + ancho]) for i in range(0, max(len(lineas) - ancho + 1, 1))]
    return out


# Familias de unidades -> factor a la unidad base (permite comparar 1 TB contra 512 GB, 2 años contra 24 meses)
_UNIDADES = {}
for fam, tabla in {
    "dato": {"b": 1, "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12},
    "longitud": {"mm": 1e-3, "cm": 1e-2, "m": 1, "km": 1e3, "pulgadas": 0.0254, "pulgada": 0.0254, "in": 0.0254},
    "masa": {"g": 1e-3, "kg": 1, "t": 1e3},
    "tiempo": {"dias": 1, "dia": 1, "semanas": 7, "semana": 7, "meses": 30, "mes": 30, "anos": 365, "ano": 365, "horas": 1 / 24, "hora": 1 / 24},
    "frecuencia": {"hz": 1, "khz": 1e3, "mhz": 1e6, "ghz": 1e9},
    "potencia": {"w": 1, "kw": 1e3, "va": 1, "kva": 1e3},
}.items():
    for u, f in tabla.items():
        _UNIDADES[u] = (fam, f)


def _canon(valor: float, unidad: str):
    u = norm(unidad).replace(" ", "").rstrip(".")
    if u in _UNIDADES:
        fam, f = _UNIDADES[u]
        return valor * f, fam
    return valor, u


def _unidad_igual(a: str, b: str) -> bool:
    """¿Son comparables? misma unidad o misma familia (GB/TB); sin unidad en alguno = comparable."""
    na, nb = norm(a).replace(" ", ""), norm(b).replace(" ", "")
    if not na or not nb or na == nb or na.startswith(nb) or nb.startswith(na):
        return True
    return na in _UNIDADES and nb in _UNIDADES and _UNIDADES[na][0] == _UNIDADES[nb][0]


def sugerir(requisito: str, texto_propuesta: str, ventanas=None) -> Sugerencia:
    toks = _tokens(requisito)
    vent = ventanas if ventanas is not None else _ventanas(texto_propuesta)
    if not toks or not vent:
        return Sugerencia("REVISAR", 0.0, "", "Requisito sin términos comparables o propuesta sin texto.")
    mejor, mejor_cov = "", 0.0
    for w in vent:
        cov = len(toks & _tokens(w)) / len(toks)
        if cov > mejor_cov:
            mejor, mejor_cov = w, cov
    ev = mejor[:300]
    restr = _restricciones(requisito)
    if restr and mejor_cov >= 0.25:
        wn = norm(mejor)
        encontrados = []
        for m in re.finditer(r"(?<![\w.])" + _NUM, wn):
            v = parse_monto(m.group(1))
            if v is not None:
                encontrados.append((float(v), (m.group(2) or "").strip()))
        veredictos, mejora = [], False
        for tipo, val, uni in restr:
            cand = [(v, u) for v, u in encontrados if _unidad_igual(u, uni)] or encontrados
            if not cand:
                veredictos.append(None)
                continue
            cv = [_canon(v, u)[0] for v, u in cand]
            ref = _canon(val, uni)[0]
            if tipo == "min":
                ok = any(v >= ref * (1 - 1e-9) for v in cv)
                mejora = mejora or any(v > ref * (1 + 1e-9) for v in cv)
            elif tipo == "max":
                ok = any(v <= ref * (1 + 1e-9) for v in cv)
                mejora = mejora or any(v < ref * (1 - 1e-9) for v in cv)
            else:
                ok = any(v >= ref * (1 - 1e-9) for v in cv)
                mejora = mejora or any(v > ref * (1 + 1e-9) for v in cv)
            veredictos.append(ok)
        if veredictos and all(v is True for v in veredictos):
            return Sugerencia("CUMPLE", min(0.95, 0.5 + mejor_cov / 2), ev,
                              "Supera el requerimiento (posible mejora técnica beneficiosa para la entidad)." if mejora else "Valores numéricos conformes.",
                              mejora, ev)
        if any(v is False for v in veredictos):
            return Sugerencia("NO CUMPLE", min(0.9, 0.4 + mejor_cov / 2), ev, "El valor ofertado no alcanza el requerimiento numérico.", False, ev)
        return Sugerencia("REVISAR", 0.3, ev, "No se halló el valor numérico equivalente en la propuesta.", False, ev)
    if mejor_cov >= 0.7:
        return Sugerencia("CUMPLE", min(0.9, mejor_cov), ev, "Alta coincidencia de términos con la propuesta.", False, ev)
    if mejor_cov >= 0.4:
        return Sugerencia("REVISAR", mejor_cov, ev, "Coincidencia parcial: verifique manualmente.", False, ev)
    return Sugerencia("NO CUMPLE", max(0.2, 1 - mejor_cov), ev, "No se encontró en la propuesta el requerimiento (puede estar en un anexo escaneado).", False, ev)


def cruzar(requisitos: list, texto_propuesta: str) -> dict:
    """requisitos: [(id, descripcion)] -> {id: Sugerencia}"""
    vent = _ventanas(texto_propuesta)
    return {rid: sugerir(desc, texto_propuesta, vent) for rid, desc in requisitos}
