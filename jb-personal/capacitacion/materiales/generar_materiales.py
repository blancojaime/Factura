"""Genera las fichas (1 página por video) y los cuestionarios de la capacitación de JB-Personal.
Uso: python3 generar_materiales.py [DIR_SALIDA]
Las fichas se arman a partir de los guiones (../guiones/*.json). Datos ficticios únicamente."""
import json, glob, re, sys, pathlib
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_BREAK

AQUI = pathlib.Path(__file__).parent
SAL = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "salida"
SAL.mkdir(parents=True, exist_ok=True)
MARRON = RGBColor(0x8B, 0x3A, 0x10)
MODULOS = {"A": "Primeros pasos", "B": "Personal, unidades y feriados", "C": "Asistencia, permisos y multas",
           "D": "Planillas, cierre y reportes", "E": "Memorándums, contratos y archivo", "F": "Seguridad y soporte"}
PERFIL = {1: "Todos", 2: "Todos", 3: "Administrador, RRHH", 4: "Administrador, RRHH", 5: "Administrador, RRHH", 6: "Administrador, RRHH",
          7: "RRHH, operador de asistencia", 8: "RRHH, operador, jefes de unidad", 9: "RRHH, operador", 10: "RRHH, operador",
          11: "RRHH, operador", 12: "RRHH, jefes de unidad", 13: "RRHH, jefes de unidad, consulta", 14: "RRHH",
          15: "RRHH, Jurídica", 16: "RRHH, Jurídica", 17: "Jurídica, RRHH", 18: "Jurídica, RRHH", 19: "Jurídica",
          20: "Archivo, RRHH", 21: "Archivo, RRHH", 22: "Administrador", 23: "Administrador, auditoría", 24: "Todos"}
PRACTICA = {
 "A": "Ingrese con su usuario, recorra cada opción del menú y cierre la sesión. Anote qué opciones puede ver con su rol.",
 "B": "En la copia de práctica, registre una persona nueva, cárguele una unidad y revise que aparezca en la lista de Personal.",
 "C": "Con los datos de práctica, revise la asistencia de una persona con faltas y registre un permiso o una multa de ejemplo.",
 "D": "Procese el periodo de práctica, descargue una planilla en PDF y en Excel y compare con la pantalla de liquidación.",
 "E": "Cree un documento de práctica (memorándum, instructivo, contrato o carga de documento) y verifique su estado y su código.",
 "F": "Cree un respaldo de práctica, verifique su integridad y busque su registro en la auditoría."}

def frases(t):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]

def base(doc):
    s = doc.sections[0]; s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(1.6)
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)

def titulo(doc, txt, n=16):
    p = doc.add_paragraph(); r = p.add_run(txt); r.bold = True; r.font.size = Pt(n); r.font.color.rgb = MARRON
    return p

def sub(doc, txt):
    p = doc.add_paragraph(); r = p.add_run(txt); r.bold = True; r.font.size = Pt(11.5); r.font.color.rgb = MARRON
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)

def fichas():
    doc = Document(); base(doc)
    guiones = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(str(AQUI / "../guiones/[0-9]*.json")))]
    for k, g in enumerate(guiones):
        n = g["id"]; pasos = g["pasos"]
        titulo(doc, f"Video {n} de 24 · {g['titulo']}")
        p = doc.add_paragraph(f"Módulo {g['modulo']} · {MODULOS[g['modulo']]}    |    Perfiles: {PERFIL[n]}"); p.runs[0].italic = True
        sub(doc, "Objetivo")
        doc.add_paragraph(" ".join(frases(pasos[0]["texto"])[:2]))
        sub(doc, "Qué se ve en el video")
        for ps in pasos[1:-1][:9]:
            fr = [x for x in frases(ps["texto"]) if len(x) >= 45 and not re.match(r"(Veamos|Observe|Pasemos|Ahora)", x)]
            doc.add_paragraph((fr or frases(ps["texto"]))[0], style="List Bullet")
        sub(doc, "Recuerde")
        for fr in frases(pasos[-1]["texto"])[:2]:
            if "Gracias" not in fr and "siguiente video" not in fr: doc.add_paragraph(fr, style="List Bullet")
        sub(doc, "Práctica sugerida (con datos de práctica, nunca con datos reales)")
        doc.add_paragraph(PRACTICA[g["modulo"]])
        sub(doc, "Verificación")
        doc.add_paragraph("☐ Vi el video completo     ☐ Hice la práctica     ☐ Resolví mis dudas con el facilitador")
        if g.get("siguiente"): 
            p = doc.add_paragraph("Siguiente video: " + g["siguiente"]); p.runs[0].italic = True
        if k < len(guiones) - 1: doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    doc.save(SAL / "Fichas_capacitacion_JB-Personal.docx")

Q = {
 "B": ("Videos 4 a 6: unidades, feriados y personal", [
  ("¿Qué ocurre si un feriado no está cargado en el calendario?", ["El sistema lo ignora y no cambia nada", "Cuenta como día laboral y a quien no asista le registra falta", "Bloquea el periodo", "Pide una autorización"], 1),
  ("Cuando una persona cambia de unidad, ¿qué se hace?", ["Se crea una persona nueva", "Se edita su ficha", "Se reinicia el sistema", "Nada: se actualiza sola"], 1),
  ("Antes de importar personal desde Excel conviene…", ["Usar cualquier archivo", "Descargar la plantilla oficial desde Personal", "Borrar el personal actual", "Cerrar el periodo"], 1),
  ("Si una fila del archivo tiene un error, el sistema…", ["La rechaza en silencio", "Muestra un informe con el número de fila y el motivo", "Detiene todo el sistema", "La corrige solo"], 1),
  ("Al importar dos veces el mismo archivo, ¿se duplican las personas?", ["Sí, siempre", "No: las existentes se actualizan y las nuevas se crean", "Solo si cambia el nombre", "Depende del rol"], 1)]),
 "C": ("Videos 7 a 11: marcaciones, asistencia, permisos y multas", [
  ("Una persona trabajó pero olvidó marcar. ¿Cómo se regulariza?", ["Se edita la marcación del reloj", "Se registra un permiso o justificación con respaldo", "Se borra la falta sin dejar rastro", "No se puede"], 1),
  ("¿Qué permiso NO genera descuento en la planilla?", ["Permiso particular sin goce de haber", "Licencia médica con respaldo", "Ambos generan descuento", "Ninguno"], 1),
  ("¿Cuántos días justificados al mes tiene el consultor en línea?", ["Ninguno", "Uno", "Cinco", "Todos los feriados"], 1),
  ("Una multa debe registrarse siempre con…", ["Respaldo documental, por ejemplo el cite del memorándum", "La clave del Administrador", "Una captura de pantalla", "Nada, es opcional"], 0),
  ("Si una multa se registró por error…", ["Se borra de la base de datos", "Se anula con un motivo y se vuelve a procesar el periodo", "Queda para siempre", "Se compensa el mes siguiente"], 1)]),
 "D": ("Videos 12 a 14: cierre de periodo y reportes", [
  ("Antes de cerrar un periodo se debe verificar que…", ["Estén importadas las marcaciones, registrados los permisos y las multas", "El reloj esté apagado", "No haya usuarios conectados", "Exista un respaldo del año anterior"], 0),
  ("Si algo cambió después de procesar el periodo, ¿qué hacer antes de descargar reportes?", ["Nada", "Volver a procesar", "Reiniciar la computadora", "Cambiar de usuario"], 1),
  ("Para corregir datos de un periodo ya cerrado se necesita…", ["Que lo reabra el Administrador, dejando el motivo", "Crear otro usuario", "Borrar el periodo", "No se puede nunca"], 0),
  ("¿Para qué sirve el reporte en Excel?", ["Solo para imprimir", "Para analizar, filtrar y combinar datos", "Para respaldar el sistema", "Para activar la licencia"], 1),
  ("El informe en Word se caracteriza porque…", ["No se puede abrir", "Es editable antes de remitirlo a la autoridad", "Solo lo ve el Administrador", "Se borra al cerrar"], 1)]),
 "E": ("Videos 15 a 21: memorándums, contratos y archivo", [
  ("Un memorándum ya emitido tiene un error. ¿Qué se hace?", ["Se edita el texto", "Se anula con motivo y se emite uno nuevo", "Se borra el número", "Se imprime tal cual"], 1),
  ("¿Cuántos contratos modificatorios (adendas) permite el sistema por contrato?", ["Uno", "Dos", "Cinco", "Sin límite"], 1),
  ("Al pulsar «Guardar borrador» en un documento…", ["Se consume un número de cite", "Se conserva el trabajo sin asignar numeración", "Se emite el documento", "Se anula"], 1),
  ("La fecha de fin y el monto total del contrato se calculan con…", ["Meses comerciales de 30 días", "Días calendario exactos", "Años de 365 días", "Lo que escriba el usuario sin control"], 0),
  ("Si un documento requerido no corresponde a una persona, se marca como…", ["Faltante", "Vencido", "No aplica", "Entregado"], 2)]),
}

def cuestionarios():
    doc = Document(); base(doc); clave = []
    titulo(doc, "Cuestionarios de autoevaluación · JB-Personal", 18)
    doc.add_paragraph("Marque la alternativa correcta. Cada cuestionario tiene 5 preguntas; apruebe con 4 aciertos. Las respuestas están al final.")
    for mod, (tit, preg) in Q.items():
        sub(doc, f"Cuestionario del módulo {mod} · {tit}")
        r = []
        for i, (p, ops, ok) in enumerate(preg, 1):
            doc.add_paragraph(f"{i}. {p}").runs[0].bold = True
            for j, o in enumerate(ops): doc.add_paragraph(f"    {'abcd'[j]}) {o}")
            r.append(f"{i}-{'abcd'[ok]}")
        clave.append(f"Módulo {mod}: " + "   ".join(r))
        doc.add_paragraph("Nombre: ______________________   Fecha: __________   Aciertos: ___ / 5")
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    titulo(doc, "Clave de respuestas (solo para el facilitador)", 14)
    for c in clave: doc.add_paragraph(c)
    doc.save(SAL / "Cuestionarios_capacitacion_JB-Personal.docx")

fichas(); cuestionarios(); print("Listo en", SAL)
