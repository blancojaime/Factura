"""Catálogo normativo: los 9 modelos de DBC ANPE (D.S. N° 0181 - NB-SABS).

Todo lo que cambia de un modelo a otro (formularios exigidos, proponentes
elegibles, márgenes de preferencia, garantía de seriedad, métodos, ponderaciones)
vive aquí como DATOS, no como lógica. El motor (`engine.py`) es genérico.

IMPORTANTE - parámetros a confirmar con el DBC vigente de cada proceso:
cada ``Margen`` lleva el indicador ``verificado``. Los factores 0,95 (Empresa
Nacional - Obras) y 0,90 (BPM - Medicamentos) provienen de la especificación del
proyecto; los demás son VALORES PROVISIONALES que el motor reporta como
advertencia hasta que el usuario los confirme (se editan por proceso).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

# --------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------
PJ, EU, PN, AA = "PERSONA_JURIDICA", "EMPRESA_UNIPERSONAL", "PERSONA_NATURAL", "ASOCIACION_ACCIDENTAL"
TIPOS_PROPONENTE = {
    PJ: "Persona jurídica (empresa)",
    EU: "Empresa unipersonal",
    PN: "Persona natural",
    AA: "Asociación accidental",
}

PEMB = "PRECIO_EVALUADO_MAS_BAJO"
CPTC = "CALIDAD_PROPUESTA_TECNICA_COSTO"
CAL = "CALIDAD"
PF = "PRESUPUESTO_FIJO"
MC = "MENOR_COSTO"
METODOS = {
    PEMB: "Precio Evaluado Más Bajo",
    CPTC: "Calidad, Propuesta Técnica y Costo",
    CAL: "Calidad",
    PF: "Presupuesto Fijo",
    MC: "Menor Costo",
}

TOTAL, ITEMS, LOTES, TRAMOS, PAQUETES, RAMOS = "TOTAL", "ITEMS", "LOTES", "TRAMOS", "PAQUETES", "RAMOS"
FORMAS_ADJ = {
    TOTAL: "Por el Total",
    ITEMS: "Por Ítems",
    LOTES: "Por Lotes",
    TRAMOS: "Por Tramos",
    PAQUETES: "Por Paquetes",
    RAMOS: "Por Ramos",
}

# Estructura de puntaje técnico
EST_CUMPLE_ADIC = "CUMPLE_MAS_ADICIONALES"  # 35 pts CUMPLE + hasta 35 pts condiciones adicionales (C-2)
EST_PUNTUADA = "PUNTUADA"  # criterios con puntaje (suma 100), ponderados al peso técnico

TIPOS_ACTIVIDAD_PREVIA = [
    "INSPECCION_PREVIA",
    "CONSULTAS_ESCRITAS",
    "REUNION_ACLARACION",
    "ENMIENDAS_APROBACION_DBC",
]
ACTIVIDADES_LABEL = {
    "INSPECCION_PREVIA": "Inspección Previa",
    "CONSULTAS_ESCRITAS": "Consultas Escritas sobre el DBC",
    "REUNION_ACLARACION": "Reunión Informativa de Aclaración",
    "ENMIENDAS_APROBACION_DBC": "Enmiendas / Aprobación del DBC",
}

CAUSALES_DESIERTA = {
    "A": "No se presentaron propuestas (Art. 27 D.S. N° 0181, inc. a).",
    "B": "Ninguna de las propuestas cumplió con lo especificado en el DBC (Art. 27 D.S. N° 0181, inc. b).",
    "C": "Los precios de todas las propuestas económicas superaron el Precio Referencial (Art. 27 D.S. N° 0181, inc. c).",
}

UMBRAL_GARANTIA = Decimal("200000")


# --------------------------------------------------------------------------
# Estructuras
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Margen:
    clave: str
    nombre: str
    factor: Decimal
    verificado: bool
    base: str = ""


MARGENES: dict[str, Margen] = {
    "EMPRESA_NACIONAL": Margen("EMPRESA_NACIONAL", "Empresa nacional (Obras) – 5 %", Decimal("0.95"), True, "Especificación del proyecto / DBC Obras"),
    "BPM": Margen("BPM", "Buenas Prácticas de Manufactura – Medicamentos (10 %)", Decimal("0.90"), True, "Especificación del proyecto / DBC Medicamentos"),
    "MYPE_OECAS_APP": Margen("MYPE_OECAS_APP", "MyPES / OECAS / APP", Decimal("0.80"), False, "VALOR PROVISIONAL: confirmar en el DBC del proceso"),
    "PRODUCCION_NACIONAL": Margen("PRODUCCION_NACIONAL", "Producción nacional", Decimal("0.80"), False, "VALOR PROVISIONAL: confirmar en el DBC del proceso"),
}


@dataclass(frozen=True)
class Formulario:
    codigo: str
    nombre: str
    obligatorio: bool = True
    firma: bool = False  # exige firma (digital o escaneada)
    firma_subsanable: bool = True
    subsanable: bool = True  # ¿su omisión es subsanable?
    aplica: Optional[tuple] = None  # tipos de proponente a los que aplica (None = todos)
    metodos: Optional[tuple] = None  # métodos en que es exigible (None = todos)


@dataclass(frozen=True)
class DocEspecifico:
    """Documento legal/técnico propio de la modalidad (Registro Sanitario, Certificado APS...)."""
    codigo: str
    nombre: str
    claves: tuple  # palabras clave para detección automática en el PDF
    subsanable: bool = False
    aplica: Optional[tuple] = None
    vigencia: bool = False  # se debe verificar vigencia


@dataclass(frozen=True)
class Ponderacion:
    estructura: str = EST_CUMPLE_ADIC
    peso_economico: Decimal = Decimal("30")
    peso_tecnico: Decimal = Decimal("70")
    pts_cumple: Decimal = Decimal("35")  # solo EST_CUMPLE_ADIC
    pts_adicionales_max: Decimal = Decimal("35")  # solo EST_CUMPLE_ADIC
    umbral_tecnico: Decimal = Decimal("0")  # % mínimo del puntaje técnico (0-100) para ser habilitado


@dataclass(frozen=True)
class ModeloDBC:
    id: int
    clave: str
    nombre: str
    proponentes: tuple
    formularios: tuple
    metodos: tuple
    formas_adj: tuple
    garantia_pct: Decimal
    margenes: tuple
    form_v1: str
    form_v2: str
    form_v3: str
    ponderacion: dict = field(default_factory=dict)  # método -> Ponderacion
    docs_especificos: tuple = ()
    variantes: tuple = ()  # (clave, etiqueta)
    cuantia_min: Optional[Decimal] = None
    cuantia_max: Optional[Decimal] = None
    notas: str = ""
    subasta: bool = False

    def umbral_garantia(self) -> Decimal:
        return UMBRAL_GARANTIA

    def tipos_para(self, variante: str = "") -> tuple:
        if self.clave == "SUPERVISION" and variante == "PERSONA_NATURAL":
            return (PN,)
        return self.proponentes


# --------------------------------------------------------------------------
# Formularios reutilizables
# --------------------------------------------------------------------------
A1 = Formulario("A-1", "Presentación de Propuesta y Declaración Jurada", firma=True, firma_subsanable=False, subsanable=False)
RE = Formulario("RE", "Reporte Electrónico de precios (RUPE/SICOES)", subsanable=False)


def _a2(prefix="A-2"):
    return (
        Formulario(f"{prefix}a", "Identificación del proponente – Persona jurídica", aplica=(PJ,)),
        Formulario(f"{prefix}b", "Identificación del proponente – Empresa unipersonal", aplica=(EU,)),
        Formulario(f"{prefix}c", "Identificación del proponente – Asociación accidental", aplica=(AA,)),
        Formulario(f"{prefix}d", "Identificación del proponente – Persona natural", aplica=(PN,)),
    )


_PP_CUMPLE = Ponderacion(EST_CUMPLE_ADIC, Decimal("30"), Decimal("70"), Decimal("35"), Decimal("35"), Decimal("0"))
_PP_CONSULT = Ponderacion(EST_PUNTUADA, Decimal("30"), Decimal("70"), Decimal("0"), Decimal("0"), Decimal("70"))
_PP_CALIDAD = Ponderacion(EST_PUNTUADA, Decimal("0"), Decimal("100"), Decimal("0"), Decimal("0"), Decimal("70"))

# --------------------------------------------------------------------------
# Los 9 modelos
# --------------------------------------------------------------------------
_M: list[ModeloDBC] = []

_M.append(ModeloDBC(
    id=1, clave="BIENES", nombre="Adquisición de Bienes",
    proponentes=(PJ, EU, PN, AA),
    formularios=(A1, *_a2(), RE,
                 Formulario("C-1", "Especificaciones técnicas propuestas", subsanable=False),
                 Formulario("C-2", "Condiciones adicionales", obligatorio=False, firma=True, metodos=(CPTC,))),
    metodos=(PEMB, CPTC),
    formas_adj=(TOTAL, ITEMS, LOTES, PAQUETES),
    garantia_pct=Decimal("0.01"),
    margenes=("MYPE_OECAS_APP", "PRODUCCION_NACIONAL"),
    form_v1="Formulario V-1 – Evaluación Preliminar",
    form_v2="Formulario V-2 – Evaluación de Especificaciones Técnicas (CUMPLE / NO CUMPLE)",
    form_v3="Formulario V-3 – Condiciones Adicionales (C-2) y puntaje",
    ponderacion={PEMB: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("0")), CPTC: _PP_CUMPLE},
    subasta=True,
    notas="Incluye adjudicación por total, ítems o lotes; subasta electrónica cuando aplique.",
))

_M.append(ModeloDBC(
    id=2, clave="OBRAS", nombre="Contratación de Obras",
    proponentes=(PJ, EU, AA),
    formularios=(A1, *_a2()[:3],
                 Formulario("A-7", "Cronograma de ejecución de obra", firma=False, subsanable=False),
                 Formulario("A-8", "Cronograma de movilización / personal y equipo", subsanable=True),
                 Formulario("B-1", "Presupuesto por ítems y general de la obra", subsanable=False),
                 Formulario("B-2", "Análisis de precios unitarios", subsanable=False),
                 Formulario("B-3", "Cargas sociales / beneficios sociales e IVA", subsanable=True),
                 RE,
                 Formulario("C-1", "Especificaciones técnicas propuestas", subsanable=False),
                 Formulario("C-2", "Condiciones adicionales", obligatorio=False, firma=True, metodos=(CPTC,))),
    metodos=(PEMB, CPTC),
    formas_adj=(TOTAL, ITEMS, LOTES),
    garantia_pct=Decimal("0.01"),
    margenes=("EMPRESA_NACIONAL",),
    form_v1="Formulario V-1 – Evaluación Preliminar (Obras)",
    form_v2="Formulario V-2 – Evaluación de Especificaciones Técnicas (CUMPLE / NO CUMPLE)",
    form_v3="Formulario V-3 – Calidad / Propuesta Técnica y Costo",
    ponderacion={PEMB: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("0")), CPTC: _PP_CUMPLE},
    notas="Margen de preferencia para empresa nacional 5 % (factor 0,95).",
))

_M.append(ModeloDBC(
    id=3, clave="SERV_GENERALES", nombre="Servicios Generales",
    proponentes=(PJ, EU, PN, AA),
    formularios=(A1, *_a2(), RE,
                 Formulario("C-1", "Especificaciones técnicas propuestas", subsanable=False),
                 Formulario("C-2", "Condiciones adicionales", obligatorio=False, firma=True, metodos=(CPTC,))),
    metodos=(PEMB, CPTC, PF),
    formas_adj=(TOTAL, ITEMS, LOTES),
    garantia_pct=Decimal("0.01"),
    margenes=("MYPE_OECAS_APP",),
    form_v1="Formulario V-1 – Evaluación Preliminar",
    form_v2="Formulario V-2 – Evaluación de Especificaciones Técnicas",
    form_v3="Formulario V-3 – Condiciones Adicionales (C-2)",
    ponderacion={PEMB: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("0")), CPTC: _PP_CUMPLE,
                 PF: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("100"), Decimal("50"), Decimal("50"))},
    variantes=(("CONTINUO", "Servicio continuo"), ("DISCONTINUO", "Servicio discontinuo")),
    notas="Presupuesto Fijo solo para servicios discontinuos.",
))

_M.append(ModeloDBC(
    id=4, clave="CONSULTORIA_EMPRESAS", nombre="Servicios de Consultoría para Empresas Consultoras",
    proponentes=(PJ, EU, AA),
    formularios=(A1, *_a2()[:3],
                 Formulario("A-3", "Experiencia general y específica de la empresa", subsanable=False),
                 Formulario("A-4", "Experiencia y formación del Gerente / Director del servicio", firma=True, subsanable=False),
                 Formulario("A-5", "Personal clave propuesto (formación y experiencia)", firma=True, subsanable=False),
                 Formulario("A-6", "Compromiso del personal clave", obligatorio=False, firma=True),
                 Formulario("B-1", "Propuesta económica", subsanable=False),
                 Formulario("C-1", "Propuesta técnica (enfoque y metodología)", subsanable=False),
                 Formulario("C-2", "Condiciones adicionales", obligatorio=False, firma=True)),
    metodos=(CPTC, CAL, PF, MC),
    formas_adj=(TOTAL,),
    garantia_pct=Decimal("0.005"),
    margenes=(),
    form_v1="Formulario V-1 – Evaluación Preliminar (Consultoría)",
    form_v2="Formulario V-2 – Evaluación de la Propuesta Técnica",
    form_v3="Formulario V-3 – Evaluación Económica y Puntaje Total",
    ponderacion={CPTC: _PP_CONSULT, CAL: _PP_CALIDAD, PF: _PP_CALIDAD, MC: Ponderacion(EST_PUNTUADA, Decimal("0"), Decimal("100"), umbral_tecnico=Decimal("70"))},
    notas="Garantía de seriedad de propuesta 0,5 %. Umbral técnico 70/100 (editable).",
))

_M.append(ModeloDBC(
    id=5, clave="CONSULTORIA_INDIVIDUAL", nombre="Servicios de Consultoría Individual",
    proponentes=(PN,),
    formularios=(A1, Formulario("A-2d", "Identificación del proponente – Persona natural", aplica=(PN,)),
                 Formulario("B-1", "Propuesta económica", subsanable=False),
                 Formulario("C-1", "Formación y experiencia del consultor", firma=True, subsanable=False)),
    metodos=(CAL, CPTC),
    formas_adj=(TOTAL,),
    garantia_pct=Decimal("0.005"),
    margenes=(),
    form_v1="Formulario V-1 – Evaluación Preliminar (Consultor Individual)",
    form_v2="Formulario V-2 – Evaluación de Formación y Experiencia (C-1)",
    form_v3="Formulario V-3 – Puntaje Total",
    ponderacion={CPTC: _PP_CONSULT, CAL: _PP_CALIDAD},
    variantes=(("LINEA", "Consultor individual de línea"), ("PRODUCTO", "Consultor individual por producto")),
    notas="Dirigida solo a personas naturales. CPTC: 30 pts económica / 70 pts técnica.",
))

_M.append(ModeloDBC(
    id=6, clave="SUPERVISION", nombre="Servicios de Supervisión Técnica",
    proponentes=(PJ, EU, AA, PN),
    formularios=(A1, *_a2()[:3],
                 Formulario("A-3", "Experiencia general y específica", subsanable=False, aplica=(PJ, EU, AA)),
                 Formulario("A-4", "Experiencia del Gerente / Supervisor principal", firma=True, subsanable=False),
                 Formulario("A-5", "Personal clave propuesto", firma=True, subsanable=False, aplica=(PJ, EU, AA)),
                 Formulario("B-1", "Propuesta económica", subsanable=False),
                 Formulario("C-1", "Propuesta técnica", subsanable=False),
                 Formulario("C-2", "Condiciones adicionales", obligatorio=False, firma=True)),
    metodos=(CPTC, CAL, PF, MC),
    formas_adj=(TOTAL,),
    garantia_pct=Decimal("0.005"),
    margenes=(),
    form_v1="Formulario V-1a / V-1b – Evaluación Preliminar (Supervisión)",
    form_v2="Formulario V-2 – Evaluación de la Propuesta Técnica",
    form_v3="Formulario V-3 – Evaluación Económica y Puntaje Total",
    ponderacion={CPTC: _PP_CONSULT, CAL: _PP_CALIDAD, PF: _PP_CALIDAD, MC: Ponderacion(EST_PUNTUADA, Decimal("0"), Decimal("100"), umbral_tecnico=Decimal("70"))},
    variantes=(("EMPRESA", "Empresas consultoras (V-1a)"), ("PERSONA_NATURAL", "Personas naturales – multidisciplinario (V-1b)")),
    notas="Dirigida a empresas consultoras o a personas naturales según el carácter multidisciplinario.",
))

_M.append(ModeloDBC(
    id=7, clave="MEDICAMENTOS", nombre="Adquisición de Productos Farmacéuticos – Medicamentos",
    proponentes=(PJ, EU, AA),
    formularios=(A1, *_a2()[:3], RE,
                 Formulario("C-1", "Especificaciones técnicas del medicamento ofertado", subsanable=False),
                 Formulario("C-2", "Condiciones adicionales", obligatorio=False, firma=True, metodos=(CPTC,))),
    metodos=(PEMB, CPTC),
    formas_adj=(ITEMS,),
    garantia_pct=Decimal("0.01"),
    margenes=("BPM", "PRODUCCION_NACIONAL"),
    docs_especificos=(
        DocEspecifico("RS", "Registro Sanitario AGEMED vigente", ("registro sanitario", "agemed"), subsanable=False, vigencia=True),
        DocEspecifico("CONCAMYT", "Certificado CONCAMYT-INLASA", ("concamyt", "inlasa"), subsanable=False),
    ),
    form_v1="Formulario V-1 – Evaluación Preliminar (Medicamentos)",
    form_v2="Formulario V-2 – Evaluación de Especificaciones Técnicas (Medicamentos)",
    form_v3="Formulario V-3 – Condiciones Adicionales (C-2)",
    ponderacion={PEMB: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("0")), CPTC: _PP_CUMPLE},
    notas="Adjudicación por ítems; priorización de producción nacional; margen BPM 10 % (factor 0,90).",
))

_M.append(ModeloDBC(
    id=8, clave="SEGUROS", nombre="Contratación de Seguros",
    proponentes=(PJ,),
    formularios=(A1, Formulario("A-2a", "Identificación del proponente – Persona jurídica", aplica=(PJ,)),
                 Formulario("B-1", "Tasas y Primas", subsanable=False),
                 Formulario("B-2", "Resumen de Primas", subsanable=False),
                 Formulario("C-1", "Propuesta técnica", subsanable=False)),
    metodos=(PEMB, CPTC),
    formas_adj=(TOTAL, LOTES, RAMOS),
    garantia_pct=Decimal("0.01"),
    margenes=(),
    docs_especificos=(
        DocEspecifico("APS", "Certificado Único vigente emitido por la APS", ("autoridad de fiscalizacion y control de pensiones", "aps", "certificado unico"), subsanable=False, vigencia=True),
    ),
    form_v1="Formulario V-1 – Evaluación Preliminar (Seguros)",
    form_v2="Formulario V-2 – Evaluación de la Propuesta Técnica",
    form_v3="Formulario V-3 – Evaluación Económica (Primas)",
    ponderacion={PEMB: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("0")), CPTC: _PP_CUMPLE},
    cuantia_min=Decimal("20000"), cuantia_max=Decimal("60000"),
    notas="Cuantía ANPE específica: mayor a Bs20.000 y hasta Bs60.000.",
))

_M.append(ModeloDBC(
    id=9, clave="INMUEBLES", nombre="Adquisición o Arrendamiento de Bienes Inmuebles",
    proponentes=(PJ, EU, PN, AA),
    formularios=(A1, *_a2(), RE,
                 Formulario("C-1", "Características del inmueble ofertado", subsanable=False)),
    metodos=(PEMB,),
    formas_adj=(TOTAL,),
    garantia_pct=Decimal("0.01"),
    margenes=(),
    docs_especificos=(
        DocEspecifico("TDP", "Testimonio de Derecho Propietario", ("testimonio", "derecho propietario"), subsanable=False),
        DocEspecifico("FR", "Folio Real / Tarjeta Computarizada de Derechos Reales", ("folio real", "tarjeta computarizada", "derechos reales"), subsanable=False, vigencia=True),
        DocEspecifico("PODER", "Poder del Representante Legal", ("poder", "representante legal"), subsanable=True, aplica=(PJ, AA)),
    ),
    form_v1="Formulario V-1 – Evaluación Preliminar (Inmuebles)",
    form_v2="Formulario V-2 – Evaluación de Características del Inmueble",
    form_v3="Formulario V-3 – Resumen",
    ponderacion={PEMB: Ponderacion(EST_CUMPLE_ADIC, Decimal("0"), Decimal("0"))},
    variantes=(("ADQUISICION", "Adquisición"), ("ARRENDAMIENTO", "Arrendamiento")),
    notas="Método Precio Evaluado Más Bajo.",
))

MODELOS: dict[str, ModeloDBC] = {m.clave: m for m in _M}
MODELOS_POR_ID: dict[int, ModeloDBC] = {m.id: m for m in _M}


def get_modelo(clave_o_id) -> ModeloDBC:
    if isinstance(clave_o_id, int) or str(clave_o_id).isdigit():
        return MODELOS_POR_ID[int(clave_o_id)]
    return MODELOS[clave_o_id]


def ponderacion_de(modelo: ModeloDBC, metodo: str) -> Ponderacion:
    return modelo.ponderacion.get(metodo, Ponderacion())


def formularios_aplicables(modelo: ModeloDBC, tipo: str, metodo: str, formularios=None) -> list[Formulario]:
    """Formularios exigibles a un proponente de ``tipo`` bajo ``metodo``."""
    out = []
    for f in (formularios if formularios is not None else modelo.formularios):
        if f.aplica is not None and tipo not in f.aplica:
            continue
        if f.metodos is not None and metodo not in f.metodos:
            continue
        out.append(f)
    return out
