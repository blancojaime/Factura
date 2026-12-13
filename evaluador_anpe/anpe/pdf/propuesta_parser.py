"""Análisis de la propuesta electrónica (RUPE) de un proponente: formularios presentes, identificación,
documentos específicos, montos (numeral/literal) y líneas de precios (Reporte Electrónico)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..rules import catalogo as C
from ..util.numeros import literal_a_numero, norm, parse_monto
from .extractor import DocumentoPDF

RX_FORM = re.compile(r"FORMULARIO\s+([A-Z])\s*-?\s*(\d{1,2})\s*([a-d])?\b", re.I)


@dataclass
class LineaExtraida:
    descripcion: str
    cantidad: float | None
    precio_unitario: float | None
    total: float | None


@dataclass
class PropuestaInfo:
    nombre: str = ""
    nit: str = ""
    tipo_sugerido: str = ""
    formularios: dict = field(default_factory=dict)  # código -> página
    documentos_especificos: dict = field(default_factory=dict)  # código -> página
    firma_digital: bool = False
    firmas: list = field(default_factory=list)
    total_numeral: float | None = None
    total_literal: float | None = None
    literal_texto: str = ""
    lineas: list = field(default_factory=list)
    plazo: str = ""
    advertencias: list = field(default_factory=list)


def _codigo_form(m) -> str:
    letra, num, sub = m.group(1).upper(), m.group(2), (m.group(3) or "").lower()
    return f"{letra}-{num}{sub}"


def detectar_formularios(doc: DocumentoPDF) -> dict:
    """Página donde aparece el encabezado de cada formulario (ignora referencias dentro de oraciones)."""
    out = {}
    for p in doc.paginas:
        for ln in p.texto.splitlines()[:12] + [l for l in p.texto.splitlines()[12:] if l.isupper()]:
            m = RX_FORM.search(ln)
            if m and len(ln.strip()) < 140:
                out.setdefault(_codigo_form(m), p.numero)
        if re.search(r"reporte\s+electr[oó]nico|resumen\s+de\s+la\s+propuesta\s+econ[oó]mica", p.texto, re.I):
            out.setdefault("RE", p.numero)
    return out


def detectar_documentos(doc: DocumentoPDF, modelo: C.ModeloDBC) -> dict:
    out = {}
    for de in modelo.docs_especificos:
        for p in doc.paginas:
            t = norm(p.texto)
            if any(k in t for k in de.claves):
                out[de.codigo] = p.numero
                break
    return out


def _lineas(doc: DocumentoPDF) -> list:
    out = []
    for p in doc.paginas:
        for t in p.tablas:
            for fila in t:
                celdas = [c for c in fila if c]
                if len(celdas) < 4:
                    continue
                nums = [(i, parse_monto(c)) for i, c in enumerate(celdas) if re.fullmatch(r"\s*[\d.,]+\s*", c)]
                if len(nums) < 3:
                    continue
                desc = max((c for c in celdas if not re.fullmatch(r"\s*[\d.,]+\s*", c)), key=len, default="")
                if not desc or re.search(r"descripci|cantidad|precio|total", norm(desc)) and len(desc) < 30:
                    continue
                cant, pu, tot = (float(nums[-3][1]), float(nums[-2][1]), float(nums[-1][1]))
                out.append(LineaExtraida(desc, cant, pu, tot))
    return out


def analizar_propuesta(doc: DocumentoPDF, modelo: C.ModeloDBC | None = None) -> PropuestaInfo:
    info = PropuestaInfo()
    texto = doc.texto_plano
    info.formularios = detectar_formularios(doc)
    if modelo:
        info.documentos_especificos = detectar_documentos(doc, modelo)
    info.firmas, info.firma_digital = doc.firmas, doc.tiene_firma_digital

    m = re.search(r"(?:raz[oó]n\s+social|nombre\s+del\s+proponente|nombre\s+o\s+raz[oó]n\s+social)\s*[:\-]\s*([^\n]{3,120})", texto, re.I)
    info.nombre = m.group(1).strip() if m else ""
    m = re.search(r"\bNIT\b[^\d\n]{0,20}(\d{6,15})", texto, re.I)
    info.nit = m.group(1) if m else ""
    t = norm(texto)
    if "asociacion accidental" in t and re.search(r"asociaci[oó]n\s+accidental\s*[:\-]", texto, re.I):
        info.tipo_sugerido = C.AA
    elif "empresa unipersonal" in t:
        info.tipo_sugerido = C.EU
    elif "persona natural" in t and "persona juridica" not in t:
        info.tipo_sugerido = C.PN
    elif info.nit:
        info.tipo_sugerido = C.PJ

    # Monto total numeral / literal
    m = re.search(r"monto\s+total[^\n\d]{0,60}(?:Bs\.?)?\s*([\d.,]{3,})", texto, re.I)
    if m:
        v = parse_monto(m.group(1))
        info.total_numeral = float(v) if v is not None else None
    m = re.search(r"(?:\bSon\b|literal)\s*[:\-]?\s*([A-Za-zÁÉÍÓÚÑáéíóúñ\s/\d]{8,200}?)\s*(?:bolivianos|Bs\.?)", texto, re.I)
    if m:
        info.literal_texto = m.group(1).strip()
        v = literal_a_numero(m.group(1))
        info.total_literal = float(v) if v is not None else None
    info.lineas = _lineas(doc)
    if info.lineas and info.total_numeral is None:
        info.total_numeral = round(sum(l.total or 0 for l in info.lineas), 2)
    m = re.search(r"plazo\s+de\s+(?:entrega|ejecuci[oó]n|prestaci[oó]n)[^\n:]*[:\-]\s*([^\n]{3,80})", texto, re.I)
    info.plazo = m.group(1).strip() if m else ""

    if doc.firmas:
        info.advertencias.append("Firma digital detectada: valide en https://validar.firmadigital.bo (la herramienta NO valida la cadena de confianza).")
    elif any(k in info.formularios for k in ("A-1", "C-2")):
        info.advertencias.append("Sin firma digital embebida: verifique que A-1 / C-2 / A-4 / A-5 tengan firma escaneada del representante legal.")
    info.advertencias.extend(doc.advertencias)
    return info
