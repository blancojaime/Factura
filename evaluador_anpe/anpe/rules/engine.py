"""Motor de reglas D.S. N° 0181 (NB-SABS) para procesos ANPE.

Puro (sin E/S): recibe dataclasses y devuelve un ``ResultadoEvaluacion``.
Flujo:  Evaluación preliminar (V-1)  ->  Económica (corrección aritmética,
márgenes)  ->  Técnica (CUMPLE / NO CUMPLE, puntajes)  ->  Puntaje por método
->  Decisión (ADJUDICACIÓN / DECLARATORIA DESIERTA).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from ..util.numeros import D, fmt, r2
from . import catalogo as C

SI, NO = "PRESENTÓ", "NO PRESENTÓ"
CONTINUA, DESCALIFICA, PENDIENTE = "CONTINÚA", "DESCALIFICA", "PENDIENTE"
CUMPLE, NO_CUMPLE = "CUMPLE", "NO CUMPLE"
ADJUDICAR, DESIERTA = "ADJUDICACIÓN", "DECLARATORIA DESIERTA"

# Causales (código -> (texto, fundamento))
BASE_DBC = "DBC ANPE, numeral «Evaluación Preliminar»"
CAUSALES = {
    "ELEGIBILIDAD": ("El tipo de proponente no es elegible para esta modalidad de contratación.", BASE_DBC),
    "FORM_NO_PRESENTADO": ("No presentó formulario/documento exigido.", BASE_DBC),
    "FIRMA": ("Formulario sin firma (digital validada o escaneada) del proponente/representante legal.", BASE_DBC),
    "DJ_A1": ("Incumplimiento de la Declaración Jurada del Formulario A-1.", BASE_DBC),
    "GARANTIA": ("Garantía de Seriedad de Propuesta no presentada, insuficiente o no vigente.", BASE_DBC + " / D.S. N° 0181"),
    "PRECIO_REF": ("La propuesta económica supera el Precio Referencial.", "DBC ANPE / Art. 27 inc. c D.S. N° 0181"),
    "ERROR_ARIT": ("Error aritmético superior al 2 % entre el monto ofertado y el monto corregido.", BASE_DBC),
    "ERROR_NUM_LIT": ("Diferencia superior al 2 % entre el monto numeral y el literal.", BASE_DBC),
    "BORRONES": ("La propuesta presenta borrones, tachaduras o enmiendas sin salvar.", BASE_DBC),
    "ALTERNATIVAS": ("Presenta dos o más alternativas en la propuesta.", BASE_DBC),
    "NO_SUBSANABLE": ("Error no subsanable.", BASE_DBC),
    "SUBS_VENCIDA": ("No subsanó la observación dentro del plazo otorgado.", BASE_DBC),
    "TEC_NO_CUMPLE": ("No cumple con las especificaciones técnicas / TDR del DBC.", "DBC ANPE, Formulario V-2"),
    "UMBRAL_TEC": ("No alcanzó el puntaje técnico mínimo requerido.", "DBC ANPE, Formulario V-2/V-3"),
    "MANUAL": ("Decisión de la Comisión de Calificación / Responsable de Evaluación.", BASE_DBC),
}


# ------------------------------------------------------------------ entradas
@dataclass
class UnidadCfg:
    id: int
    codigo: str
    descripcion: str
    cantidad: Decimal
    precio_referencial: Decimal


@dataclass
class ProcesoCfg:
    modelo: C.ModeloDBC
    metodo: str
    forma_adjudicacion: str
    precio_referencial: Decimal
    unidades: list = field(default_factory=list)
    variante: str = ""
    formularios: Optional[list] = None  # lista editable por proceso (None = catálogo)
    margen_factores: dict = field(default_factory=dict)  # clave -> Decimal (editable/confirmado)
    margenes_confirmados: bool = False
    garantia_exceptuada: bool = False
    tolerancia_error: Decimal = Decimal("0.02")
    prevalece_literal: bool = True
    plazo_referencial: str = ""

    @property
    def multi(self) -> bool:
        return self.forma_adjudicacion != C.TOTAL

    def unidades_efectivas(self) -> list:
        if self.unidades and self.multi:
            return self.unidades
        if self.unidades and not self.multi:
            return [UnidadCfg(self.unidades[0].id, "TOTAL", "Total del proceso", Decimal(1), self.precio_referencial)]
        return [UnidadCfg(0, "TOTAL", "Total del proceso", Decimal(1), self.precio_referencial)]

    def ponderacion(self) -> C.Ponderacion:
        return C.ponderacion_de(self.modelo, self.metodo)

    def factor(self, clave: str) -> Decimal:
        return D(self.margen_factores.get(clave, C.MARGENES[clave].factor))


@dataclass
class DocPresentado:
    codigo: str
    presento: bool = False
    firma: str = "NINGUNA"  # DIGITAL | ESCANEADA | NINGUNA | NO_APLICA
    vigente: bool = True
    observacion: str = ""


@dataclass
class LineaOferta:
    unidad_id: int
    cantidad: Optional[Decimal]
    precio_unitario: Optional[Decimal]
    total: Optional[Decimal]  # total de línea declarado en la propuesta
    descripcion: str = ""


@dataclass
class TotalDeclarado:
    numeral: Optional[Decimal] = None
    literal: Optional[Decimal] = None


@dataclass
class GarantiaCfg:
    presentada: bool = False
    monto: Decimal = Decimal("0")
    vigente: bool = True


@dataclass
class Proponente:
    id: int
    nombre: str
    tipo: str
    orden: int = 0
    documentos: dict = field(default_factory=dict)  # codigo -> DocPresentado
    garantia: GarantiaCfg = field(default_factory=GarantiaCfg)
    ofertas: list = field(default_factory=list)
    totales: dict = field(default_factory=dict)  # unidad_id -> TotalDeclarado
    dj_cumple: bool = True
    borrones: bool = False
    alternativas: bool = False
    errores_no_subsanables: list = field(default_factory=list)
    preferencias: set = field(default_factory=set)  # márgenes acreditados
    subsanados: set = field(default_factory=set)
    subsanacion_vencida: bool = False
    override: Optional[tuple] = None  # (estado, justificación)
    plazo_ofertado: str = ""


@dataclass
class Requisito:
    id: int
    codigo: str
    descripcion: str
    tipo: str = "CUMPLE"  # CUMPLE | PUNTAJE
    puntaje_max: Decimal = Decimal("0")
    obligatorio: bool = True
    unidad_id: Optional[int] = None  # None = aplica a todas las unidades


@dataclass
class TecInput:
    resultado: str = PENDIENTE  # CUMPLE | NO CUMPLE | PENDIENTE
    puntaje: Decimal = Decimal("0")
    mejora: bool = False
    observacion: str = ""


# ------------------------------------------------------------------ salidas
@dataclass
class Causal:
    codigo: str
    texto: str
    base: str
    detalle: str = ""
    unidad_id: Optional[int] = None

    def completo(self) -> str:
        d = f" {self.detalle}" if self.detalle else ""
        return f"{self.texto}{d} [{self.base}]"


@dataclass
class FilaV1:
    codigo: str
    nombre: str
    estado: str  # PRESENTÓ / NO PRESENTÓ
    firma: str  # OK / FALTA / N/A
    observacion: str = ""


@dataclass
class ResPreliminar:
    proponente_id: int
    estado: str
    v1: list = field(default_factory=list)
    causales: list = field(default_factory=list)
    subsanables: list = field(default_factory=list)  # observaciones pendientes de subsanar
    garantia_requerida: bool = False
    garantia_monto_exigido: Decimal = Decimal("0")


@dataclass
class ResEcon:
    proponente_id: int
    unidad_id: int
    total_numeral: Decimal
    total_literal: Optional[Decimal]
    total_corregido: Decimal
    dif_arit_pct: Decimal
    correcciones: list
    factor: Decimal
    margen: str
    precio_ajustado: Decimal
    precio_referencial: Decimal
    estado: str
    causales: list = field(default_factory=list)
    puntaje_econ: Decimal = Decimal("0")


@dataclass
class ResTec:
    proponente_id: int
    unidad_id: int
    estado: str  # CONTINÚA / DESCALIFICA / PENDIENTE
    no_cumple: list = field(default_factory=list)
    pendientes: list = field(default_factory=list)
    todo_cumple: bool = False
    pts_cumple: Decimal = Decimal("0")
    pts_adicionales: Decimal = Decimal("0")
    pts_criterios: Decimal = Decimal("0")  # suma bruta (estructura PUNTUADA)
    puntaje_tec: Decimal = Decimal("0")  # ponderado al peso técnico
    causales: list = field(default_factory=list)


@dataclass
class FilaResumen:
    unidad_id: int
    proponente_id: int
    nombre: str
    puntaje_econ: Decimal
    puntaje_tec: Decimal
    puntaje_total: Optional[Decimal]
    precio_ajustado: Decimal
    precio_ofertado: Decimal
    orden: Optional[int]
    estado: str
    motivo: str = ""


@dataclass
class Decision:
    unidad_id: int
    unidad: str
    tipo: str  # ADJUDICACIÓN | DECLARATORIA DESIERTA | PENDIENTE
    proponente_id: Optional[int] = None
    proponente: str = ""
    monto: Optional[Decimal] = None
    plazo: str = ""
    causal: str = ""
    fundamento: str = ""
    empate: bool = False


@dataclass
class ResultadoEvaluacion:
    preliminar: dict = field(default_factory=dict)  # prop_id -> ResPreliminar
    economica: dict = field(default_factory=dict)  # (prop_id, unidad_id) -> ResEcon
    tecnica: dict = field(default_factory=dict)  # (prop_id, unidad_id) -> ResTec
    resumen: list = field(default_factory=list)
    decisiones: list = field(default_factory=list)
    advertencias: list = field(default_factory=list)
    estado_global: dict = field(default_factory=dict)  # prop_id -> estado final


# ------------------------------------------------------------------ utilidades
def _causal(cod, detalle="", unidad_id=None) -> Causal:
    t, b = CAUSALES[cod]
    return Causal(cod, t, b, detalle, unidad_id)


def garantia_exigida(cfg: ProcesoCfg, p: Proponente) -> tuple:
    """(¿requerida?, monto exigido). 1 % bienes/obras/servicios; 0,5 % consultoría/supervisión;
    solo si el Precio Referencial > Bs200.000 (por unidad si se adjudica por ítems/lotes)."""
    pct = cfg.modelo.garantia_pct
    if pct == 0 or cfg.garantia_exceptuada:
        return False, Decimal("0")
    umbral = cfg.modelo.umbral_garantia()
    if not cfg.multi:
        base = cfg.precio_referencial
        return (base > umbral), r2(base * pct) if base > umbral else Decimal("0")
    ids = {l.unidad_id for l in p.ofertas}
    base = sum((u.precio_referencial for u in cfg.unidades_efectivas() if u.id in ids and u.precio_referencial > umbral), Decimal("0"))
    return (base > 0), r2(base * pct)


# ------------------------------------------------------------------ 1. Preliminar
def evaluar_preliminar(cfg: ProcesoCfg, p: Proponente) -> ResPreliminar:
    res = ResPreliminar(p.id, CONTINUA)
    causales: list = []
    subs: list = []

    def registrar(cod, detalle, subsanable, clave):
        if not subsanable:
            causales.append(_causal(cod, detalle))
        elif clave in p.subsanados:
            return
        elif p.subsanacion_vencida:
            causales.append(_causal("SUBS_VENCIDA", f"({detalle})"))
        else:
            subs.append(f"{detalle} – SUBSANABLE")

    if p.tipo not in cfg.modelo.tipos_para(cfg.variante):
        causales.append(_causal("ELEGIBILIDAD", f"({C.TIPOS_PROPONENTE.get(p.tipo, p.tipo)})"))

    forms = C.formularios_aplicables(cfg.modelo, p.tipo, cfg.metodo, cfg.formularios)
    for f in forms:
        d = p.documentos.get(f.codigo)
        pres = bool(d and d.presento)
        firma_ok = "N/A"
        if f.firma:
            firma_ok = "OK" if (pres and d.firma in ("DIGITAL", "ESCANEADA")) else "FALTA"
        res.v1.append(FilaV1(f.codigo, f.nombre, SI if pres else NO, firma_ok, d.observacion if d else ""))
        if not pres:
            if f.obligatorio:
                registrar("FORM_NO_PRESENTADO", f"Formulario {f.codigo}", f.subsanable, f.codigo)
        elif f.firma and firma_ok == "FALTA":
            registrar("FIRMA", f"Formulario {f.codigo}", f.firma_subsanable, f"{f.codigo}:firma")

    for de in cfg.modelo.docs_especificos:
        if de.aplica is not None and p.tipo not in de.aplica:
            continue
        d = p.documentos.get(de.codigo)
        pres = bool(d and d.presento)
        res.v1.append(FilaV1(de.codigo, de.nombre, SI if pres else NO, "N/A", d.observacion if d else ""))
        if not pres:
            registrar("FORM_NO_PRESENTADO", de.nombre, de.subsanable, de.codigo)
        elif de.vigencia and not d.vigente:
            causales.append(_causal("NO_SUBSANABLE", f"({de.nombre} no vigente)"))

    # Garantía de seriedad
    req, monto = garantia_exigida(cfg, p)
    res.garantia_requerida, res.garantia_monto_exigido = req, monto
    if req:
        g = p.garantia
        if not g.presentada:
            causales.append(_causal("GARANTIA", f"(no presentada; exigible Bs {monto})"))
        elif r2(g.monto) < monto:
            causales.append(_causal("GARANTIA", f"(monto Bs {r2(g.monto)} < exigido Bs {monto})"))
        elif not g.vigente:
            causales.append(_causal("GARANTIA", "(no vigente)"))

    if not p.dj_cumple:
        causales.append(_causal("DJ_A1"))
    if p.borrones:
        causales.append(_causal("BORRONES"))
    if p.alternativas:
        causales.append(_causal("ALTERNATIVAS"))
    for e in p.errores_no_subsanables:
        causales.append(_causal("NO_SUBSANABLE", f"({e})"))

    res.causales, res.subsanables = causales, subs
    if causales:
        res.estado = DESCALIFICA
    if p.override:
        est, just = p.override
        res.estado = est
        if est == DESCALIFICA and not causales:
            res.causales.append(_causal("MANUAL", f"– {just}"))
        elif est == CONTINUA and causales:
            res.causales = []
            res.subsanables.append(f"Habilitada por decisión motivada de la Comisión: {just}")
    return res


# ------------------------------------------------------------------ 2. Económica
def evaluar_economica_unidad(cfg: ProcesoCfg, p: Proponente, u: UnidadCfg) -> Optional[ResEcon]:
    lineas = [l for l in p.ofertas if l.unidad_id == u.id]
    decl = p.totales.get(u.id, TotalDeclarado())
    if not lineas and decl.numeral is None and decl.literal is None:
        return None  # no cotizó esta unidad

    correcciones: list = []
    corr_total = Decimal("0")
    sum_decl = Decimal("0")
    hay_pu = False
    for l in lineas:
        decl_linea = D(l.total) if l.total is not None else None
        if l.cantidad is not None and l.precio_unitario is not None:
            hay_pu = True
            calc = r2(D(l.cantidad) * D(l.precio_unitario))  # prevalece el precio unitario
            if decl_linea is not None and r2(decl_linea) != calc:
                correcciones.append(f"{l.descripcion or 'Línea'}: total declarado {r2(decl_linea)} corregido a {calc} (prevalece precio unitario)")
            corr_total += calc
            sum_decl += decl_linea if decl_linea is not None else calc
        else:
            corr_total += decl_linea or Decimal("0")
            sum_decl += decl_linea or Decimal("0")

    numeral = D(decl.numeral) if decl.numeral is not None else sum_decl
    literal = D(decl.literal) if decl.literal is not None else None
    declarado = literal if (literal is not None and cfg.prevalece_literal) else numeral
    total = corr_total if lineas else declarado
    if not lineas:
        total = declarado

    causales: list = []
    tol = cfg.tolerancia_error
    if literal is not None and numeral > 0 and abs(literal - numeral) / numeral > tol:
        causales.append(_causal("ERROR_NUM_LIT", f"(numeral {r2(numeral)} vs literal {r2(literal)})", u.id))
    dif = Decimal("0")
    if lineas and hay_pu and declarado > 0:
        dif = abs(corr_total - declarado) / declarado
        if dif > tol:
            causales.append(_causal("ERROR_ARIT", f"(ofertado {r2(declarado)} vs corregido {r2(corr_total)}: {r2(dif * 100)} %)", u.id))
        elif dif > 0:
            correcciones.append(f"Monto total corregido de {r2(declarado)} a {r2(corr_total)} (dif. {r2(dif * 100)} % ≤ 2 %)")
    total = r2(total)

    if total > u.precio_referencial:
        causales.append(_causal("PRECIO_REF", f"(Bs {total} > Bs {r2(u.precio_referencial)})", u.id))

    factor, margen = Decimal("1"), ""
    for k in cfg.modelo.margenes:
        if k in p.preferencias and cfg.factor(k) < factor:
            factor, margen = cfg.factor(k), k
    ajustado = r2(total * factor)
    return ResEcon(p.id, u.id, r2(numeral), r2(literal) if literal is not None else None, total, r2(dif * 100), correcciones,
                   factor, margen, ajustado, r2(u.precio_referencial), DESCALIFICA if causales else CONTINUA, causales)


# ------------------------------------------------------------------ 3. Técnica
def evaluar_tecnica_unidad(cfg: ProcesoCfg, p: Proponente, u: UnidadCfg, reqs: list, tec: dict) -> ResTec:
    pond = cfg.ponderacion()
    rels = [r for r in reqs if r.unidad_id in (None, u.id)]
    r = ResTec(p.id, u.id, CONTINUA)
    cumple_items = [x for x in rels if x.tipo == "CUMPLE"]
    punt_items = [x for x in rels if x.tipo == "PUNTAJE"]
    for q in cumple_items:
        e = tec.get((p.id, q.id), TecInput())
        if e.resultado == NO_CUMPLE and q.obligatorio:
            r.no_cumple.append(f"{q.codigo}: {q.descripcion[:90]}")
        elif e.resultado == PENDIENTE:
            r.pendientes.append(q.codigo)
    r.todo_cumple = not r.no_cumple and not r.pendientes
    suma = Decimal("0")
    for q in punt_items:
        e = tec.get((p.id, q.id), TecInput())
        if e.resultado == PENDIENTE and q.obligatorio:
            r.pendientes.append(q.codigo)
            continue
        suma += max(Decimal("0"), min(D(e.puntaje), D(q.puntaje_max)))
    r.pts_criterios = r2(suma)

    if cfg.metodo in (C.PEMB, C.MC):
        r.puntaje_tec = Decimal("0")  # estos métodos no puntúan: solo CUMPLE / NO CUMPLE
    elif pond.estructura == C.EST_CUMPLE_ADIC:
        r.pts_cumple = pond.pts_cumple if r.todo_cumple else Decimal("0")
        r.pts_adicionales = r2(min(suma, pond.pts_adicionales_max))
        r.puntaje_tec = r2(r.pts_cumple + r.pts_adicionales)
    else:  # PUNTUADA: criterios suman 100 -> se pondera al peso técnico
        r.puntaje_tec = r2(suma * pond.peso_tecnico / Decimal("100"))

    if r.no_cumple:
        r.estado = DESCALIFICA
        r.causales.append(_causal("TEC_NO_CUMPLE", "(" + "; ".join(r.no_cumple) + ")", u.id))
    elif pond.estructura == C.EST_PUNTUADA and pond.umbral_tecnico > 0 and not r.pendientes and suma < pond.umbral_tecnico:
        r.estado = DESCALIFICA
        r.causales.append(_causal("UMBRAL_TEC", f"({suma} < {pond.umbral_tecnico} pts)", u.id))
    elif r.pendientes:
        r.estado = PENDIENTE
    return r


# ------------------------------------------------------------------ 4. Orquestador
def evaluar(cfg: ProcesoCfg, proponentes: list, requisitos: list, tec: dict) -> ResultadoEvaluacion:
    out = ResultadoEvaluacion()
    pond = cfg.ponderacion()
    unidades = cfg.unidades_efectivas()
    nombres = {p.id: p.nombre for p in proponentes}

    if cfg.metodo not in cfg.modelo.metodos:
        out.advertencias.append(f"El método «{C.METODOS.get(cfg.metodo)}» no está previsto para el modelo «{cfg.modelo.nombre}».")
    if cfg.forma_adjudicacion not in cfg.modelo.formas_adj:
        out.advertencias.append(f"La forma de adjudicación «{C.FORMAS_ADJ.get(cfg.forma_adjudicacion)}» no está prevista para el modelo.")
    if cfg.modelo.cuantia_min is not None and not (cfg.modelo.cuantia_min < cfg.precio_referencial <= cfg.modelo.cuantia_max):
        out.advertencias.append(f"Precio Referencial fuera de la cuantía ANPE del modelo (> Bs{cfg.modelo.cuantia_min} y ≤ Bs{cfg.modelo.cuantia_max}).")
    if cfg.metodo == C.PF and cfg.modelo.clave == "SERV_GENERALES" and cfg.variante != "DISCONTINUO":
        out.advertencias.append("Presupuesto Fijo solo es aplicable a servicios discontinuos.")
    usados = {k for p in proponentes for k in p.preferencias if k in cfg.modelo.margenes}
    for k in sorted(usados):
        if not C.MARGENES[k].verificado and not cfg.margenes_confirmados and k not in cfg.margen_factores:
            out.advertencias.append(f"Factor de preferencia «{C.MARGENES[k].nombre}» = {C.MARGENES[k].factor} es PROVISIONAL: confirme el valor en el DBC del proceso.")
    if pond.estructura == C.EST_CUMPLE_ADIC:
        for u in unidades:
            tot = sum((D(q.puntaje_max) for q in requisitos if q.tipo == "PUNTAJE" and q.unidad_id in (None, u.id)), Decimal("0"))
            if tot > pond.pts_adicionales_max:
                out.advertencias.append(f"Las condiciones adicionales (C-2) suman {tot} pts y exceden el máximo de {pond.pts_adicionales_max}; se aplicará el tope.")
    elif pond.estructura == C.EST_PUNTUADA and cfg.metodo != C.PEMB:
        tot = sum((D(q.puntaje_max) for q in requisitos if q.tipo == "PUNTAJE"), Decimal("0"))
        if tot and tot != 100:
            out.advertencias.append(f"Los criterios de evaluación técnica suman {tot} pts (se esperaba 100).")

    # 1. preliminar
    for p in proponentes:
        out.preliminar[p.id] = evaluar_preliminar(cfg, p)
        out.estado_global[p.id] = out.preliminar[p.id].estado

    for u in unidades:
        filas: list = []
        # 2. económica y 3. técnica
        for p in proponentes:
            if out.preliminar[p.id].estado == DESCALIFICA:
                continue
            e = evaluar_economica_unidad(cfg, p, u)
            if e is None:
                continue
            out.economica[(p.id, u.id)] = e
            if e.estado == CONTINUA:
                out.tecnica[(p.id, u.id)] = evaluar_tecnica_unidad(cfg, p, u, requisitos, tec)

        hab = [p for p in proponentes
               if (p.id, u.id) in out.economica and out.economica[(p.id, u.id)].estado == CONTINUA
               and out.tecnica[(p.id, u.id)].estado == CONTINUA]
        pendientes = [p for p in proponentes if (p.id, u.id) in out.tecnica and out.tecnica[(p.id, u.id)].estado == PENDIENTE]

        # puntaje económico (sobre las habilitadas; precio ajustado mínimo)
        if hab and pond.peso_economico > 0 and cfg.metodo in (C.CPTC,):
            pmin = min(out.economica[(p.id, u.id)].precio_ajustado for p in hab)
            for p in hab:
                e = out.economica[(p.id, u.id)]
                e.puntaje_econ = r2(pmin / e.precio_ajustado * pond.peso_economico) if e.precio_ajustado > 0 else Decimal("0")

        # filas de resumen
        for p in proponentes:
            prel = out.preliminar[p.id]
            e = out.economica.get((p.id, u.id))
            t = out.tecnica.get((p.id, u.id))
            if prel.estado == DESCALIFICA:
                filas.append(FilaResumen(u.id, p.id, p.nombre, Decimal("0"), Decimal("0"), None, Decimal("0"), Decimal("0"), None,
                                         DESCALIFICA, "; ".join(c.completo() for c in prel.causales)))
                continue
            if e is None:
                continue
            if e.estado == DESCALIFICA:
                filas.append(FilaResumen(u.id, p.id, p.nombre, Decimal("0"), Decimal("0"), None, e.precio_ajustado, e.total_corregido, None,
                                         DESCALIFICA, "; ".join(c.completo() for c in e.causales)))
                continue
            est = t.estado
            motivo = "; ".join(c.completo() for c in t.causales)
            if cfg.metodo == C.CPTC:
                total = r2(e.puntaje_econ + t.puntaje_tec) if est == CONTINUA else None
            elif cfg.metodo in (C.CAL, C.PF):
                total = t.puntaje_tec if est == CONTINUA else None
                if total is not None and pond.peso_tecnico not in (0, 100):
                    total = r2(t.puntaje_tec * 100 / pond.peso_tecnico)
            else:
                total = None
            filas.append(FilaResumen(u.id, p.id, p.nombre, e.puntaje_econ, t.puntaje_tec, total, e.precio_ajustado, e.total_corregido, None, est, motivo))

        # orden de prelación
        orden_ids = {p.id: p.orden for p in proponentes}
        ok = [f for f in filas if f.estado == CONTINUA]
        if cfg.metodo in (C.PEMB, C.MC):
            ok.sort(key=lambda f: (f.precio_ajustado, orden_ids[f.proponente_id]))
        else:
            ok.sort(key=lambda f: (-(f.puntaje_total or 0), -f.puntaje_tec, f.precio_ajustado, orden_ids[f.proponente_id]))
        empate = False
        for i, f in enumerate(ok, 1):
            f.orden = i
        if len(ok) > 1:
            a, b = ok[0], ok[1]
            if cfg.metodo in (C.PEMB, C.MC):
                empate = a.precio_ajustado == b.precio_ajustado
            else:
                empate = a.puntaje_total == b.puntaje_total and a.puntaje_tec == b.puntaje_tec and a.precio_ajustado == b.precio_ajustado
        out.resumen.extend(sorted(filas, key=lambda f: (f.orden is None, f.orden or 0, f.nombre)))
        out.decisiones.append(_decidir(cfg, u, proponentes, out, ok, pendientes, empate, nombres))

    for p in proponentes:
        if out.estado_global[p.id] == CONTINUA:
            filas_p = [f for f in out.resumen if f.proponente_id == p.id]
            if filas_p and all(f.estado == DESCALIFICA for f in filas_p):
                out.estado_global[p.id] = DESCALIFICA
    return out


def _decidir(cfg, u, proponentes, out, ok, pendientes, empate, nombres) -> Decision:
    d = Decision(u.id, u.descripcion, ADJUDICAR)
    if pendientes:
        d.tipo = PENDIENTE
        d.fundamento = "Existen requisitos técnicos sin evaluar (PENDIENTE) para: " + ", ".join(nombres[p.id] for p in pendientes)
        return d
    if ok:
        g = ok[0]
        p = next(x for x in proponentes if x.id == g.proponente_id)
        d.proponente_id, d.proponente = p.id, p.nombre
        d.monto = g.precio_ofertado
        d.plazo = p.plazo_ofertado or cfg.plazo_referencial
        d.empate = empate
        if cfg.metodo in (C.PEMB, C.MC):
            d.fundamento = (f"Propuesta habilitada de menor precio evaluado (Bs {fmt(g.precio_ajustado)}) que cumple todos los requisitos técnicos y legales del DBC.")
        else:
            d.fundamento = (f"Mayor puntaje total ({fmt(g.puntaje_total)} pts) entre las propuestas habilitadas, método {C.METODOS[cfg.metodo]}.")
        if empate:
            d.fundamento += " ATENCIÓN: existe empate en el primer lugar; aplicar el criterio de desempate previsto en el DBC (sorteo)."
        return d

    d.tipo = DESIERTA
    d.proponente_id = None
    if not proponentes:
        d.causal = "A"
    else:
        # C: todas las propuestas habilitadas en la etapa preliminar fueron descalificadas únicamente por precio > referencial
        econ = [out.economica.get((p.id, u.id)) for p in proponentes]
        solo_precio = all(
            e is not None and e.estado == DESCALIFICA and all(c.codigo == "PRECIO_REF" for c in e.causales)
            for e in econ
        )
        d.causal = "C" if solo_precio else "B"
    d.fundamento = C.CAUSALES_DESIERTA[d.causal]
    return d
