"""Restauración del código de PROYECTO truncado por SIGEP en el Reporte 9.

El R9 imprime el proyecto a 6 dígitos ('126270' en vez de '12627058400000'). Con la apertura programática del R1/R7 se recupera el
código completo en tres niveles, siempre sin inventar datos:

  1. PREFIJO ÚNICO      : un solo proyecto del catálogo empieza con esos 6 dígitos (mismo programa y actividad).
  2. FUENTE Y PARTIDA   : varios candidatos, pero solo uno tiene la combinación Fte/Org/Partida de la línea en el R1.
  3. MONTOS             : varios candidatos con la misma Fte/Org/Partida; se reparten los preventivos (agrupados por Nº de preventivo)
                          entre los candidatos de modo que cada uno sume EXACTAMENTE lo que figura en el R1, y solo si esa
                          repartición es única (se valida con preventivo, compromiso, devengado y pago).
Lo que no se pueda resolver con certeza queda marcado como ambiguo.
"""
from __future__ import annotations

import pandas as pd

NO_APROBADOS = ("ELABORADO", "VERIFICADO")
MAX_ESTADOS = 300_000


def _cents(x) -> int:
    return int(round(float(x) * 100))


def _subconjuntos(items: list[tuple], objetivo: tuple, limite: int = 2):
    """Hasta `limite` subconjuntos (como máscaras de bits) de `items` cuyo vector suma `objetivo`. None si el espacio es demasiado grande."""
    cero = tuple(0 for _ in objetivo)
    alcanzable: dict[tuple, list[int]] = {cero: [0]}
    for i, (_k, vec) in enumerate(items):
        nuevos: dict[tuple, list[int]] = {}
        for suma, masks in alcanzable.items():
            s2 = tuple(a + b for a, b in zip(suma, vec))
            lst = nuevos.setdefault(s2, [])
            for m in masks:
                if len(lst) < limite:
                    lst.append(m | (1 << i))
        for s, ms in nuevos.items():
            lst = alcanzable.setdefault(s, [])
            for m in ms:
                if len(lst) < limite and m not in lst:
                    lst.append(m)
        if len(alcanzable) > MAX_ESTADOS:
            return None
    return alcanzable.get(objetivo, [])


def repartir_por_montos(items: list[tuple], objetivos: list[tuple]):
    """items = [(clave, vector)], objetivos = [(candidato, vector)].
    1.ª pasada: COINCIDENCIA EXACTA uno a uno (el vector de un Nº de preventivo es idéntico al total de un solo candidato y a nada más).
    2.ª pasada: reparto por subconjuntos, solo si es ÚNICO. Devuelve {clave: candidato} con lo resuelto con certeza ({} si nada)."""
    res: dict = {}
    items = list(items); objetivos = list(objetivos)
    cambio = True
    while cambio and items and objetivos:
        cambio = False
        for cand, vt in list(objetivos):
            iguales = [it for it in items if it[1] == vt]
            otros = [c for c, v in objetivos if v == vt]
            if len(iguales) == 1 and len(otros) == 1:
                res[iguales[0][0]] = cand
                items.remove(iguales[0]); objetivos.remove((cand, vt))
                cambio = True
    if not items or not objetivos:
        return res
    if len(objetivos) == 1:
        if sum_vec([v for _, v in items]) == objetivos[0][1]:
            res.update({k: objetivos[0][0] for k, _ in items})
        return res
    if len(items) > 40:
        return res
    restantes = list(items)
    parcial: dict = {}
    for cand, objetivo in objetivos[:-1]:
        sub = _subconjuntos(restantes, objetivo)
        if sub is None or len(sub) != 1:
            return res
        mask = sub[0]
        for i, (k, _v) in enumerate(restantes):
            if mask >> i & 1:
                parcial[k] = cand
        restantes = [it for i, it in enumerate(restantes) if not (mask >> i & 1)]
    cand, objetivo = objetivos[-1]
    if sum_vec([v for _, v in restantes]) != objetivo:
        return res
    for k, _ in restantes:
        parcial[k] = cand
    res.update(parcial)
    return res


def sum_vec(vs: list[tuple]) -> tuple:
    return tuple(sum(c) for c in zip(*vs)) if vs else (0, 0, 0, 0)


def resolver_ambiguos(det: pd.DataFrame, docs: pd.DataFrame, r1: pd.DataFrame, parsed: dict, ambiguas: set[str]) -> tuple[pd.DataFrame, dict]:
    """Asigna el proyecto completo a las líneas del R9 cuya categoría truncada tiene varios candidatos. Devuelve (det, estadísticas)."""
    det = det.copy()
    if "cat_prg_origen" not in det.columns:
        det["cat_prg_origen"] = ""
    st = {"por_fuente_partida": 0, "por_montos": 0, "sin_resolver": 0}
    if not ambiguas or r1 is None or not len(r1):
        return det, st
    ap_seq = set(docs.loc[~docs["estado"].isin(NO_APROBADOS), "doc_seq"])
    nprev = dict(zip(docs["doc_seq"], docs["n_prev"]))
    r1k = r1.groupby(["cat_prg", "fte", "org", "objeto"])[["preventivo", "compromiso", "devengado", "pagado"]].sum()
    r1_keys = {}
    for (c, f, o, ob) in r1k.index:
        r1_keys.setdefault((f, o, ob), []).append(c)

    for trunc in sorted(ambiguas):
        p, y, a = trunc.split(".")
        candidatos = [full for yy, full in parsed.get((p, a), []) if yy.startswith(y) and len(yy) > len(y)]
        filas = det[det["cat_prg"] == trunc]
        for (f, o, ob), grp in filas.groupby(["fte", "org", "objeto"], dropna=False):
            cands = [c for c in r1_keys.get((f, o, ob), []) if c in candidatos]
            if len(cands) == 1:
                det.loc[grp.index, "cat_prg"] = cands[0]; det.loc[grp.index, "cat_prg_origen"] = "fuente y partida"
                st["por_fuente_partida"] += len(grp)
                continue
            if len(cands) < 2:
                st["sin_resolver"] += len(grp)
                continue
            aprobadas = grp[grp["doc_seq"].isin(ap_seq)]
            porprev: dict = {}
            for idx, r in aprobadas.iterrows():
                v = porprev.setdefault(nprev.get(r["doc_seq"]), [0, 0, 0, 0])
                for j, col in enumerate(("imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago")):
                    v[j] += _cents(r[col])
            items = [(k, tuple(v)) for k, v in porprev.items() if any(v)]
            objetivos = []
            for c in cands:
                row = r1k.loc[(c, f, o, ob)]
                objetivos.append((c, tuple(_cents(row[k]) for k in ("preventivo", "compromiso", "devengado", "pagado"))))
            asign = repartir_por_montos(items, objetivos)
            if not asign:
                st["sin_resolver"] += len(grp)
                continue
            n_ok = 0
            for idx, r in grp.iterrows():                       # todas las líneas (también de documentos no aprobados) siguen a su Nº de preventivo
                c = asign.get(nprev.get(r["doc_seq"]))
                if c:
                    det.loc[idx, "cat_prg"] = c; det.loc[idx, "cat_prg_origen"] = "montos"; n_ok += 1
            st["por_montos"] += n_ok
            st["sin_resolver"] += len(grp) - n_ok
    return det, st
