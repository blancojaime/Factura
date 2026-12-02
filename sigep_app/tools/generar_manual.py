"""Genera docs/Manual_JB_Reportes_SIGEP.docx (y, con LibreOffice, el PDF):  python tools/generar_manual.py"""
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS, IMG = ROOT / "docs", ROOT / "docs" / "img"
AZUL = RGBColor(0x1F, 0x38, 0x64)
VERSION = "1.2.0"

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for lvl, sz in ((1, 17), (2, 13), (3, 11.5)):
    h = doc.styles[f"Heading {lvl}"]; h.font.name = "Calibri"; h.font.size = Pt(sz); h.font.color.rgb = AZUL; h.font.bold = True
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
W = 21.59 - 4.4


def shade(cell, color):
    pr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color); pr.append(s)


def field(par, instr):
    r = par.add_run()
    for t in ("begin", None, "end"):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
        else:
            i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = instr; r._r.append(i)
    r.font.size = Pt(8)


def H(t, l=1): return doc.add_heading(t, l)


def P(t, bold=False, italic=False, align=None, size=None):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align == "j": p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(5)
    return p


def B(items, style="List Bullet"):
    for t in items:
        p = doc.add_paragraph(style=style)
        if isinstance(t, tuple):
            r = p.add_run(t[0]); r.bold = True; p.add_run(t[1])
        else:
            p.add_run(t)
        p.paragraph_format.space_after = Pt(2)


def N(items):
    """Lista numerada que reinicia en 1 en cada llamada."""
    for i, t in enumerate(items, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.6); p.paragraph_format.space_after = Pt(2)
        r = p.add_run(f"{i}.  "); r.bold = True
        p.add_run(t)


def IMGF(name, cap, w=16.0):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(IMG / name), width=Cm(min(w, W)))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(cap); r.italic = True; r.font.size = Pt(8.5)


def BOX(title, text, color="FFF4CE"):
    t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = "Table Grid"
    c = t.cell(0, 0); shade(c, color)
    p = c.paragraphs[0]; r = p.add_run(title + "  "); r.bold = True
    p.add_run(text)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def T(head, rows, widths, size=9):
    t = doc.add_table(rows=1, cols=len(head)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
    tot = sum(widths); cw = [W * w / tot for w in widths]
    for j, h in enumerate(head):
        c = t.rows[0].cells[j]; c.width = Cm(cw[j]); shade(c, "1F3864")
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].width = Cm(cw[j]); r = cells[j].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if i % 2: shade(cells[j], "F2F5FA")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# ------------------------------------------------------------------ cabecera / pie
hp = sec.header.paragraphs[0]; hp.text = "JB Reportes SIGEP · Manual de implementación y prueba"; hp.runs[0].font.size = Pt(8)
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Página "); r.font.size = Pt(8); field(fp, "PAGE"); r = fp.add_run(" de "); r.font.size = Pt(8); field(fp, "NUMPAGES")

# ------------------------------------------------------------------ portada
doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture(str(ROOT / "assets" / "jb_banner.jpg"), width=Cm(W))
for _ in range(3): doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("JB Reportes SIGEP"); r.bold = True; r.font.size = Pt(30); r.font.color.rgb = AZUL
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Manual de implementación y prueba"); r.font.size = Pt(18)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("Consolidación de reportes SIGEP (Presupuesto y Tesorería) · Tablas planas · Informes de ejecución").font.size = Pt(11)
for _ in range(6): doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run(f"Versión {VERSION}\nJB · Consultor Administrativo Financiero").font.size = Pt(11)
doc.add_page_break()

H("Novedades de la versión 1.2.0")
B(["Instalador único (JB_Reportes_SIGEP_Instalador.exe): asistente estándar, registrado en Windows y con desinstalador; ya no requiere Python.",
   "Nuevo icono verde JB y diseño profesional: franja institucional, pestañas, identificación por colores de cada reporte (R1, R7, R9, R10) y tarjetas de estado.",
   "Procesamiento más rápido del Reporte 10 en PDF (≈30 % menos de tiempo) y limpieza de código.",
   "Manual actualizado con el nuevo proceso de instalación y capturas del nuevo diseño."])
doc.add_page_break()
H("Contenido")
for t in ["1. Introducción", "2. Requisitos del equipo", "3. Instalación", "4. Activación de la licencia", "5. Configuración inicial",
          "6. Prueba guiada con los archivos de ejemplo", "7. Uso con sus reportes reales del SIGEP", "8. Tablas planas (Excel)", "9. Informes ejecutivos (Word, PDF y Excel)",
          "10. Respaldo, historial y actualización", "11. Solución de problemas", "Anexo A. Glosario", "Anexo B. Reglas de cruce y control", "Anexo C. Lista de verificación de la prueba (aceptación)"]:
    P(t)
doc.add_page_break()

# ------------------------------------------------------------------ 1
H("1. Introducción")
P("JB Reportes SIGEP es una aplicación de escritorio para Windows que trabaja 100 % sin conexión. Toma los reportes que el SIGEP exporta (Excel y PDF), "
  "los limpia, los relaciona entre sí y entrega: (a) tablas planas en Excel listas para tablas dinámicas o auditoría, y (b) informes de ejecución presupuestaria y financiera "
  "en Word, PDF y Excel a una fecha de corte.", align="j")
T(["Reporte SIGEP", "Formato", "Para qué se usa"], [
    ["Reporte 1 · Ejecución Presupuestaria de Gastos", "Excel", "Presupuesto inicial, modificaciones, vigente, preventivo, compromiso, devengado y pagado por categoría programática, fuente, organismo y partida."],
    ["Reporte 7 · Estructura / Catálogo Programático", "Excel", "Nombre (descripción) de cada categoría programática; se agrega a todos los registros del Reporte 1 y del Reporte 9."],
    ["Reporte 9 · Ejecución Prev-Com-Dev-Pag (C-31)", "Excel", "Detalle de cada comprobante C-31: fuente, organismo, banco, cuenta, libreta, partida e importes."],
    ["Reporte 10 · Pago a Beneficiarios por Cuenta", "PDF (Tesorería)", "Beneficiario, CI/NIT, cuenta, fecha de pago, nro. de pago y nro. de comprobante."],
    ["Devengado por Categoría Programática (opcional)", "PDF", "El mismo Reporte 9 impreso por el SIGEP: la aplicación lo usa como testigo para verificar que la lectura del Excel es exacta."]], [4.2, 2, 8])
H("Flujo de trabajo", 2)
N(["Instalar y activar la licencia (capítulos 3 y 4).", "Registrar la entidad, sus libretas y los nombres de fuentes/organismos (capítulo 5).",
   "Cargar los reportes y la fecha de corte; validar columnas; procesar (capítulos 6 y 7).", "Exportar las tablas planas e informes (capítulos 8 y 9)."])

# ------------------------------------------------------------------ 2
H("2. Requisitos del equipo")
T(["Elemento", "Requisito"], [["Sistema operativo", "Windows 10 u 11, 64 bits"], ["Memoria", "4 GB (recomendado 8 GB; el Reporte 9 anual puede superar 30.000 filas)"],
                              ["Disco", "700 MB libres para la instalación + espacio para sus salidas"], ["Pantalla", "1280 × 768 o superior"],
                              ["Internet", "No se necesita para usar la aplicación (solo para descargarla)"], ["Otros programas", "No requiere Python ni Excel para funcionar. Para abrir los resultados: Excel, Word y un lector de PDF"]], [4, 12])

# ------------------------------------------------------------------ 3
H("3. Instalación")
P("La aplicación se entrega con un único instalador de Windows: JB_Reportes_SIGEP_Instalador.exe (unos pocos MB). Es un asistente estándar: se registra en «Aplicaciones» de Windows, "
  "crea los accesos directos y puede desinstalarse desde allí. Durante la instalación descarga el programa ya compilado (unos 150 MB) desde GitHub y verifica su integridad; "
  "por eso requiere internet solo en ese momento. No necesita instalar Python ni ningún otro programa.", align="j")
H("3.1 Descarga del instalador", 2)
N(["Abra en el navegador: github.com/blancojaime/Factura, rama «claude/laughing-hawking-alkk7l», carpeta «descargas».",
   "Pulse «JB_Reportes_SIGEP_Instalador.exe» y luego el botón de descarga (Download raw file). Enlace directo: "
   "https://github.com/blancojaime/Factura/raw/claude/laughing-hawking-alkk7l/descargas/JB_Reportes_SIGEP_Instalador.exe",
   "También puede recibirlo directamente del proveedor por correo o mensajería."])
H("3.2 Instalar", 2)
N(["Haga doble clic en JB_Reportes_SIGEP_Instalador.exe. Windows pedirá permiso de administrador: pulse «Sí». Si aparece «Windows protegió su PC», pulse «Más información» → «Ejecutar de todas formas» "
   "(el instalador no cuenta con un certificado de firma de código comercial).",
   "Pulse «Siguiente» en la bienvenida y acepte la carpeta sugerida (C:\\Program Files\\JB Reportes SIGEP) o elija otra.",
   "Marque «Crear un acceso directo en el Escritorio» si lo desea y pulse «Instalar».",
   "Espere mientras se descargan e instalan los componentes (barra de progreso con los MB descargados; de 1 a 5 minutos según su conexión).",
   "Al finalizar, deje marcada «Abrir JB Reportes SIGEP» y pulse «Finalizar». Verá el icono verde JB en el Escritorio y en el menú Inicio."])
BOX("Dónde quedan sus datos:", "la base de datos, los respaldos, el logo y la licencia se guardan en %APPDATA%\\JBReportesSIGEP. "
    "Desinstalar el programa NO borra esa carpeta, de modo que una reinstalación conserva su información.", "E8F1FF")
H("3.3 Qué se instala", 2)
B(["Programa: JBReportesSIGEP.exe con sus componentes (carpeta de instalación).", "Menú Inicio: programa, manual de usuario, carpeta de ejemplos y desinstalador.",
   "Carpeta «ejemplos»: reportes ficticios para la prueba guiada (capítulo 6).", "Carpeta «manual»: este documento en PDF."])
H("3.4 Verificar la instalación", 2)
P("Abra «JB Reportes SIGEP» desde el Escritorio: debe aparecer el diálogo de activación (capítulo 4) o la ventana principal con la franja verde y las pestañas numeradas. "
  "Para una comprobación técnica, en una ventana de comandos: ")
P('\"C:\\Program Files\\JB Reportes SIGEP\\JBReportesSIGEP.exe\" --selftest', bold=True)
P("(no muestra ventana; si termina sin mensajes de error, el motor, los generadores de Excel/Word/PDF y la base de datos funcionan).")
H("3.5 Actualizar a una nueva versión", 2)
P("Ejecute el nuevo instalador: reemplaza el programa y conserva sus datos y su licencia. No hace falta desinstalar antes.")
H("3.6 Desinstalar", 2)
P("Configuración de Windows → Aplicaciones → Aplicaciones instaladas → «JB Reportes SIGEP» → Desinstalar; o Menú Inicio → JB Reportes SIGEP → Desinstalar. "
  "Para eliminar también sus datos, borre manualmente la carpeta %APPDATA%\\JBReportesSIGEP.")
H("3.7 Problemas durante la instalación", 2)
T(["Síntoma", "Causa probable", "Solución"], [
    ["Error de descarga o «no se pudo descargar»", "Sin internet, firewall o proxy institucional", "Permita el acceso a github.com y raw.githubusercontent.com y repita; verifique la hora/fecha del equipo"],
    ["Error de verificación (SHA-256)", "Descarga corrupta o interceptada", "Repita la instalación; si persiste, use otra red"],
    ["El antivirus bloquea el instalador", "Falso positivo (instalador sin firma comercial)", "Agregue una excepción para el archivo o instale desde una cuenta con permisos"],
    ["«No se pudieron extraer los archivos»", "Windows muy antiguo (sin tar.exe) o disco lleno", "Use Windows 10 versión 1803 o superior y libere al menos 1 GB"],
    ["Quiere ver qué pasó", "—", "Ejecute en cmd: JB_Reportes_SIGEP_Instalador.exe /LOG=C:\\instalacion.log y envíe el archivo al proveedor"]], [4.6, 5, 6.6], 8.5)

# ------------------------------------------------------------------ 4
H("4. Activación de la licencia")
P("La aplicación se activa con una llave externa: una cadena que empieza con «JB1-» (o un archivo .jbkey) emitida por el proveedor para su equipo. "
  "La llave está firmada digitalmente: no puede fabricarse ni modificarse sin la clave privada del proveedor, y queda atada al equipo y, si corresponde, a una fecha de vencimiento.", align="j")
IMGF("s01_licencia.png", "Figura 1. Diálogo de activación (muestra el ID de equipo, el campo para pegar la llave y la opción de prueba).", 11)
H("4.1 Pasos", 2)
N(["Al abrir el programa por primera vez aparece «Activación de JB Reportes SIGEP» con su ID de equipo (formato XXXX-XXXX-XXXX-XXXX).",
   "Pulse «Copiar» y envíe ese ID al proveedor (correo o mensaje). El proveedor le devolverá una llave JB1-… o un archivo .jbkey.",
   "Pegue la llave en el recuadro, o pulse «Cargar archivo .jbkey…» y elíjalo.", "Pulse «Activar». El mensaje en verde confirma la entidad licenciada y la fecha de vencimiento."])
BOX("Modo de prueba:", "mientras espera su llave puede pulsar «Continuar en modo de prueba»: la aplicación funciona completa durante 15 días desde el primer uso.", "E8F6E8")
H("4.2 Consultar o cambiar la licencia", 2)
P("En la ventana principal, botón «Licencia…» (arriba a la derecha). Allí se ve el estado y puede pegar una llave nueva (renovación). El texto junto al botón muestra «Licenciada a … · vence el …».")
H("4.3 Mensajes frecuentes", 2)
T(["Mensaje", "Causa", "Qué hacer"], [
    ["Formato de llave no reconocido", "Se pegó un texto que no empieza con JB1-", "Copie la llave completa, sin el texto del correo"],
    ["La llave no es auténtica", "Llave incompleta o alterada (por ejemplo, cortada por el correo)", "Pegue de nuevo o use el archivo .jbkey adjunto"],
    ["Emitida para otro equipo", "La llave se generó con el ID de otra computadora", "Envíe al proveedor el ID que muestra ESTE equipo"],
    ["La licencia venció el …", "Terminó la vigencia", "Solicite la renovación con el mismo ID de equipo"],
    ["Se detectó que la fecha del equipo fue retrocedida", "Se cambió el reloj de Windows hacia atrás", "Corrija la fecha y hora del sistema"]], [4.5, 5.5, 6])
BOX("Cambio de computadora:", "la licencia está atada al equipo. Si cambia de computadora o reinstala Windows, envíe el nuevo ID al proveedor para recibir una llave nueva.")

# ------------------------------------------------------------------ 5
H("5. Configuración inicial")
H("5.1 Pestaña «1 · Institución»", 2)
P("Registre los datos que aparecerán en carátulas y firmas de los informes: nombre de la entidad, código SIGEP, gestión fiscal, Máxima Autoridad Ejecutiva (y su cargo), "
  "responsables de Presupuestos y de Tesorería, ciudad y logo institucional (PNG o JPG). Pulse «Guardar datos de la entidad».")
IMGF("s02_institucion.png", "Figura 2. Datos de la entidad y logo.", 14)
H("5.2 Pestaña «2 · Libretas y Cuentas»", 2)
P("Administre las cuentas corrientes fiscales y libretas: «Nueva», «Editar», «Dar de baja» (baja lógica: queda inactiva pero no se pierde el historial) e «Importar desde Excel…» "
  "(el Excel debe tener, al menos, las columnas Cuenta y Libreta; opcionales: Banco, Fuente, Organismo, Descripción). "
  "Además, al procesar el Reporte 9, las libretas que aparezcan se dan de alta automáticamente: solo debe completar su descripción.")
IMGF("s06_libretas.png", "Figura 3. Libretas detectadas automáticamente desde el Reporte 9 (ejemplo).", 14)
H("5.3 Pestaña «6 · Catálogos e Historial»", 2)
P("Escriba los nombres de las fuentes y organismos, uno por línea con el formato «código = nombre» (por ejemplo: 41 = Transferencias TGN). "
  "La aplicación no trae nombres oficiales de fábrica para no inventar denominaciones; mientras no los cargue, los informes mostrarán «Fte. 41 / Org. 113».")
IMGF("s09_catalogos.png", "Figura 4. Catálogos de fuentes y organismos, e historial de procesos.", 14)

# ------------------------------------------------------------------ 6
doc.add_page_break()
H("6. Prueba guiada con los archivos de ejemplo")
P("El instalador deja en la carpeta «ejemplos» cinco archivos ficticios (no son datos reales) preparados para recorrer todas las funciones y conocer de antemano los resultados. "
  "También puede generarlos con: python tools/generar_ejemplos.py.", align="j")
T(["Archivo", "Reporte", "Contenido"], [
    ["1_Ejecucion_Presupuestaria.xlsx", "R1", "12 partidas de 6 categorías programáticas; incluye una cabecera repetida por salto de página y una celda combinada"],
    ["7_Estructura_Programatica.xlsx", "R7", "6 categorías con su descripción"],
    ["9_Ejecucion_Prev_Com_Dev_Pag.xlsx", "R9", "56 comprobantes C-31 en estructura jerárquica; la partida 2.2.2.10 aparece truncada como 2.2.2.1 (como lo hace el SIGEP)"],
    ["10_Pago_Beneficiarios.pdf", "R10", "17 pagos: transferencias (clave C-31), planilla, pagos SIP y un pago anulado"],
    ["Devengado_por_CatProg.pdf", "Control", "El Reporte 9 impreso, para verificar la lectura"]], [5.5, 1.6, 9])
H("6.1 Escenarios incluidos", 2)
T(["Escenario", "Cantidad", "Cómo debe verse en los resultados"], [
    ["Pago por transferencia con clave C-31 completa (ej. 4.1.1.1.0.0)", "11", "Método de cruce «C31»"],
    ["Pago por planilla (comprobante 5.0)", "3", "Método de cruce «NRO_PAGO» (se vincula por el Nro. de Pago)"],
    ["Pago por cheque (está en el R9 pero no en el R10)", "2", "«PAGO SIN REGISTRO EN R10 (posible cheque u otro medio)» · Bs 6.900,00"],
    ["Devengado sin pago aún", "2", "«PENDIENTE DE PAGO» · Bs 150.000,00 y Bs 33.000,00"],
    ["Documento ELABORADO (no aprobado)", "1", "Bs 6.600,00: está en el R9 pero no en el R1; la diferencia R9–R1 queda «explicada»"],
    ["Preventivo revertido (Reversión)", "1", "Dos comprobantes (+5.000 y −5.000, secuencia 1) que se anulan entre sí"],
    ["Pagos SIP (sin imputación presupuestaria)", "2", "Solo en el R10: «R10 SIN R9 · SIP» · Bs 22.700,00"],
    ["Pago anulado en Tesorería", "1", "Solo en el R10: «Pago anulado en Tesorería»"]], [6.5, 1.6, 8])
H("6.2 Paso a paso", 2)
P("Paso 1 · Cargar los archivos y la fecha de corte", bold=True)
N(["Abra JB Reportes SIGEP (y active la licencia o continúe en modo de prueba).", "Vaya a la pestaña «3 · Carga y Procesamiento».",
   "Abra la carpeta «ejemplos» (Menú Inicio → JB Reportes SIGEP → Archivos de ejemplo), seleccione los 5 archivos y arrástrelos juntos sobre la ventana: "
   "la aplicación los clasifica sola por su contenido (también puede usar «Examinar…» en cada recuadro).",
   "Escriba la fecha de corte 30/06/2026 y verifique que la gestión sea 2026."])
IMGF("s03_carga.png", "Figura 5. Los cinco archivos cargados (marca verde ✔ en cada recuadro).", 14.5)
P("Paso 2 · Validar columnas (y qué pasa cuando el SIGEP cambia un nombre)", bold=True)
P("Pulse «1 · Validar columnas». Con los ejemplos todo se reconoce y la consola indica «todas las cabeceras se reconocieron sin cambios». "
  "Para ver la función de emparejamiento inteligente, repita la prueba usando, en lugar del Reporte 1, el archivo ejemplos\\demo_validacion\\1_Ejecucion_Presupuestaria_CABECERAS_CAMBIADAS.xlsx "
  "(tiene cabeceras renombradas a propósito). La pantalla propone lo que cambió de nombre (≈ sugerido) y marca con ✖ lo obligatorio que no pudo emparejar; usted elige la columna correcta "
  "en la lista y pulsa «Confirmar y continuar». Lo confirmado se recuerda: la próxima vez no volverá a preguntar.", align="j")
IMGF("s04_validacion.png", "Figura 6. Validación de columnas: «Modificaciones Aprob.» sugerida (91 %); «Pagado» no encontrada, hay que elegir «Pagos Acumulados».", 14.5)
P("Paso 3 · Procesar", bold=True)
P("Pulse «2 · Procesar y consolidar». En segundos se completa la barra y aparecen las tarjetas de estado y el detalle en la consola.")
IMGF("s05_procesado.png", "Figura 7. Resultado del procesamiento de los ejemplos.", 15.5)
P("Resultados esperados (compárelos con su pantalla):", bold=True)
T(["Indicador", "Valor esperado"], [
    ["R1: filas leídas / válidas / descartadas", "13 / 12 / 1 (1 cabecera repetida) · 1 rango de celdas descombinado"],
    ["R9: documentos C-31 / líneas de gasto", "56 / 56 · 278 filas de subtotales y etiquetas repetidas eliminadas"],
    ["R10: pagos extraídos", "17 · Σ total autorizado Bs 612.901,50 = Total General del PDF"],
    ["Control contra el PDF «Devengado por Cat. Prog.»", "8 de 8 controles coinciden (56 documentos)"],
    ["Partidas restauradas (2.2.2.1 → 2.2.2.10)", "2"],
    ["Presupuesto Vigente / Devengado / Pagado", "Bs 1.535.000,00 / Bs 770.301,50 / Bs 587.301,50"],
    ["% Devengado/Vigente · % Pagado/Devengado", "50,18 % · 76,24 %"],
    ["Conciliación R9–R10", "14 de 16 documentos de pago = 87,50 % (98,83 % en importe); diferencias de importe: 0"],
    ["Cruces", "11 por clave C-31 · 3 por Nro. de Pago"],
    ["R10 sin cruce", "3 (2 SIP + 1 anulado)"],
    ["C-31 pendientes de pago", "3 · Bs 189.600,00 (150.000 + 33.000 + 6.600 de un documento no aprobado)"],
    ["Diferencia Devengado R9 − R1", "Bs 6.600,00, explicada por 1 documento ELABORADO"]], [7, 9.5])
P("Paso 4 · Exportar y revisar", bold=True)
P("Siga los capítulos 8 y 9. En la «Tabla Plana Integral» filtre la columna «Estado de Conciliación» para ver cada escenario de la tabla 6.1; "
  "en el informe PDF revise las secciones 6 (SIP), 7 (saldos y pendientes), 8 (conciliación) y 9 (verificación).")

# ------------------------------------------------------------------ 7
H("7. Uso con sus reportes reales del SIGEP")
H("7.1 Qué exportar", 2)
B(["Los cinco archivos deben corresponder a la misma entidad, gestión y rango de fechas (por ejemplo, 01/01/2026 al corte).",
   "Reportes 1, 7 y 9: exporte a Excel (.xlsx/.xls) desde el SIGEP sin modificarlos; no borre filas ni cambie cabeceras (la aplicación limpia todo sola).",
   "Reporte 10: es el PDF de Tesorería «Reporte de Pago a Beneficiario por Cuenta» (transferencias electrónicas). No convierta ni escanee el PDF; use el original.",
   "PDF de control (opcional pero recomendado): «Devengado por Categoría Programática» del mismo rango que el Reporte 9."])
H("7.2 Fecha de corte", 2)
P("El Reporte 1 es un acumulado y no se puede filtrar por fecha. Si pone una fecha de corte anterior a la fecha con que exportó los reportes, la aplicación excluirá del R9 y R10 "
  "los movimientos posteriores y le avisará; para cortes pasados es preferible exportar los reportes del SIGEP a esa fecha.", align="j")
H("7.3 Lo que debe saber de los datos del SIGEP", 2)
B([("Claves truncadas: ", "el Reporte 9 trae la partida a 7 caracteres y el proyecto a 6 dígitos; la aplicación los restaura con los Reportes 1 y 7 cuando hay un único candidato y marca los ambiguos."),
   ("Documentos no aprobados: ", "el R9 lista documentos ELABORADO/VERIFICADO que el R1 no cuenta como ejecución; la diferencia se explica automáticamente."),
   ("Reporte 10 solo de transferencias: ", "los pagos por cheque aparecerán como «sin registro en R10»; es esperable."),
   ("Planillas: ", "un mismo comprobante (por ejemplo 132.0) paga a muchos beneficiarios; se vinculan por el Nro. de Pago.")])

# ------------------------------------------------------------------ 8
H("8. Tablas planas (Excel)")
P("Pestaña «4 · Tablas Planas»: elija la carpeta de salida y pulse el botón de cada tabla, o «Exportar las 3 tablas planas». "
  "Todas tienen encabezados en la fila 1, filtros activados, panel congelado, sin celdas combinadas; los códigos y partidas son texto, las fechas son fechas y los importes son números.", align="j")
IMGF("s07_planas.png", "Figura 8. Exportación de las tablas planas.", 14.5)
T(["Archivo", "Contenido principal"], [
    ["1_Tabla_Plana_Ejecucion_Presupuestaria_AAAAMMDD.xlsx", "Reporte 1 + descripción programática del Reporte 7: una fila por categoría/fuente/organismo/partida con todos los importes y saldos."],
    ["2_Tabla_Plana_Integral_Presupuesto_Tesoreria_AAAAMMDD.xlsx", "Una fila por línea del Reporte 9 + datos de Tesorería (beneficiario, CI/NIT, cuenta, fecha de pago, nro. de pago, estado) + libreta. "
     "Incluye también las filas «solo Tesorería» (SIP y anulados). Columnas clave: Origen del Registro, Estado de Conciliación, Clave C-31, Método de Cruce."],
    ["3_Tabla_Plana_Reporte10_Pagos_AAAAMMDD.xlsx", "El PDF del Reporte 10 convertido a tabla: una fila por pago, glosas en una sola celda, claves normalizadas y componentes de la clave C-31."]], [6.5, 10])
BOX("Consejo:", "en Excel los importes se muestran con el separador de su configuración regional (en Bolivia: 1.250.430,50). Para tablas dinámicas, use la Tabla 2 y filtre «Origen del Registro».", "E8F1FF")

# ------------------------------------------------------------------ 9
H("9. Informes ejecutivos (Word, PDF y Excel)")
P("Pestaña «5 · Informes»: elija la carpeta, marque los formatos y pulse «Generar informes a la fecha de corte».", align="j")
IMGF("s08_informes.png", "Figura 9. Generación de informes.", 14.5)
B([("Informe Word y PDF: ", "carátula con logo, resumen ejecutivo redactado con los porcentajes (Devengado/Vigente y Pagado/Devengado), cuadros por categoría programática, fuente/organismo y grupo de gasto, "
   "análisis de gastos SIP, saldos por ejecutar y devengados pendientes de pago, conciliación Presupuesto–Tesorería, verificación de integridad, conclusiones y firmas; con gráficos de alta resolución."),
   ("Anexos Excel: ", "hojas por categoría programática, fuente-organismo, grupo de gasto, estructura programática × partida, partida, devengados pendientes y SIP, con fórmulas vivas (SUMA, porcentajes y saldos)."),
   ("Auditoría contra el PDF de control: ", "Excel con cada control (coincide / diferencia).")])
IMGF("r01_caratula.png", "Figura 10. Carátula del informe (con el logo cargado).", 8)
IMGF("r02_resumen.png", "Figura 11. Resumen ejecutivo y cuadro global.", 10)
IMGF("r03_graficos.png", "Figura 12. Cuadro por categoría y gráfico comparativo.", 10)
P("Antes de firmar el informe: complete nombres de responsables (pestaña 1), nombres de fuentes/organismos (pestaña 6) y revise las observaciones de la sección 10; "
  "son hallazgos automáticos de los datos y requieren criterio del responsable.", align="j")

# ------------------------------------------------------------------ 10
H("10. Respaldo, historial y actualización")
B(["Cada proceso queda guardado. En «6 · Catálogos e Historial» puede cargar un proceso anterior y volver a exportar tablas e informes sin leer otra vez los archivos.",
   "Respaldo automático de la base de datos al abrir (cada 12 horas) y manual con «Respaldar BD ahora»; se conservan los últimos 15 en %APPDATA%\\JBReportesSIGEP\\respaldos.",
   "Restaurar: «Restaurar respaldo…» y elija el archivo .db; antes de restaurar se hace un respaldo del estado actual.",
   "Actualizar el programa: ejecute el nuevo instalador sobre el anterior; sus datos y su licencia se conservan."])

# ------------------------------------------------------------------ 11
H("11. Solución de problemas")
T(["Síntoma", "Causa probable", "Solución"], [
    ["Windows bloquea el instalador", "Instalador sin firma de código comercial", "«Más información» → «Ejecutar de todas formas» (ver 3.2 y 3.7)"],
    ["El antivirus bloquea o borra el .exe", "Falso positivo frecuente en programas empaquetados", "Agregue la carpeta de instalación a las excepciones del antivirus"],
    ["«Faltan columnas obligatorias»", "El SIGEP cambió el nombre de una cabecera", "En la validación, elija la columna correcta; se recordará"],
    ["El PDF del Reporte 10 da 0 registros", "PDF escaneado, protegido, o de otro reporte", "Use el PDF original exportado del SIGEP (con texto seleccionable)"],
    ["Aviso: «Σ de registros difiere del Total General del PDF»", "Filas cortadas o diseño distinto", "Revise la tabla 3; envíe el PDF al proveedor"],
    ["Muchos «R10 sin cruce: otros»", "Los reportes son de distinto rango de fechas o entidad", "Exporte R9 y R10 con el mismo rango"],
    ["Categorías con descripción «(sin descripción…)»", "Falta el Reporte 7 o está incompleto", "Cargue el Reporte 7 del mismo período"],
    ["Proyectos «ambiguos»", "El SIGEP trunca el proyecto y hay varios candidatos", "Es una limitación del reporte; se conserva el código truncado"],
    ["«La llave no es auténtica»", "Llave incompleta", "Use el archivo .jbkey"],
    ["No abre / error al iniciar", "Archivo de base de datos dañado", "Restaure un respaldo o renombre %APPDATA%\\JBReportesSIGEP\\*.db (se creará una base nueva)"]], [4.6, 5.2, 6.4], 8.5)

# ------------------------------------------------------------------ anexos
H("Anexo A. Glosario")
T(["Término", "Significado"], [
    ["C-31", "Comprobante de ejecución del gasto del SIGEP (preventivo, compromiso, devengado y pago)."],
    ["Clave C-31", "Identificador único Nº Prev.Nº Com.Nº Dev.Nº Pag.Nº Sec.Nº SIP (ej. 113.1.1.1.0.0)."],
    ["SIP", "Gasto Sin Imputación Presupuestaria: pagado por Tesorería sin preventivo/compromiso."],
    ["Cat. Prog.", "Categoría programática: programa . proyecto . actividad (ej. 000.0.001)."],
    ["Fte. / Org.", "Fuente de financiamiento y organismo financiador."],
    ["Partida / Objeto", "Clasificador por objeto del gasto (ej. 2.1.2 Energía eléctrica). El primer dígito es el grupo de gasto."],
    ["Devengado / Pagado", "Etapas de la ejecución: obligación reconocida / pago efectuado."],
    ["Saldo por devengar", "Presupuesto vigente − devengado."],
    ["Conciliación R9–R10", "Porcentaje de documentos de pago del Reporte 9 hallados en el Reporte 10 de Tesorería."]], [4, 12.5])
H("Anexo B. Reglas de cruce y control")
N(["R1 + R7: se unen por la categoría programática normalizada (se ignoran ceros y espacios); no se pierde ninguna fila del R1.",
   "R9 + R10: 1.º por clave C-31 exacta; 2.º por Nro. de Pago (R10) = «Nº de» (R9); 3.º sin cruce con su motivo (SIP, anulado u otro).",
   "Devengado pendiente = devengado − pago de cada grupo Prev-Com-Dev del Reporte 9.",
   "Controles automáticos: suma del detalle del R9 = Total del reporte; suma del R10 = Total General del PDF; R1 = R7 por categoría; R9 = PDF de control; diferencia R9−R1 explicada por documentos no aprobados."])
H("Anexo C. Lista de verificación de la prueba (aceptación)")
T(["#", "Prueba", "Resultado esperado", "OK"], [
    ["1", "Instalar con JB_Reportes_SIGEP_Instalador.exe", "Acceso en Menú Inicio y Escritorio; figura en Aplicaciones instaladas", "☐"], ["2", "Abrir la aplicación sin licencia", "Aparece el diálogo con el ID de equipo y la opción de prueba", "☐"],
    ["3", "Activar con una llave válida", "Mensaje verde con la entidad y el vencimiento", "☐"], ["4", "Pegar una llave alterada", "«La llave no es auténtica»", "☐"],
    ["5", "Guardar datos de la entidad y el logo", "Mensaje en la barra de estado", "☐"], ["6", "Soltar los 5 archivos de ejemplo", "Se clasifican solos y muestran ✔", "☐"],
    ["7", "Procesar con corte 30/06/2026", "Valores de la tabla del capítulo 6.2", "☐"], ["8", "Exportar las 3 tablas planas", "3 archivos .xlsx sin celdas combinadas, con filtros", "☐"],
    ["9", "Generar informes", "Word, PDF y anexos Excel; carátula con logo", "☐"], ["10", "Cargar el proceso desde el historial", "Se pueden reexportar los informes", "☐"],
    ["11", "Respaldar y restaurar la BD", "Archivo .db en respaldos; la restauración funciona", "☐"], ["12", "Desinstalar desde Aplicaciones y reinstalar", "No quedan archivos del programa; los datos y la licencia se conservan", "☐"]], [0.8, 6, 8, 1.2])

DOCS.mkdir(exist_ok=True)
out = DOCS / "Manual_JB_Reportes_SIGEP.docx"
doc.save(out)
print("Word:", out)
try:
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(DOCS), str(out)], check=True, capture_output=True, timeout=240)
    print("PDF :", DOCS / "Manual_JB_Reportes_SIGEP.pdf")
except Exception as e:  # noqa: BLE001
    print("PDF no generado (requiere LibreOffice o Word):", e)
