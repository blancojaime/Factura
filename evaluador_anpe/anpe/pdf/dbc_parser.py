"""Análisis del DBC oficial: Parte I (datos generales), Parte II (EE.TT./TDR), Parte III (anexos)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..rules import catalogo as C
from ..util.numeros import norm, parse_monto
from .extractor import DocumentoPDF

RX_CUCE = re.compile(r"\b(\d{2}-\d{4}-\d{2}-\d{5,8}-\d-\d)\b")


@dataclass
class ReqExtraido:
    codigo: str
    descripcion: str
    tipo: str = "CUMPLE"
    puntaje_max: float = 0.0
    cantidad: float | None = None
    unidad_medida: str = ""
    precio_unitario_ref: float | None = None


@dataclass
class DBCInfo:
    cuce: str = ""
    entidad: str = ""
    objeto: str = ""
    precio_referencial: float | None = None
    modelo_sugerido: str = ""
    metodo_sugerido: str = ""
    forma_adj_sugerida: str = ""
    plazo: str = ""
    requisitos: list = field(default_factory=list)  # ReqExtraido (EE.TT./TDR)
    criterios_c2: list = field(default_factory=list)  # ReqExtraido tipo PUNTAJE
    partes: dict = field(default_factory=dict)  # 'I','II','III' -> texto
    cronograma: list = field(default_factory=list)  # [(actividad, fecha, hora)]
    advertencias: list = field(default_factory=list)


_ENCAB = {
    "I": r"PARTE\s+I\b(?!I)",
    "II": r"PARTE\s+II\b(?!I)",
    "III": r"PARTE\s+III\b",
}


def _partes(texto: str) -> dict:
    """Divide el DBC en Parte I / II / III por sus encabezados (se usa la última aparición de cada
    encabezado, porque el índice también los menciona)."""
    marcas = {}
    for k, rx in _ENCAB.items():
        ms = list(re.finditer(rx, texto, re.I))
        if ms:
            marcas[k] = ms[-1].start()
    orden = sorted(marcas.items(), key=lambda kv: kv[1])
    out = {}
    for i, (k, ini) in enumerate(orden):
        fin = orden[i + 1][1] if i + 1 < len(orden) else len(texto)
        out[k] = texto[ini:fin]
    return out


def _paginas_por_parte(doc: DocumentoPDF) -> dict:
    """Asigna cada página a la parte vigente (la última cuyo encabezado apareció)."""
    res, actual = {"I": [], "II": [], "III": []}, None
    for p in doc.paginas:
        inicio = p.texto[:150]
        for k in ("I", "II", "III"):
            # el encabezado real abre la página; el índice los menciona en medio del texto
            if re.match(r"\s*" + _ENCAB[k], inicio, re.I):
                actual = k
        if actual:
            res[actual].append(p)
    return res


def _buscar(rx, texto, grupo=1, flags=re.I | re.S):
    m = re.search(rx, texto, flags)
    return m.group(grupo).strip() if m else ""


def detectar_modelo(texto: str) -> str:
    """Sugiere el modelo de DBC por palabras clave (el usuario siempre confirma)."""
    t = norm(texto)
    reglas = [
        ("MEDICAMENTOS", ("medicamento", "productos farmaceuticos")),
        ("SEGUROS", ("contratacion de seguros", "tasas y primas")),
        ("INMUEBLES", ("bienes inmuebles", "inmueble")),
        ("SUPERVISION", ("supervision tecnica",)),
        ("CONSULTORIA_INDIVIDUAL", ("consultoria individual", "consultor individual")),
        ("CONSULTORIA_EMPRESAS", ("empresas consultoras", "consultoria")),
        ("OBRAS", ("contratacion de obras", "analisis de precios unitarios")),
        ("SERV_GENERALES", ("servicios generales",)),
        ("BIENES", ("adquisicion de bienes", "adquisicion de")),
    ]
    for clave, kws in reglas:
        if any(k in t for k in kws):
            return clave
    return ""


def detectar_metodo(texto: str) -> str:
    t = norm(texto)
    if "calidad, propuesta tecnica y costo" in t or "calidad propuesta tecnica y costo" in t:
        return C.CPTC
    if "precio evaluado mas bajo" in t:
        return C.PEMB
    if "presupuesto fijo" in t:
        return C.PF
    if "menor costo" in t:
        return C.MC
    if re.search(r"metodo de seleccion y adjudicacion[:\s]+calidad\b", t):
        return C.CAL
    return ""


def detectar_forma_adj(texto: str) -> str:
    t = norm(texto)
    m = re.search(r"forma de adjudicacion[^\n]{0,80}", t)
    s = m.group(0) if m else t
    for k, kw in ((C.ITEMS, "items"), (C.LOTES, "lotes"), (C.TRAMOS, "tramos"), (C.PAQUETES, "paquetes"), (C.RAMOS, "ramos"), (C.TOTAL, "total")):
        if kw in s:
            return k
    return ""


_RX_ITEM = re.compile(r"^\s*((?:\d+(?:\.\d+)*[.)]?)|(?:[a-zA-Z]\))|[-•●▪])\s+(.{8,})$")
_ENCABEZADOS = ("descripcion", "item", "cantidad", "unidad", "caracteristica", "especificacion", "requerimiento", "precio")


def _es_encabezado(fila) -> bool:
    celdas = [norm(c) for c in fila if c]
    return bool(celdas) and sum(any(h in c for h in _ENCABEZADOS) and len(c) < 40 for c in celdas) >= max(1, len(celdas) // 2)


def _num(s):
    v = parse_monto(s) if re.fullmatch(r"[\d.,\s]+", (s or "").strip() or "x") else None
    return float(v) if v is not None else None


def requisitos_desde_tablas(paginas) -> list:
    out = []
    for p in paginas:
        for t in p.tablas:
            for fila in t:
                celdas = [c for c in fila if c]
                if len(celdas) < 2 or _es_encabezado(fila):
                    continue
                desc = max(celdas, key=len)
                if len(desc) < 6:
                    continue
                cod = celdas[0] if celdas[0] != desc and len(celdas[0]) <= 8 else str(len(out) + 1)
                nums = [_num(c) for c in celdas[1:] if c != desc and _num(c) is not None]
                um = next((c for c in celdas if c not in (desc, cod) and _num(c) is None and len(c) <= 20), "")
                out.append(ReqExtraido(cod, desc, "CUMPLE", 0.0, nums[0] if nums else None, um))
    return out


def requisitos_desde_texto(texto: str) -> list:
    out, actual = [], None
    for ln in texto.splitlines():
        ln = ln.rstrip()
        m = _RX_ITEM.match(ln)
        if m:
            if actual:
                out.append(actual)
            actual = ReqExtraido(m.group(1).rstrip(".)"), m.group(2).strip())
        elif actual and ln.strip() and not re.match(r"^\s*(PARTE|SECCI|FORMULARIO|\[\[PAG)", ln, re.I):
            actual.descripcion += " " + ln.strip()
        elif actual and not ln.strip():
            out.append(actual)
            actual = None
    if actual:
        out.append(actual)
    return out


def criterios_c2(texto: str) -> list:
    t = texto
    m = list(re.finditer(r"FORMULARIO\s+C-2", t, re.I))
    if not m:
        return []
    seg = t[m[-1].start():]
    seg = re.split(r"FORMULARIO\s+(?!C-2)[A-Z]-\d", seg, maxsplit=1, flags=re.I)[0]
    out = []
    for i, ln in enumerate([l.strip() for l in seg.splitlines() if l.strip()]):
        mp = re.search(r"(?:hasta\s+)?(\d{1,2}(?:[.,]\d+)?)\s*(?:puntos|pts\.?|ptos\.?)", ln, re.I)
        if mp and len(ln) > 12:
            desc = re.sub(r"\(?\s*(?:hasta\s+)?\d{1,2}(?:[.,]\d+)?\s*(?:puntos|pts\.?|ptos\.?)\s*\)?", "", ln, flags=re.I).strip(" -:.")
            out.append(ReqExtraido(f"C2-{len(out) + 1}", desc or ln, "PUNTAJE", float(mp.group(1).replace(",", "."))))
    return out


def analizar_dbc(doc: DocumentoPDF) -> DBCInfo:
    texto = doc.texto_plano
    info = DBCInfo()
    info.partes = _partes(texto)
    parte1 = info.partes.get("I", texto[:8000])
    info.cuce = (RX_CUCE.search(texto).group(1) if RX_CUCE.search(texto) else "")
    info.entidad = _buscar(r"(?:entidad convocante|nombre de la entidad|entidad)\s*[:\-]\s*([^\n]{5,150})", parte1 or texto)
    info.objeto = _buscar(r"(?:objeto de la contrataci[oó]n|objeto)\s*[:\-]\s*([^\n]{5,300})", parte1 or texto)
    pr = _buscar(r"precio\s+referencial[^\d\n]{0,60}(?:Bs\.?|bolivianos)?\s*([\d.,]{4,})", texto)
    v = parse_monto(pr) if pr else None
    info.precio_referencial = float(v) if v is not None else None
    info.plazo = _buscar(r"plazo\s+de\s+(?:entrega|ejecuci[oó]n|prestaci[oó]n)[^\n:]*[:\-]\s*([^\n]{3,100})", texto)
    info.modelo_sugerido = detectar_modelo((info.objeto + " " + texto[:6000]))
    info.metodo_sugerido = detectar_metodo(texto)
    info.forma_adj_sugerida = detectar_forma_adj(texto)

    # cronograma: líneas con fecha dd/mm/aaaa
    for ln in texto.splitlines():
        m = re.search(r"(\d{2}/\d{2}/\d{4})", ln)
        if m and re.search(r"inspecci|consulta|reuni|presentaci|apertura|aclaraci|publicaci", ln, re.I):
            hora = re.search(r"(\d{1,2}:\d{2})", ln)
            info.cronograma.append((re.sub(r"\s*\d{2}/\d{2}/\d{4}.*", "", ln).strip(" :-")[:80], m.group(1), hora.group(1) if hora else ""))

    # Parte II: EE.TT. / TDR
    p2 = info.partes.get("II", "")
    reqs = requisitos_desde_tablas(_paginas_por_parte(doc)["II"]) if p2 else []
    if not reqs and p2:
        reqs = requisitos_desde_texto(p2)
    if not reqs and not p2:
        info.advertencias.append("No se localizó la «PARTE II» del DBC (Especificaciones Técnicas / TDR): cárguelas manualmente.")
    info.requisitos = reqs
    info.criterios_c2 = criterios_c2(texto)
    if not info.cuce:
        info.advertencias.append("No se encontró el CUCE en el DBC.")
    if info.precio_referencial is None:
        info.advertencias.append("No se encontró el Precio Referencial en el DBC.")
    info.advertencias.extend(doc.advertencias)
    return info
