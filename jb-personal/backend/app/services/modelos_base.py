"""Modelos .docx BASE (de ejemplo) para contratos y adendas. Llevan marcadores {{VARIABLE}} y un pie de «validar con la Unidad Jurídica».

Son un punto de partida genérico: cada institución debe reemplazarlos por sus modelos aprobados («Contratos → Modelos → Subir modelo»)
usando los mismos marcadores (la lista está en la pantalla de Modelos y en el manual).
"""
from __future__ import annotations

import io

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

PIE = "MODELO BASE DE EJEMPLO — debe ser revisado y aprobado por la Unidad Jurídica antes de su uso"


def _nuevo():
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21.59), Cm(27.94)
    s.left_margin = s.right_margin = Cm(2.5)
    s.top_margin = s.bottom_margin = Cm(2.2)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(10.5)
    st.paragraph_format.space_after = Pt(7)
    p = s.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(PIE)
    r.font.size, r.italic = Pt(7.5), True
    return d


def _titulo(d, texto, size=13):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(texto)
    r.bold, r.font.size = True, Pt(size)


def _par(d, texto, negrita_inicio=None, justificado=True):
    p = d.add_paragraph()
    if justificado:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if negrita_inicio:
        r = p.add_run(negrita_inicio + " ")
        r.bold = True
    p.add_run(texto)
    return p


def _firmas(d, izq, der):
    t = d.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, lineas in zip(t.rows[0].cells, (izq, der)):
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cell.paragraphs[0].add_run("\n\n\n_____________________________")
        for i, l in enumerate(lineas):
            q = cell.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_after = Pt(0)
            r = q.add_run(l)
            r.bold = i < 2
            r.font.size = Pt(9.5)


def principal() -> bytes:
    d = _nuevo()
    _titulo(d, "{{TIPO_DOCUMENTO}}")
    _titulo(d, "N° {{CODIGO}}", 11)
    _par(d, "Conste por el presente documento privado que, a su solo reconocimiento de firmas y rúbricas, surtirá efectos de documento público, el "
            "contrato de {{MODALIDAD_TEXTO}} que se suscribe al tenor de las siguientes cláusulas:")
    _par(d, "{{ENTIDAD}}, con domicilio en {{DIRECCION_ENTIDAD}}, representado legalmente por {{MAE_NOMBRE}}, {{MAE_CARGO}}, en adelante denominado "
            "EL CONTRATANTE; y {{NOMBRE_COMPLETO}}, con C.I. {{CI}} {{EXPEDIDO}}, de nacionalidad {{NACIONALIDAD}}, de estado civil {{ESTADO_CIVIL}}, "
            "de profesión {{PROFESION}}, con domicilio en {{DOMICILIO}}, en adelante denominado(a) EL CONTRATADO(A).", "PRIMERA.- (PARTES).")
    _par(d, "El presente contrato se suscribe en el marco de {{BASE_LEGAL}}. La contratación se financia con cargo a la partida presupuestaria {{PARTIDA}}.",
         "SEGUNDA.- (ANTECEDENTES Y BASE LEGAL).")
    _par(d, "EL CONTRATANTE contrata los servicios de EL CONTRATADO(A) para desempeñar el cargo o servicio de {{CARGO}}, dependiente de {{UNIDAD}}, "
            "con el siguiente objeto: {{OBJETO}}", "TERCERA.- (OBJETO).")
    _par(d, "El presente contrato tiene una duración de {{PLAZO_TEXTO}}, computables desde el {{FECHA_INICIO}} hasta el {{FECHA_FIN}}, sin que su vencimiento "
            "genere derecho a continuidad, estabilidad o renovación automática.", "CUARTA.- (PLAZO).")
    _par(d, "EL CONTRATANTE pagará a EL CONTRATADO(A) un {{CONCEPTO_PAGO}} mensual de Bs {{MONTO_MENSUAL}} ({{MONTO_LITERAL}}), monto total de Bs {{MONTO_TOTAL}} "
            "({{MONTO_TOTAL_LITERAL}}) por el plazo pactado, sujeto a los descuentos de ley y a los descuentos por faltas, atrasos y permisos sin goce de haberes "
            "conforme al reglamento interno vigente.", "QUINTA.- (MONTO Y FORMA DE PAGO).")
    _par(d, "EL CONTRATADO(A) se obliga a cumplir con diligencia las funciones del cargo, a respetar la jornada y los horarios establecidos y el control de "
            "asistencia, a guardar confidencialidad sobre la información a la que acceda, a presentar los informes que se le requieran y, al concluir el contrato, "
            "a entregar la documentación, bienes y activos que estén a su cargo.", "SEXTA.- (OBLIGACIONES DEL CONTRATADO).")
    _par(d, "EL CONTRATANTE se obliga a cancelar oportunamente el {{CONCEPTO_PAGO}} pactado, a proporcionar los medios necesarios para el cumplimiento de las funciones "
            "y a supervisar el trabajo realizado.", "SÉPTIMA.- (OBLIGACIONES DEL CONTRATANTE).")
    _par(d, "EL CONTRATADO(A) declara no estar comprendido(a) en las causales de incompatibilidad ni de prohibición para el ejercicio de la función pública y no "
            "percibir otra remuneración del Estado incompatible con la presente contratación.", "OCTAVA.- (INCOMPATIBILIDAD).")
    _par(d, "El contrato concluye por vencimiento del plazo, por mutuo acuerdo, por renuncia, por incumplimiento de obligaciones o por las demás causales previstas en "
            "la normativa vigente.", "NOVENA.- (CAUSALES DE CONCLUSIÓN).")
    _par(d, "Las controversias derivadas del presente contrato se resolverán, en primera instancia, por conciliación entre las partes y, en su defecto, ante la "
            "jurisdicción competente.", "DÉCIMA.- (SOLUCIÓN DE CONTROVERSIAS).")
    _par(d, "Las partes declaran su plena conformidad con el contenido de todas y cada una de las cláusulas. En constancia, firman en {{CIUDAD}}, a {{FECHA_SUSCRIPCION}}.",
         "UNDÉCIMA.- (CONFORMIDAD).")
    _firmas(d, ["{{MAE_NOMBRE}}", "{{MAE_CARGO}}", "EL CONTRATANTE"], ["{{NOMBRE_COMPLETO}}", "C.I. {{CI}}", "EL CONTRATADO(A)"])
    return _bytes(d)


def adenda(primera: bool) -> bytes:
    d = _nuevo()
    _titulo(d, "ADENDA N° {{NRO_ADENDA}} AL {{TIPO_CONTRATO_PRINCIPAL}}")
    _titulo(d, "N° {{CODIGO_CONTRATO}}  ·  Código de la adenda: {{CODIGO}}", 10.5)
    _par(d, "Conste por el presente documento la adenda {{ADENDA_ORDINAL}} de ampliación de plazo, que se suscribe al tenor de las siguientes cláusulas:")
    if primera:
        antecedente = ("Mediante {{TIPO_CONTRATO_PRINCIPAL}} N° {{CODIGO_CONTRATO}}, suscrito el {{FECHA_CONTRATO_PRINCIPAL}}, {{ENTIDAD}}, representado por "
                       "{{MAE_NOMBRE}}, {{MAE_CARGO}}, contrató a {{NOMBRE_COMPLETO}}, con C.I. {{CI}} {{EXPEDIDO}}, para desempeñar el cargo o servicio de {{CARGO}}, "
                       "con vigencia desde el {{FECHA_INICIO_CONTRATO_PRINCIPAL}} hasta el {{FECHA_FIN_ANTERIOR}}.")
    else:
        antecedente = ("Mediante {{TIPO_CONTRATO_PRINCIPAL}} N° {{CODIGO_CONTRATO}}, suscrito el {{FECHA_CONTRATO_PRINCIPAL}}, {{ENTIDAD}}, representado por "
                       "{{MAE_NOMBRE}}, {{MAE_CARGO}}, contrató a {{NOMBRE_COMPLETO}}, con C.I. {{CI}} {{EXPEDIDO}}, para desempeñar el cargo o servicio de {{CARGO}}. "
                       "El contrato fue ampliado mediante {{ADENDAS_ANTERIORES}}, y su vigencia actual concluye el {{FECHA_FIN_ANTERIOR}}.")
    _par(d, antecedente, "PRIMERA.- (ANTECEDENTES).")
    _par(d, "Por necesidad institucional y existiendo disponibilidad presupuestaria en la partida {{PARTIDA}}, las partes acuerdan ampliar el plazo del contrato por "
            "{{PLAZO_TEXTO}}, computables desde el {{FECHA_INICIO}} hasta el {{NUEVA_FECHA_FIN}}.", "SEGUNDA.- (OBJETO DE LA ADENDA).")
    _par(d, "Se mantiene el {{CONCEPTO_PAGO}} mensual de Bs {{MONTO_MENSUAL}} ({{MONTO_LITERAL}}), sujeto a los descuentos de ley y a los descuentos por faltas, "
            "atrasos y permisos sin goce de haberes conforme al reglamento interno.", "TERCERA.- (MONTO).")
    _par(d, "Las demás cláusulas del contrato principal que no se opongan a la presente adenda mantienen plena vigencia y son de cumplimiento obligatorio.",
         "CUARTA.- (VIGENCIA DE LAS DEMÁS CLÁUSULAS).")
    _par(d, "Las partes declaran su conformidad con el contenido de la presente adenda y firman en {{CIUDAD}}, a {{FECHA_SUSCRIPCION}}.", "QUINTA.- (CONFORMIDAD).")
    _firmas(d, ["{{MAE_NOMBRE}}", "{{MAE_CARGO}}", "EL CONTRATANTE"], ["{{NOMBRE_COMPLETO}}", "C.I. {{CI}}", "EL CONTRATADO(A)"])
    return _bytes(d)


def _bytes(d) -> bytes:
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


MODELOS_BASE = [  # nombre, tipo, modalidad, adenda_nro, descripción, constructor
    ("Contrato principal (modelo base)", "PRINCIPAL", "TODAS", 0, "Contrato de personal eventual o consultor individual de línea (el texto se adapta por modalidad)", principal),
    ("Adenda de ampliación de plazo N° 1 (modelo base)", "ADENDA", "TODAS", 1, "Primera adenda por tiempo: ampliación del plazo del contrato principal", lambda: adenda(True)),
    ("Adenda de ampliación de plazo N° 2 y siguientes (modelo base)", "ADENDA", "TODAS", 2, "Segunda adenda y posteriores: cita las adendas anteriores", lambda: adenda(False)),
]
