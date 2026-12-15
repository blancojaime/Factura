"""Modelos .docx incluidos con el sistema (llevan marcadores {{VARIABLE}}).

* Consultoría individual de línea, Contrato Modificatorio N° 1 y N° 2: reproducen la estructura y las cláusulas de los modelos aportados por la
  entidad (contrato principal de consultoría individual de línea y contratos modificatorios 01 y 02), con los datos variables como marcadores.
* Contrato de personal eventual: modelo BASE de ejemplo (la entidad no aportó un modelo para esta modalidad).
La Unidad Jurídica debe validar todos los textos; se pueden reemplazar en «Contratos → Modelos».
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




def _doc(pie: str | None = None):
    d = _nuevo()
    p = d.sections[0].footer.paragraphs[0]
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    if pie:
        r = p.add_run(pie)
        r.font.size, r.italic = Pt(7.5), True
    st = d.styles["Normal"]
    st.font.size = Pt(10.5)
    st.paragraph_format.space_after = Pt(6)
    return d


def _p(d, texto, indent=0.0, italic=False, centro=False, size=None, espacio=None):
    """Párrafo justificado; **texto** va en negrita; los saltos de línea se respetan."""
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if centro else WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.left_indent = Cm(indent)
    if espacio is not None:
        p.paragraph_format.space_after = Pt(espacio)
    for i, trozo in enumerate(texto.split("**")):
        if trozo:
            r = p.add_run(trozo)
            r.bold = i % 2 == 1
            r.italic = italic
            if size:
                r.font.size = Pt(size)
    return p


def _lista(d, items, indent=1.0, tipo="a"):
    for i, t in enumerate(items):
        marca = f"{chr(97 + i)})" if tipo == "a" else f"{i + 1}."
        _p(d, f"{marca}\t{t}", indent=indent, espacio=2)


def _caja(d, texto):
    t = d.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.RIGHT
    c = t.rows[0].cells[0]
    c.width = Cm(8.5)
    q = c.paragraphs[0]
    q.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = q.add_run(texto)
    r.bold, r.font.size = True, Pt(9)
    d.add_paragraph()


def _firmas2(d, izq, der, vb):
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
    q = d.add_paragraph()
    q.alignment = WD_ALIGN_PARAGRAPH.CENTER
    q.paragraph_format.space_before = Pt(16)
    q.add_run("\n_____________________________\n" + vb).font.size = Pt(9)


def cil_principal() -> bytes:
    d = _doc()
    _caja(d, "CONTRATO MODALIDAD {{MODALIDAD_CONTRATACION}} N° {{CODIGO}}")
    _titulo(d, "CONTRATO ADMINISTRATIVO PARA LA PRESTACIÓN DE SERVICIOS DE CONSULTORÍA INDIVIDUAL DE LÍNEA “{{CARGO_MAYUS}}”", 11.5)
    _titulo(d, "{{CODIGO_PROCESO}}", 11)
    _p(d, "Conste por el presente Contrato Administrativo para la prestación de servicios de consultoría, que celebran por una parte {{ENTIDAD}}, con NIT N° {{ENTIDAD_NIT}}, "
          "con domicilio en {{DIRECCION_ENTIDAD}}, representada legalmente para este contrato por {{REPRESENTANTE_CARGO}}, **{{REPRESENTANTE_NOMBRE}}**, y facultado para la "
          "suscripción del presente contrato, {{REPRESENTANTE_FACULTAD}}, que en adelante se denominará la **ENTIDAD**; y por otra parte el Sr(a). **{{NOMBRE_COMPLETO}}**, con "
          "Cédula de Identidad N° {{CI}}, con NIT N° {{NIT}} con domicilio en {{DOMICILIO}}, que en adelante se denominará el **CONSULTOR**, quienes celebran y suscriben el presente "
          "Contrato Administrativo, al tenor de las siguientes cláusulas:")
    _p(d, "**PRIMERA.- (ANTECEDENTES).** La **ENTIDAD**, en proceso realizado bajo las normas y regulaciones de contratación establecidas en el Decreto Supremo N° 0181, de 28 de junio de "
          "2009, de las Normas Básicas del Sistema de Administración de Bienes y Servicios (NB-SABS), sus modificaciones, los lineamientos del BEI y los Términos de Referencia, para la "
          "contratación de servicios de consultoría individual de línea: “{{CARGO_MAYUS}}”, en la modalidad de contratación {{MODALIDAD_CONTRATACION}}, a través de Nota con CITE: "
          "{{CITE_INVITACION}}, se invitó al Sr(a). {{NOMBRE_COMPLETO}}, a presentar su propuesta en el proceso de contratación con Código {{CODIGO_PROCESO}}, en base a lo solicitado en los "
          "Términos de Referencia.")
    _p(d, "Concluido el proceso de evaluación de propuesta, {{RPA_DESIGNACION}}, y en base al Informe de Evaluación {{INFORME_EVALUACION}} de fecha {{FECHA_INFORME_EVALUACION}}, emitido por "
          "el Responsable de Evaluación, resolvió adjudicar la contratación del servicio de consultoría individual de línea “{{CARGO_MAYUS}}”, al Sr(a). {{NOMBRE_COMPLETO}}, al cumplir su "
          "propuesta con todos los requisitos solicitados.")
    _p(d, "**SEGUNDA.- (LEGISLACIÓN APLICABLE).** El presente Contrato se celebra al amparo de las siguientes disposiciones:", espacio=2)
    _lista(d, ["Constitución Política del Estado.", "Ley N° 1178 de 20 de julio de 1990, de Administración y Control Gubernamentales.",
               "Decreto Supremo N° 181 de 28 de junio de 2009, Normas Básicas del Sistema de Administración de Bienes y Servicios – NB-SABS y sus modificaciones.",
               "Ley del Presupuesto General del Estado aprobada para la gestión y su reglamentación.", "Otras disposiciones relacionadas."])
    _p(d, "**TERCERA.- (OBJETO Y CAUSA).** El objeto y causa del presente contrato es la prestación del servicio de consultoría individual de línea “{{CARGO_MAYUS}}”, que en adelante se "
          "denominará la **CONSULTORÍA**, provisto por el **CONSULTOR** de conformidad con los Términos de Referencia y la Propuesta Adjudicada, con estricta y absoluta sujeción al presente "
          "Contrato. {{OBJETO}}")
    _p(d, "**CUARTA.- (DOCUMENTOS INTEGRANTES DEL CONTRATO).** Forman parte del presente contrato, los siguientes documentos:", espacio=2)
    _lista(d, ["Términos de Referencia.", "Certificación Presupuestaria {{CERT_PRESUPUESTARIA}}.", "Certificación POA-{{GESTION}} {{CERT_POA}}.", "Aviso de Adjudicación {{AVISO_ADJUDICACION}}.",
               "Propuesta del **CONSULTOR**.", "{{DOCUMENTOS_INTEGRANTES}}"])
    _p(d, "**QUINTA.- (OBLIGACIONES DE LAS PARTES).** Las partes contratantes se comprometen y obligan a dar cumplimiento a todas y cada una de las cláusulas del presente contrato.", espacio=2)
    _p(d, "**5.1.** Por su parte, el **CONSULTOR** se compromete a cumplir con las siguientes obligaciones:", espacio=2)
    _lista(d, ["Realizar la prestación del servicio objeto del presente contrato, de acuerdo a lo establecido en los Términos de Referencia, así como las condiciones de su propuesta.",
               "Ejecutar el trabajo estipulado en este contrato totalmente bajo su riesgo.",
               "Mantener a la **ENTIDAD** libre de daños y perjuicios respecto de todas y cualquier obligación o pérdida que se deriven de cualquier forma de la ejecución de este contrato.",
               "Ejecutar el trabajo encomendado con la mayor responsabilidad y eficiencia, cumpliendo con los planes y programas, informando sobre el avance y resultados.",
               "Preservar y custodiar los materiales, equipos y soportes, documentación activa y pasiva que les sean entregados, debiendo ser devueltos en las mismas condiciones, salvo por el deterioro de uso común.",
               "Cumplir con el horario de oficina establecido por la **ENTIDAD**, el mismo que comprende de lunes a viernes, quedando sujeto a las sanciones establecidas en el Régimen Disciplinario del Reglamento Interno de Personal vigente de la **ENTIDAD**, así como otros días y horarios que determine la **ENTIDAD** por disposiciones legales.",
               "Cumplir con los protocolos de seguridad establecidos para salvaguardar la información, equipos informáticos y otros bajo su custodia;",
               "Informar en un plazo no mayor a veinticuatro (24) horas al empleador o entidad pública cuando el equipamiento y/o software que se encuentre bajo su custodia, sufra algún daño, extravío, robo, destrucción o cualquier otro imprevisto que impida su utilización.",
               "Guardar confidencialidad respecto a la información de propiedad del empleador o entidad pública, o bien, a los datos que tenga acceso.",
               "Cumplir cada una de las tareas establecidas en los Términos de Referencia, las establecidas en las cláusulas del presente contrato, así como otras tareas asignadas por el inmediato superior o superior jerárquico que estén relacionadas a las actividades de la **ENTIDAD** contratante."], tipo="n")
    _p(d, "**5.2.** Por su parte, la **ENTIDAD** se compromete a cumplir con las siguientes obligaciones:", espacio=2)
    _lista(d, ["Apoyar al **CONSULTOR** proporcionando la información necesaria, apoyo logístico y todas las condiciones de trabajo e insumos para el desarrollo de la **CONSULTORÍA.**",
               "Dar conformidad al servicio de **CONSULTORÍA** en un plazo no mayor de cinco (5) días hábiles computables a partir de la recepción del informe.",
               "Realizar el pago de la **CONSULTORÍA** en un plazo no mayor de diez (10) días hábiles computables a partir de la emisión de conformidad en favor del **CONSULTOR**.",
               "Coordinar con el **CONSULTOR**, si este lo aceptare de forma expresa, el proceso de registro en el Seguro Voluntario con el cual la **ENTIDAD** establezca un convenio.",
               "Establecer medios de comunicación formales, para comunicar y hacer el seguimiento correspondiente a las tareas asignadas al **CONSULTOR.**",
               "Cumplir cada una de las cláusulas del presente contrato."], tipo="n")
    _p(d, "**SEXTA.- (VIGENCIA).** El contrato, entrará en vigencia desde su suscripción, por ambas partes, hasta que las mismas hayan dado cumplimiento a todas las cláusulas contenidas en el presente Contrato.")
    _p(d, "**SÉPTIMA.- (COMPROMISO POR GARANTÍA).** A la suscripción del contrato, el **CONSULTOR** se compromete al fiel cumplimiento del mismo en todas sus partes. El **CONSULTOR** no está obligado a presentar una Garantía de Cumplimiento de Contrato, ni la Entidad a realizar la retención de los pagos parciales por concepto de Garantía de Cumplimiento de Contrato; sin embargo, en caso de que el **CONSULTOR**, incurriere en algún tipo de incumplimiento contractual, se tendrá al mismo como impedido de participar en los procesos de contrataciones del Estado, en el marco del artículo 43 del Decreto Supremo N° 0181, por lo que para el efecto se procesará la Resolución de Contrato por causas atribuibles al **CONSULTOR.**")
    _p(d, "**OCTAVA.- (ANTICIPO)** En el presente contrato no se otorgará anticipo.")
    _p(d, "**NOVENA.- (PLAZO DE PRESTACIÓN DE LA CONSULTORÍA).** El **CONSULTOR** desarrollará sus actividades de forma satisfactoria, en estricto acuerdo con el alcance del servicio, la propuesta adjudicada, los Términos de Referencia y el plazo de prestación de la **CONSULTORÍA** será a partir de la firma del contrato hasta el {{FECHA_FIN}}.")
    _p(d, "**DECIMA.- (LUGAR DE PRESTACIÓN DE SERVICIOS).** El **CONSULTOR** desarrollará sus actividades en {{LUGAR_PRESTACION}}, de acuerdo a las necesidades y requerimientos de la **ENTIDAD**, pudiendo realizar viajes al interior del país de acuerdo a la planificación y los objetivos de la presente consultoría, el pago de los pasajes y viáticos serán cubiertos por la **ENTIDAD**.")
    _p(d, "**DECIMA PRIMERA.- (DEL MONTO Y FORMA DE PAGO). MONTO:** El monto total para la ejecución de la **CONSULTORÍA** es de Bs. {{MONTO_TOTAL}} ({{MONTO_TOTAL_LITERAL}}) que serán desembolsados con recursos de la Fuente de Financiamiento establecida en la Certificación Presupuestaria {{CERT_PRESUPUESTARIA}}, adjunta al proceso de contratación.")
    _p(d, "Queda establecido que el monto consignado en el presente contrato incluye todos los elementos sin excepción alguna, que sean necesarios para la realización y cumplimiento de la **CONSULTORÍA** y no se reconocerá ni procederán pagos por servicios que excedan dicho monto.")
    _p(d, "**FORMA DE PAGO:** El monto mensual que el **CONSULTOR** recibirá por concepto de honorarios profesionales, será de Bs {{MONTO_MENSUAL}} ({{MONTO_LITERAL}}), de acuerdo a los días efectivamente trabajados.")
    _p(d, "**DÉCIMA SEGUNDA.- (ESTIPULACIÓN SOBRE IMPUESTOS).** Correrá por cuenta del **CONSULTOR**, en el marco de la relación contractual, el pago de todos los impuestos vigentes en el país a la fecha de suscripción del presente contrato. En caso de que posteriormente, el Estado Plurinacional de Bolivia, implantara impuestos adicionales, disminuyera o incrementara los vigentes, mediante disposición legal expresa, el **CONSULTOR** deberá acogerse a su cumplimiento desde la fecha de vigencia de dicha normativa.")
    _p(d, "**DÉCIMA TERCERA.- (DERECHOS DE LA CONSULTORÍA).** El **CONSULTOR**, tiene derecho a plantear los reclamos que considere correctos, por cualquier omisión de la **ENTIDAD**, por falta de pago del servicio prestado, o por cualquier otro aspecto consignado en el presente Contrato.")
    _p(d, "Tales reclamos deberán ser planteados por escrito con el respaldo correspondiente, a la **CONTRAPARTE**, hasta veinte (20) días hábiles posteriores al suceso.")
    _p(d, "La **CONTRAPARTE**, dentro del lapso impostergable de cinco (5) días hábiles, tomará conocimiento, analizará el reclamo y emitirá su respuesta de forma sustentada al **CONSULTOR** aceptando o rechazando el reclamo. Dentro de este plazo, la **CONTRAPARTE** podrá solicitar las aclaraciones respectivas al **CONSULTOR**, para sustentar su decisión.")
    _p(d, "En los casos que así corresponda por la complejidad del reclamo, la **CONTRAPARTE**, podrá solicitar en el plazo de cinco (5) días adicionales, la emisión de informe a las dependencias técnica, financiera y/o legal de la **ENTIDAD**, según corresponda, a objeto de fundamentar la respuesta que se deba emitir para responder al **CONSULTOR**.")
    _p(d, "Todo proceso de respuesta a reclamos, no deberá exceder los diez (10) días hábiles, computables desde la recepción del reclamo documentado por la **CONTRAPARTE**. En caso de que no se dé respuesta dentro del plazo señalado precedentemente, se entenderá la plena aceptación de la solicitud del **CONSULTOR** considerando para el efecto el Silencio Administrativo Positivo.")
    _p(d, "La **CONTRAPARTE** y la **ENTIDAD**, no atenderán reclamos presentados fuera del plazo establecido en esta cláusula.")
    _p(d, "**DÉCIMA CUARTA.- (FACTURACIÓN).** Para que se efectúe el pago, el **CONSULTOR** deberá presentar los descargos impositivos correspondientes, o la respectiva factura oficial por el monto del pago a favor de la **ENTIDAD**, caso contrario la **ENTIDAD** deberá retener los montos de obligaciones tributarias pendientes, para su posterior pago al Servicio de Impuestos Nacionales.")
    _p(d, "**DÉCIMA QUINTA.- (MODIFICACIONES AL CONTRATO).** La modificación al contrato podrá realizarse hasta un máximo de dos (2) veces, no debiendo exceder el plazo de cada modificación al establecido en el presente contrato, de acuerdo con lo establecido en el Artículo 89 del Decreto Supremo N° 0181.")
    _p(d, "**DÉCIMA SEXTA.- (CESIÓN).** El **CONSULTOR** no podrá transferir parcial ni totalmente las obligaciones contraídas en el presente Contrato, siendo de su entera responsabilidad la ejecución y cumplimiento de las obligaciones establecidas en el mismo.")
    _p(d, "**DÉCIMA SEPTIMA.- (CONFIDENCIALIDAD).** Los materiales producidos por el **CONSULTOR**, así como la información a la que este tuviere acceso, durante o después de la ejecución del presente contrato tendrá carácter confidencial, quedando expresamente prohibida su divulgación a terceros, excepto a la Entidad, a menos que cuente con un pronunciamiento escrito por parte de la **ENTIDAD** en sentido contrario. Asimismo, el consultor reconoce que la **ENTIDAD** es el único propietario de los productos y documentos producidos por el **CONSULTOR**, producto del presente Contrato.")
    _p(d, "**DÉCIMA OCTAVA.- (EXONERACIÓN A LA ENTIDAD DE RESPONSABILIDADES POR DAÑO A TERCEROS).** El **CONSULTOR** se obliga a tomar todas las previsiones que pudiesen surgir por daño a terceros, se exonera de estas obligaciones a la **ENTIDAD**.")
    _p(d, "**DÉCIMA NOVENA.- (TERMINACIÓN DEL CONTRATO).** Se dará por terminado el vínculo contractual por una de las siguientes modalidades de acuerdo al contrato y términos de referencia:", espacio=3)
    _p(d, "**1. Por Cumplimiento de Contrato:** Tanto la **ENTIDAD** como el **CONSULTOR** darán por terminado el presente Contrato, una vez que ambas partes hayan dado cumplimiento a todas y cada una de las cláusulas contenidas en el mismo, lo cual se hará constar por escrito.", indent=0.5)
    _p(d, "**2. Por Resolución del contrato:**", indent=0.5, espacio=2)
    _p(d, "**2.1 A requerimiento de la ENTIDAD, por causales atribuibles al CONSULTOR:**", indent=1.0, espacio=2)
    _lista(d, ["Por incumplimiento en la realización de la **CONSULTORÍA** en el plazo establecido.", "Por incumplimiento del **CONSULTOR** a los Términos de Referencia o al presente contrato.", "Por suspensión en la provisión de la **CONSULTORÍA** sin justificación."], indent=1.8)
    _p(d, "**2.2 A requerimiento del CONSULTOR, por causales atribuibles a la ENTIDAD:**", indent=1.0, espacio=2)
    _lista(d, ["Si apartándose de los términos del Contrato, la **ENTIDAD** pretende efectuar modificaciones a los Términos de Referencia.",
               "Por incumplimiento injustificado en los pagos contra entregas parciales, por más de noventa (90) días calendario computados a partir de la fecha de entrega del producto o Informe establecido en los Términos de Referencia.",
               "Por instrucciones injustificadas emanadas por la **ENTIDAD** para la suspensión de la **CONSULTORIA** por más de treinta (30) días calendario."], indent=1.8)
    _p(d, "Reglas aplicables a la Resolución: Para procesar la Resolución del Contrato por cualquiera de las causales señaladas, la **ENTIDAD** o el **CONSULTOR** darán aviso escrito mediante carta, a la otra parte, con la resolución del Contrato, estableciendo claramente la causal que se aduce. Sólo en caso que la resolución no sea originada por negligencia del **CONSULTOR**, éste tendrá derecho a una evaluación de los gastos proporcionales que demanden los compromisos adquiridos por el **CONSULTOR** para la prestación de la **CONSULTORÍA**, contra la presentación de documentos probatorios y certificados.", indent=0.5)
    _p(d, "**3. Por acuerdo entre partes:** Precederá cuando ambas partes otorguen su consentimiento con el objetivo de terminar con la Relación contractual, bajo las siguientes condiciones: a) Que las partes manifiesten de manera expresa su voluntad de dar por terminada la relación contractual por mutuo acuerdo; b) Que no exista causa de resolución imputable a las partes contantes; c) Que la terminación de la relación contractual no afecte el interés público o que la continuidad de la misma sea innecesaria o inconveniente.", indent=0.5)
    _p(d, "Procedimiento de Resolución por acuerdo de partes. Considerando la naturaleza de las prestaciones del contrato que implica la realización de prestaciones continuas, periódicas o sujetas a cronograma, su terminación sólo afectará a las prestaciones futuras, debiendo considerarse cumplidas las prestaciones ya realizadas por ambas partes. Cuando se efectúe la resolución por mutuo acuerdo, ambas partes deberán suscribir un documento de Resolución de Contrato, el cual deberá contener la siguiente información: partes suscribientes, antecedentes, condiciones para la Resolución de Contrato por acuerdo mutuo, alcances de la Resolución, inexistencia de obligación y conformidad de las partes. Realizada la Resolución del contrato se procederá a efectuar la liquidación de saldos deudores y acreedores de ambas partes, efectuándose los pagos a que hubiere lugar, conforme la evaluación del grado de cumplimiento de los términos de referencia. Asimismo, no procederá la publicación del CONSULTOR en el SICOES como impedido de participar en procesos de contratación.", indent=0.5)
    _p(d, "**4. Por causas de fuerza mayor o caso fortuito que afecten a la ENTIDAD o al CONSULTOR:** Considerando la naturaleza de las prestaciones del contrato que implica la realización de prestaciones continuas, periódicas o sujetas a cronograma, su terminación sólo afectará a las prestaciones futuras, debiendo considerarse cumplidas las prestaciones ya realizadas por ambas partes.", indent=0.5)
    _p(d, "Si en cualquier momento, antes de la terminación de la prestación del servicio objeto del Contrato, el **CONSULTOR**, se encontrase con situaciones no atribuibles a su voluntad, por causas de fuerza mayor, caso fortuito u otras causas debidamente justificadas, que imposibilite la prestación del servicio, comunicará por escrito su intención de resolver el contrato, justificando la causa. La **ENTIDAD**, previa evaluación y aceptación de la solicitud, mediante carta dirigida al **CONSULTOR**, suspenderá la ejecución del servicio y resolverá el Contrato. A la entrega de dicha comunicación oficial de resolución, el **CONSULTOR** suspenderá la ejecución del servicio de acuerdo a las instrucciones escritas que al efecto emita la **ENTIDAD**.", indent=0.5)
    _p(d, "Asimismo, si la **ENTIDAD** se encontrase con situaciones no atribuibles a su voluntad, por causas de fuerza mayor, caso fortuito o considera que la continuidad de la relación contractual va en contra los intereses del Estado, comunicará por escrito la suspensión de la ejecución del servicio y resolverá el CONTRATO. Una vez efectivizada la Resolución del contrato, las partes procederán a realizar la liquidación del contrato donde establecerán los saldos en favor o en contra para su respectivo pago y/o cobro, según corresponda.", indent=0.5)
    _p(d, "**VIGESIMA.- (APORTES AL SISTEMA INTEGRAL DE PENSIONES).** La **ENTIDAD** en su condición de Agente de Información velará por el cumplimiento a la Ley N° 065 de 10 de diciembre de 2010 y el Decreto Supremo N° 778 de 26 de enero de 2011, debiendo el **CONSULTOR** realizar los aportes al Sistema Integral de Pensiones - SIP y presentar una fotocopia del formulario de aportes para el cobro de su haber mensual.")
    _p(d, "**VIGESIMA PRIMERA.- (GASTOS DE PASAJES, VIÁTICOS Y OTROS).** En caso de que el **CONSULTOR** deba trasladarse al interior del país, para la prestación del servicio objeto del presente Contrato, la **ENTIDAD** proporcionará los pasajes y viáticos de acuerdo a la escala vigente en la institución, siempre que los mismos hayan sido autorizados de forma expresa. Los desembolsos se harán conforme a la solicitud aprobada por la autoridad administrativa competente, y acorde al Programa Operativo Anual aprobado para la Gestión.")
    _p(d, "**VIGESIMA SEGUNDA.- (PERMISO ESPECIAL).** Durante la vigencia del contrato el **CONSULTOR** mensualmente gozará de un permiso de un (1) día hábil, previa autorización de su inmediato superior, con conocimiento de Recursos Humanos, el permiso deberá ser sujeto de compensación con horas de trabajo en igual proporción al tiempo otorgado. Asimismo, se le podrá otorgar permisos especiales, previa autorización de su inmediato superior con descuento en el monto del contrato.")
    _p(d, "**VIGÉSIMA TERCERA.- (SOLUCIÓN DE CONTROVERSIAS).** En caso surgir dudas sobre los derechos y obligaciones de las partes durante la ejecución del presente contrato, las partes acudirán a los términos y condiciones del contrato, Términos de Referencia, propuesta adjudicada, sometidas a la Jurisdicción Coactiva Fiscal.")
    _p(d, "**VIGÉSIMA CUARTA.- (CONSENTIMIENTO).** En señal de conformidad y para su fiel y estricto cumplimiento, firmamos el presente Contrato en cuatro ejemplares de un mismo tenor y validez, el {{REPRESENTANTE_NOMBRE}} en representación de la **ENTIDAD** y el Sr(a). {{NOMBRE_COMPLETO}}, como **CONSULTOR** contratado.")
    _p(d, "{{CIUDAD}}, {{FECHA_SUSCRIPCION}}", espacio=2)
    _firmas2(d, ["{{REPRESENTANTE_NOMBRE}}", "{{REPRESENTANTE_CARGO}}", "{{ENTIDAD}}"], ["{{NOMBRE_COMPLETO}}", "C.I. {{CI}}", "CONSULTOR"], "Vo.Bo. ASESORÍA JURÍDICA")
    return _bytes(d)


def modificatorio(primero: bool) -> bytes:
    d = _doc()
    _titulo(d, "CONTRATO MODIFICATORIO N°{{NRO_ADENDA_2D}}", 11.5)
    _titulo(d, "AL CONTRATO ADMINISTRATIVO N° {{CODIGO_CONTRATO}} PARA LA PRESTACIÓN DE SERVICIOS DE CONSULTORÍA INDIVIDUAL DE LÍNEA “{{CARGO_MAYUS}}”", 11)
    _titulo(d, "{{CODIGO_PROCESO_PRINCIPAL}}", 10.5)
    _p(d, "**CLÁUSULA PRIMERA.- (PARTES)** Las partes del presente Contrato Modificatorio son:", espacio=3)
    _p(d, "**1.** **{{ENTIDAD}}**, representada legalmente para este contrato modificatorio por {{REPRESENTANTE_CARGO}} {{REPRESENTANTE_NOMBRE}} y facultado para la suscripción del presente documento, {{REPRESENTANTE_FACULTAD}}, que en adelante se denominará la **ENTIDAD**.", indent=0.5)
    _p(d, "**2.** El(la) Sr(a). **{{NOMBRE_COMPLETO}}**, con Cédula de Identidad N° {{CI}}, mayor de edad, hábil por ley, con domicilio declarado en {{DOMICILIO}}, que en adelante se denominará el **CONSULTOR**.", indent=0.5)
    if primero:
        antec = ("**CLÁUSULA SEGUNDA.- (ANTECEDENTES)** En fecha {{FECHA_CONTRATO_PRINCIPAL_CORTA}} se suscribe el Contrato N° {{CODIGO_CONTRATO}}, Contrato Administrativo para la Prestación de "
                 "Servicios de Consultoría Individual de Línea “{{CARGO_MAYUS}}” con el(la) Sr(a). {{NOMBRE_COMPLETO}}, con un plazo desde su suscripción hasta el {{FECHA_FIN_PRINCIPAL_CORTA}}.")
    else:
        antec = ("**CLÁUSULA SEGUNDA.- (ANTECEDENTES)** En fecha {{FECHA_CONTRATO_PRINCIPAL_CORTA}} se suscribe el Contrato N° {{CODIGO_CONTRATO}}, Contrato Administrativo para la Prestación de "
                 "Servicios de Consultoría Individual de Línea “{{CARGO_MAYUS}}” con el(la) Sr(a). {{NOMBRE_COMPLETO}}, con un plazo desde su suscripción hasta el {{FECHA_FIN_PRINCIPAL_CORTA}}{{PLAZO_AMPLIADO_TEXTO}}.")
    _p(d, antec)
    ordinal = "primer" if primero else "{{ADENDA_ORDINAL}}"
    _p(d, f"En fecha {{{{FECHA_INFORME_TECNICO}}}} mediante Informe Técnico cite: {{{{INFORME_TECNICO}}}} emitida por la {{{{UNIDAD_SOLICITANTE}}}} solicita el {ordinal} Contrato Modificatorio al Contrato N° {{{{CODIGO_CONTRATO}}}} "
          "“{{CARGO_MAYUS}}”, señalando en el numeral 2 (Análisis) de dicho informe, que de acuerdo a la evaluación realizada, el consultor cumplió con sus Términos de Referencia y el Contrato de Consultoría, por lo que, es necesario "
          f"realizar la ampliación de plazo, a fin de dar continuidad a las actividades que realiza el consultor y cumplir con los objetivos de la unidad, es así que en el numeral 3 (Conclusiones y Recomendaciones) del mencionado informe concluye y recomienda la elaboración del {ordinal} Contrato Modificatorio al Contrato de Consultoría N° {{{{CODIGO_CONTRATO}}}}, adjuntando Evaluación de Desempeño {{{{EVALUACION_DESEMPENO}}}}.")
    _p(d, "En fecha {{FECHA_RESPALDO_PRESUPUESTARIO}} se emite {{RESPALDO_PRESUPUESTARIO_TIPO}} {{RESPALDO_PRESUPUESTARIO}}, mediante la cual se certifica con los recursos necesarios para la modificación del monto y forma de pago y se encuentra previsto en el Presupuesto de la entidad para la gestión {{GESTION}}, para la ampliación del plazo del Contrato N° {{CODIGO_CONTRATO}}, Consultoría Individual de Línea “{{CARGO_MAYUS}}”, asimismo en fecha {{FECHA_CERT_POA_ADENDA}} se emite la Certificación POA – {{GESTION}} {{CERT_POA_ADENDA}}, que acredita la continuidad del Servicio solicitado está inscrita acorde a lo programado en el POA de la gestión {{GESTION}}.")
    _p(d, "Asimismo el Informe Legal {{INFORME_LEGAL}} de {{FECHA_INFORME_LEGAL}} establece la viabilidad legal de la suscripción de Contrato Modificatorio al Contrato N° {{CODIGO_CONTRATO}} de {{FECHA_CONTRATO_PRINCIPAL}} modificando la Cláusula Octava y el Primer Párrafo de la Cláusula Décima, conforme la solicitud, conformidad y evaluación realizada mediante el Informe Técnico referido, en aplicación de lo previsto en la Cláusula Décima Quinta del Contrato N° {{CODIGO_CONTRATO}}, así como lo estipulado en el inciso c) del Parágrafo II del Artículo 89 del Decreto Supremo N°0181 de 28 de junio de 2009.")
    _p(d, "**CLÁUSULA TERCERA.- (OBJETO DE LA MODIFICACIÓN)** El presente Contrato Modificatorio tiene por objeto modificar la Cláusula Octava y el Primer Párrafo de la Cláusula Décima del Contrato N° {{CODIGO_CONTRATO}} de {{FECHA_CONTRATO_PRINCIPAL}}, de prestación del servicio de consultoría individual de línea “{{CARGO_MAYUS}}”.")
    _p(d, "**CLÁUSULA CUARTA.- (MODIFICACIÓN AL CONTRATO)** Las partes acuerdan modificar la Cláusula Octava y el Primer Párrafo de la Cláusula Décima del Contrato N° {{CODIGO_CONTRATO}} de {{FECHA_CONTRATO_PRINCIPAL}}, por el siguiente texto:")
    _p(d, "**OCTAVA.- (PLAZO DE PRESTACIÓN DE LA CONSULTORÍA)** El **CONSULTOR** desarrollará sus actividades de forma satisfactoria, en estricto acuerdo con el alcance del servicio, la propuesta adjudicada, los Términos de Referencia y el plazo de prestación de la **CONSULTORÍA** será a partir de la firma del contrato hasta el {{FECHA_FIN}}.", indent=1.0, italic=True)
    _p(d, "**DECIMA.- (DEL MONTO Y FORMA DE PAGO). MONTO:** El monto total para la ejecución de la **CONSULTORÍA** será desembolsado con recursos de la Fuente de Financiamiento establecida en {{RESPALDO_PRESUPUESTARIO_TIPO}} {{RESPALDO_PRESUPUESTARIO}} de {{FECHA_RESPALDO_PRESUPUESTARIO}} y la anterior Certificación Presupuestaria arrimada al proceso principal de contratación.", indent=1.0, italic=True)
    _p(d, "**CLÁUSULA QUINTA.- (VIGENCIA DEL CONTRATO PRINCIPAL).** Salvo las modificaciones contempladas en el presente Contrato Modificatorio, se declaran válidas y firmes las demás cláusulas contempladas en el Contrato N° {{CODIGO_CONTRATO}} de {{FECHA_CONTRATO_PRINCIPAL}}.")
    _p(d, "**CLÁUSULA SEXTA.- (CONFORMIDAD Y ACEPTACIÓN).** En señal de conformidad y para su fiel y estricto cumplimiento, firmamos el presente Contrato Modificatorio en cuatro ejemplares de un mismo tenor y validez, por una parte, {{REPRESENTANTE_NOMBRE}}, {{REPRESENTANTE_CARGO}}, en representación legal de la **ENTIDAD** y el(la) Sr(a). **{{NOMBRE_COMPLETO}}**, en calidad de **CONSULTOR.**")
    _p(d, "{{CIUDAD}}, {{FECHA_SUSCRIPCION}}", espacio=2)
    _firmas2(d, ["{{REPRESENTANTE_NOMBRE}}", "{{REPRESENTANTE_CARGO}}", "{{ENTIDAD}}"], ["{{NOMBRE_COMPLETO}}", "CONSULTOR", ""], "Vo.Bo. ASESORÍA JURÍDICA")
    return _bytes(d)


def eventual() -> bytes:
    """Modelo base de ejemplo para personal eventual (la entidad no aportó modelo para esta modalidad)."""
    d = _nuevo()
    pie = d.sections[0].footer.paragraphs[0]
    pie.runs[0].text = PIE + " (la entidad no aportó un modelo para personal eventual)"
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
    ("Contrato de consultoría individual de línea (modelo de la entidad)", "PRINCIPAL", "CONSULTOR_LINEA", 0,
     "Reproduce el modelo aportado: Contrato Administrativo para la prestación de servicios de consultoría individual de línea (24 cláusulas)", cil_principal),
    ("Contrato modificatorio N° 1 (modelo de la entidad)", "ADENDA", "CONSULTOR_LINEA", 1,
     "Reproduce el modelo aportado: primer contrato modificatorio (ampliación de plazo; modifica las cláusulas Octava y Décima)", lambda: modificatorio(True)),
    ("Contrato modificatorio N° 2 (modelo de la entidad)", "ADENDA", "CONSULTOR_LINEA", 2,
     "Reproduce el modelo aportado: segundo contrato modificatorio (cita el plazo ampliado por el anterior)", lambda: modificatorio(False)),
    ("Contrato principal (modelo base)", "PRINCIPAL", "EVENTUAL", 0,
     "Contrato de personal eventual: modelo base de ejemplo (la entidad no aportó modelo para esta modalidad)", eventual),
    ("Adenda de ampliación de plazo N° 1 (modelo base)", "ADENDA", "EVENTUAL", 1,
     "Personal eventual, modelo base de ejemplo: primera adenda por tiempo", lambda: adenda(True)),
    ("Adenda de ampliación de plazo N° 2 y siguientes (modelo base)", "ADENDA", "EVENTUAL", 2,
     "Personal eventual, modelo base de ejemplo: segunda adenda y posteriores (cita las anteriores)", lambda: adenda(False)),
]
RETIRADOS: list[str] = []   # nombres de modelos base de versiones anteriores que deben desactivarse
