"""Motor inteligente de mapeo de columnas: diccionario de alias/sinónimos + fuzzy matching.

Los reportes SIGEP cambian los nombres de cabecera entre versiones/módulos. Este módulo:
  1. define, por reporte, los campos canónicos y sus alias conocidos;
  2. sugiere el emparejamiento de las cabeceras reales (exacto -> contención -> similitud);
  3. incorpora los alias que el usuario confirmó (guardados en la BD) para no volver a preguntar.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher

from app.utils.numfmt import norm_key


@dataclass(frozen=True)
class Field:
    name: str                       # nombre canónico interno
    label: str                      # etiqueta amigable
    aliases: tuple[str, ...]
    kind: str = "text"              # text | num | date
    required: bool = False


def F(name, label, aliases, kind="text", required=False):
    return Field(name, label, tuple(aliases), kind, required)


_AMOUNTS_R1 = [
    F("pres_inicial", "Presupuesto Inicial", ["Presupuesto Inicial", "Presup. Inicial", "Pres. Inicial", "Ppto Inicial"], "num"),
    F("mod_aprobadas", "Modificaciones Aprobadas", ["Mod. Aprobadas", "Modificaciones", "Modif. Aprobadas", "Modificaciones Aprobadas", "Mod. Aprob."], "num"),
    F("pres_vigente", "Presupuesto Vigente", ["Presup. Vig.", "Presupuesto Vigente", "Presup. Vigente", "Pres. Vigente", "Ppto Vigente"], "num", True),
    F("preventivo", "Preventivo", ["Preventivo", "Prev.", "Importe Preventivo"], "num"),
    F("compromiso", "Compromiso", ["Compromiso", "Comp.", "Importe Compromiso"], "num"),
    F("devengado", "Devengado", ["Devengado", "Deveng.", "Importe Devengado"], "num", True),
    F("pagado", "Pagado", ["Pagado", "Pago", "Importe Pago", "Importe Pagado"], "num", True),
    F("saldo_por_pagar", "Saldo por Pagar", ["Saldo Por Pagar", "Saldo x Pagar", "Saldo por Pagar"], "num"),
    F("porcentaje", "% Ejecución", ["Porcen.", "Porcentaje", "% Ejec.", "% Ejecución", "Porc. Ejec."], "num"),
    F("saldo_devengar", "Saldo por Devengar", ["Saldo Deveng.", "Saldo por Devengar", "Saldo x Devengar", "Saldo Por Ejecutar", "Saldo Devengado"], "num"),
]

CAT_ALIASES = ["Cat. Prg.", "Cat. Prog.", "Categoría Programática", "Cat. Programática", "Categoria Programatica",
               "Cat Prg", "Cat Prog", "Categ. Programática", "Cat. Programatica", "Catprg"]

REPORT_FIELDS: dict[str, list[Field]] = {
    "R1": [
        F("entidad", "Entidad", ["Entidad", "Ent.", "Cod. Entidad", "Código Entidad"]),
        F("da", "Dirección Administrativa", ["DA", "D.A.", "Dir. Adm.", "Dirección Administrativa"]),
        F("ue", "Unidad Ejecutora", ["UE", "U.E.", "Unidad Ejecutora"]),
        F("cat_prg", "Categoría Programática", CAT_ALIASES, "text", True),
        F("fte", "Fuente", ["FTE", "Fte.", "Fuente", "Fuente de Financiamiento"], "text", True),
        F("org", "Organismo", ["Org.", "Organismo", "Org"], "text", True),
        F("objeto", "Objeto del Gasto (Partida)", ["Objeto", "Obj.", "Partida", "Objeto del Gasto", "Cod. Objeto"], "text", True),
        F("desc_objeto", "Descripción del Objeto", ["Descripcion Objeto Del Gasto", "Descripción Objeto del Gasto", "Descripción Partida",
                                                    "Desc. Objeto", "Descripción Objeto", "Nombre Partida"]),
        *_AMOUNTS_R1,
    ],
    "R7": [
        F("entidad", "Entidad", ["Entidad", "Ent.", "Cod. Entidad"]),
        F("cat_prg", "Categoría Programática", CAT_ALIASES, "text", True),
        F("desc_cat_prg", "Descripción Programática", ["Descripción Cat. Prg.", "Descripcion Cat. Prg.", "Descripción Programática",
                                                       "Descripcion Programatica", "Apertura Programática", "Descripción Cat. Programática",
                                                       "Descripción Categoría Programática", "Nombre Categoría Programática", "Descripción"], "text", True),
        *[f for f in _AMOUNTS_R1 if f.name not in ("pres_vigente", "devengado", "pagado")],
        F("pres_vigente", "Presupuesto Vigente", _AMOUNTS_R1[2].aliases, "num"),
        F("devengado", "Devengado", _AMOUNTS_R1[5].aliases, "num"),
        F("pagado", "Pagado", _AMOUNTS_R1[6].aliases, "num"),
    ],
    # --- Reporte 9 (jerárquico): tres tipos de filas de etiquetas ---
    "R9_DOC": [
        F("tipo_mov", "Tipo (Original/Reversión)", ["Tipo", "Tipo Mov.", "Tipo Documento"], "text", True),
        F("regularizacion", "Regularización (SI/NO)", ["Tipo Reg.", "Regularización", "Reg."]),
        F("entidad", "Entidad", ["Ent.", "Entidad"]),
        F("da", "D.A.", ["DA", "D.A."]),
        F("n_prev", "Nº Preventivo", ["Nº Prev.", "Nro. Prev.", "N° Prev.", "Nº Preventivo", "No. Prev.", "Num Prev"], "num", True),
        F("n_com", "Nº Compromiso", ["Nº Com.", "Nº Comp.", "Nro. Com.", "Nº Compromiso"], "num"),
        F("n_dev", "Nº Devengado", ["Nº Dev.", "Nro. Dev.", "Nº Devengado"], "num"),
        F("n_pag", "Nº Pago (correlativo)", ["Nº Pag.", "Nro. Pag.", "Nº Pago"], "num"),
        F("n_sec", "Nº Secuencia", ["Sec.", "Nº Sec.", "Secuencia", "Nro. Sec."], "num", True),
        F("clase", "C. (Clase)", ["C.", "Clase", "Cl."]),
        F("sisin", "SISIN", ["SISIN"]),
        F("sigade", "SIGADE", ["SIGADE"]),
        F("sist", "Sistema (Sist)", ["Sist", "Sist.", "Sistema"], "text", True),
        F("tipo_doc", "Tipo Doc.", ["Tipo Doc.", "Tipo Documento"]),
        F("nro_doc", "Nº Doc. (Hoja de Ruta)", ["Nº Doc.", "Nro. Doc.", "N° Doc."]),
        F("nro_pago", "Nº de Pago", ["Nº de", "Nº de Pago", "Nro. de Pago", "Nro. Pago", "N° de Pago"]),
        F("fecha_aprobacion", "Fecha de Aprobación", ["Fecha de Aprobación", "Fecha Aprobación", "F. Aprobación"], "date"),
        F("fecha_firma", "Fecha de Firma", ["Fecha de Firma", "Fecha Firma", "F. Firma"], "date"),
        F("total_autorizado", "Total Autorizado", ["Total Autorizado", "Tot. Autorizado"], "num", True),
        F("deducciones", "Deducciones", ["Deducciones", "Deduc."], "num"),
        F("multas", "Multas", ["Multas"], "num"),
        F("liquido_pagable", "Líquido Pagable", ["Liquido Pagable", "Líquido Pagable", "Liq. Pagable"], "num"),
        F("estado", "Estado", ["Estado"], "text", True),
    ],
    "R9_BLOQUE": [
        F("fte", "Fuente", ["Fte.", "FTE", "Fuente"], "text", True),
        F("org", "Organismo", ["Org.", "Organismo"], "text", True),
        F("banco", "Banco", ["Banco"]),
        F("cuenta", "Cuenta", ["Cuenta", "Cta."]),
        F("libreta", "Libreta", ["Libreta"]),
    ],
    "R9_DET": [
        F("ue", "UE", ["UE", "U.E."]),
        F("prog", "Programa", ["Prog.", "Programa"], "text", True),
        F("proy", "Proyecto", ["Proy.", "Proyecto"], "text", True),
        F("act", "Actividad", ["Act.", "Actividad"], "text", True),
        F("objeto", "Objeto del Gasto", ["Obj.", "Objeto", "Partida"], "text", True),
        F("ent_trans", "Ent. Trans.", ["Ent. Trans.", "Entidad Transferencia", "Ent. Trf."]),
        F("imp_preventivo", "Importe Preventivo", ["Importe Preventivo", "Imp. Preventivo"], "num", True),
        F("imp_compromiso", "Importe Compromiso", ["Importe Compromiso", "Imp. Compromiso"], "num", True),
        F("imp_devengado", "Importe Devengado", ["Importe Devengado", "Imp. Devengado"], "num", True),
        F("imp_pago", "Importe Pago", ["Importe Pago", "Imp. Pago", "Importe Pagado"], "num", True),
    ],
    # --- Reporte 10 (PDF) ---
    "R10": [
        F("formulario", "Form", ["Form", "Formulario"]),
        F("nro_cbte", "Nro. Cbte.", ["Nro. Cbte.", "Nro Cbte", "Nº Cbte.", "Nro. Comprobante", "Nº Comprobante"], "text", True),
        F("cod_banco", "Cod. Banco", ["Cod Banco", "Cod. Banco", "Código Banco", "Banco"]),
        F("cuenta_origen", "Cuenta Origen", ["Cuenta Origen", "Cta. Origen", "Cuenta de Origen"]),
        F("nro_pago", "Nro. Pago", ["Nro. Pago", "Nro Pago", "Nº Pago", "N° Pago"], "text", True),
        F("correlativo", "Correlativo", ["Correlativo", "Correl."]),
        F("tipo_doc_id", "Tipo Doc. (CI/NIT)", ["Tipo Doc.", "Tipo Doc", "Tipo Documento"]),
        F("documento", "Documento (CI/NIT)", ["Documento", "Nro. Documento", "Doc. Identidad"]),
        F("nro_acreedor", "Nro. Acreedor", ["Nro. Acreedor", "Nº Acreedor", "Acreedor"]),
        F("beneficiario", "Beneficiario", ["Nombre o Razón Social", "Nombre o Razon Social", "Beneficiario", "Razón Social"], "text", True),
        F("cta_acreditar", "Cta. a Acreditar", ["Cta a Acreditar", "Cta. a Acreditar", "Cuenta a Acreditar", "Cta. Beneficiario"]),
        F("glosa", "Glosa", ["GLOSA", "Glosa", "Concepto"]),
        F("fecha_gen_pago", "Fecha Gen. Pago", ["Fecha Gen. Pago", "Fecha Generación Pago", "Fecha Pago"], "date", True),
        F("fecha_anulacion", "Fecha Anulación", ["Fecha Anulación", "Fecha Anulacion"], "date"),
        F("fecha_confirmacion", "Fecha Confirmación", ["Fecha Confirmación", "Fecha Confirmacion"], "date"),
        F("fecha_estado", "Fecha Estado", ["Fecha Estado"], "date"),
        F("total_autorizado", "Total Autorizado", ["Total Autorizado"], "num", True),
        F("total_liquido", "Total Líquido", ["Total Liquido", "Total Líquido", "Líquido Pagable"], "num", True),
        F("sin", "SIN", ["SIN", "Retención SIN"]),
        F("estado", "Estado", ["Estado"], "text", True),
    ],
    # --- Reporte 8 (Cheques): grupos ACR (acreedores) y EGA (ejecución del gasto, C-31) ---
    "R8": [
        F("grupo", "Grupo (ACR / EGA)", ["Grupo", "Tipo", "Tipo Cbte", "Tipo Comprobante", "Tipo Formulario", "Clase", "Form", "Formulario"]),
        F("c31", "C-31 (Prev.Com.Dev.Pag.Sec.SIP)", ["C-31", "C31", "Nro. C-31", "Nº C-31", "Nro C31", "Clave C-31", "Nro. Cbte.", "Nro Cbte", "Nº Cbte.", "Comprobante",
                                                     "Nro. Comprobante", "Nº Comprobante", "Cbte.", "Documento C-31"], "text", True),
        F("partida", "Partida / Concepto", ["Partida", "Objeto", "Obj.", "Cod. Partida", "Concepto", "Cod. Acreedor", "Acreedor"]),
        F("nro_cheque", "Nº Cheque", ["Nro Cheque", "Nro. Cheque", "Nº Cheque", "N° Cheque", "Cheque", "Numero Cheque", "Número Cheque", "No. Cheque"], "text", True),
        F("nro_recibo", "Nº Recibo", ["Nro Recibo", "Nro. Recibo", "Nº Recibo", "N° Recibo", "Recibo", "Numero Recibo"]),
        F("beneficiario", "Beneficiario", ["Beneficiario", "Nombre o Razón Social", "Nombre o Razon Social", "Girado a", "Pagado a", "Nombre"]),
        F("fecha_emision", "Fecha de Emisión", ["Fecha Emisión", "Fecha Emision", "Fecha Cheque", "Fecha de Emisión", "Fecha"], "date"),
        F("fecha_entregado", "Fecha Entregado", ["Fecha Entregado", "Fecha Entrega", "F. Entregado", "Fecha de Entrega", "Fecha Entregado Cheque"], "date"),
        F("fecha_conciliacion", "Fecha Conciliación", ["Fecha Conciliación", "Fecha Conciliacion", "F. Conciliación", "Fecha de Conciliación", "Fecha Conciliado"], "date"),
        F("estado", "Estado del cheque", ["Estado", "Estado Cheque", "Estado del Cheque"]),
        F("importe", "Importe", ["Importe", "Monto", "Importe Cheque", "Monto Cheque", "Total Líquido", "Total Liquido", "Líquido Pagable", "Total Autorizado"], "num"),
    ],
}

# Etiquetas repetidas que se distinguen por su orden de aparición en la fila
POSITIONAL = {
    "R9_DOC": {"tipo": ["tipo_mov", "regularizacion"], "n": ["n_com", "n_dev", "n_pag"]},
}

EXACT, FUZZY, MISSING, MANUAL = "exacto", "sugerido", "faltante", "manual"
FUZZY_MIN = 0.70


@dataclass
class MapItem:
    field: str
    label: str
    status: str
    header: str | None = None       # texto de cabecera real asignado
    index: int | None = None        # posición de la columna
    score: float = 0.0
    required: bool = False


@dataclass
class MappingResult:
    report: str
    items: dict[str, MapItem] = field(default_factory=dict)
    unassigned: list[tuple[int, str]] = field(default_factory=list)   # cabeceras sin campo

    @property
    def needs_review(self) -> bool:
        return any(i.status in (FUZZY, MISSING) and (i.required or i.status == FUZZY) for i in self.items.values())

    @property
    def missing_required(self) -> list[str]:
        return [i.field for i in self.items.values() if i.required and i.status == MISSING]

    def renamed(self) -> list[tuple[str, str]]:
        """Columnas que llegaron con un nombre distinto al canónico (para alertar al usuario)."""
        out = []
        for it in self.items.values():
            if it.status == FUZZY:
                out.append((it.header or "", it.label))
        return out

    def col_index(self) -> dict[str, int]:
        return {k: v.index for k, v in self.items.items() if v.index is not None}


def _similar(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    r = SequenceMatcher(None, a, b).ratio()
    if len(a) >= 4 and len(b) >= 4 and (a in b or b in a):
        r = max(r, 0.5 + 0.5 * min(len(a), len(b)) / max(len(a), len(b)))
    return r


def suggest_mapping(report: str, headers: list[str | None], learned: dict[str, str] | None = None,
                    overrides: dict[str, int] | None = None) -> MappingResult:
    """Empareja cabeceras reales con campos canónicos.

    headers : lista de textos de cabecera por columna (None si vacía).
    learned : {alias_normalizado: campo} confirmados antes por el usuario.
    overrides: {campo: índice_columna} decisiones manuales del usuario.
    """
    spec = REPORT_FIELDS[report]
    learned = learned or {}
    overrides = overrides or {}
    positional = POSITIONAL.get(report, {})
    norm = [norm_key(h) for h in headers]
    res = MappingResult(report)
    taken_cols: set[int] = set()

    # 0. decisiones manuales del usuario
    for f in spec:
        if f.name in overrides and overrides[f.name] is not None and overrides[f.name] >= 0:
            idx = overrides[f.name]
            res.items[f.name] = MapItem(f.name, f.label, MANUAL, headers[idx] if idx < len(headers) else None, idx, 1.0, f.required)
            taken_cols.add(idx)

    # 1. etiquetas repetidas por posición
    seen_count: dict[str, int] = {}
    for idx, n in enumerate(norm):
        if n in positional and idx not in taken_cols:
            k = seen_count.get(n, 0)
            seen_count[n] = k + 1
            if k < len(positional[n]):
                fname = positional[n][k]
                if fname not in res.items:
                    fld = next(x for x in spec if x.name == fname)
                    res.items[fname] = MapItem(fname, fld.label, EXACT, headers[idx], idx, 1.0, fld.required)
                    taken_cols.add(idx)

    # 2. coincidencia exacta con alias (incluye aprendidos)
    alias_map: dict[str, str] = {}
    for f in spec:
        for a in f.aliases:
            alias_map.setdefault(norm_key(a), f.name)
    for a, fname in learned.items():
        if any(x.name == fname for x in spec):
            alias_map[a] = fname
    for idx, n in enumerate(norm):
        if idx in taken_cols or not n or n in positional:
            continue
        fname = alias_map.get(n)
        if fname and fname not in res.items:
            fld = next(x for x in spec if x.name == fname)
            res.items[fname] = MapItem(fname, fld.label, EXACT, headers[idx], idx, 1.0, fld.required)
            taken_cols.add(idx)

    # 3. similitud (fuzzy) para lo que quedó pendiente; asignación voraz por mejor puntaje
    pending = [f for f in spec if f.name not in res.items]
    cands = []
    for f in pending:
        akeys = [norm_key(a) for a in f.aliases] + [norm_key(f.label)]
        for idx, n in enumerate(norm):
            if idx in taken_cols or not n or n in positional:
                continue
            s = max(_similar(n, k) for k in akeys)
            if s >= FUZZY_MIN:
                cands.append((s, f.name, idx))
    for s, fname, idx in sorted(cands, reverse=True):
        if fname in res.items or idx in taken_cols:
            continue
        fld = next(x for x in spec if x.name == fname)
        res.items[fname] = MapItem(fname, fld.label, FUZZY, headers[idx], idx, round(s, 3), fld.required)
        taken_cols.add(idx)

    for f in spec:
        res.items.setdefault(f.name, MapItem(f.name, f.label, MISSING, None, None, 0.0, f.required))
    res.items = {f.name: res.items[f.name] for f in spec}
    res.unassigned = [(i, headers[i]) for i in range(len(headers)) if i not in taken_cols and norm[i]]
    return res


def header_score(report: str, cells: list) -> int:
    """Cuántas celdas de la fila parecen cabeceras del reporte (para detectar la fila de títulos)."""
    spec = REPORT_FIELDS[report]
    keys = {norm_key(a) for f in spec for a in f.aliases}
    return sum(1 for c in cells if c is not None and norm_key(c) in keys)


def field_by_name(report: str, name: str) -> Field:
    return next(f for f in REPORT_FIELDS[report] if f.name == name)
