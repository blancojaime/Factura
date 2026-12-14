"""Genera docs/Manual_Implantacion_y_Pruebas.docx y .pdf (PDF vía LibreOffice).
Uso: python scripts/generar_manual.py   (requiere docs/img/*.png: scripts/capturas.py)"""
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
IMG = DOCS / "img"
VERSION = "1.0.0"
AZUL = RGBColor(0x1F, 0x3A, 0x5F)

d = Document()
sec = d.sections[0]
sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)  # carta
for a in ("left_margin", "right_margin"):
    setattr(sec, a, Cm(2.2))
sec.top_margin = sec.bottom_margin = Cm(2.2)
st = d.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for n, sz in (("Heading 1", 17), ("Heading 2", 13.5), ("Heading 3", 11.5)):
    h = d.styles[n]
    h.font.name = "Calibri"
    h.font.size = Pt(sz)
    h.font.bold = True
    h.font.color.rgb = AZUL
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")


def sombrear(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), color)
    tcPr.append(sh)


def P(texto="", negrita=False, cursiva=False, align=None, size=None, color=None, estilo=None):
    p = d.add_paragraph(style=estilo)
    if texto:
        r = p.add_run(texto)
        r.bold, r.italic = negrita, cursiva
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(5)
    return p


def H(t, n=1):
    return d.add_heading(t, n)


def LI(items, num=False):
    for t in items:
        p = d.add_paragraph(style="List Number" if num else "List Bullet")
        if isinstance(t, tuple):
            r = p.add_run(t[0])
            r.bold = True
            p.add_run(t[1])
        else:
            p.add_run(t)
        p.paragraph_format.space_after = Pt(2)


def CODE(texto):
    for linea in texto.strip("\n").split("\n"):
        p = d.add_paragraph()
        r = p.add_run(linea or " ")
        r.font.name = "Consolas"
        r.font.size = Pt(9)
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.space_after = Pt(0)
        pPr = p._p.get_or_add_pPr()
        sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear")
        sh.set(qn("w:fill"), "EEF1F5")
        pPr.append(sh)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def NOTA(texto, titulo="Nota", color="FFF4D6"):
    t = d.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    c = t.cell(0, 0)
    sombrear(c, color)
    c.paragraphs[0].add_run(titulo + ": ").bold = True
    c.paragraphs[0].add_run(texto)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def T(cabecera, filas, anchos=None, tam=9):
    t = d.add_table(rows=1, cols=len(cabecera))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(cabecera):
        c = t.rows[0].cells[i]
        sombrear(c, "1F3A5F")
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(tam)
        r.font.color.rgb = RGBColor(255, 255, 255)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for f in filas:
        cs = t.add_row().cells
        for i, v in enumerate(f):
            cs[i].text = ""
            r = cs[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(tam)
            if str(v) in ("APROBADO", "Aprobado"):
                r.font.color.rgb = RGBColor(0x0B, 0x6B, 0x2E)
                r.bold = True
    if anchos:
        for row in t.rows:
            for i, w in enumerate(anchos):
                row.cells[i].width = Cm(w)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def FIG(nombre, pie, ancho=16.5):
    ruta = IMG / f"{nombre}.png"
    if not ruta.exists():
        return
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(ruta), width=Cm(ancho))
    p.paragraph_format.keep_with_next = True
    c = P(pie, cursiva=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9)
    c.paragraph_format.space_after = Pt(8)


def SALTO():
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def campo(par, instr):
    r = par.add_run()
    for tipo, txt in (("begin", None), (None, instr), ("end", None)):
        if tipo:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tipo)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        r._r.append(e)


# pie de página y encabezado
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run(f"Evaluador ANPE {VERSION} — Manual de Implantación y Pruebas — Página ").font.size = Pt(8.5)
campo(fp, "PAGE")
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("Documento de uso institucional · Contrataciones Estatales (D.S. 0181 – NB-SABS)")
hr.font.size = Pt(8.5)
hr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

# ───────── PORTADA ─────────
for _ in range(5):
    P()
P("EVALUADOR ANPE", True, align=WD_ALIGN_PARAGRAPH.CENTER, size=34, color=AZUL)
P("Evaluación, calificación y recomendación de propuestas\nen procesos de Contratación ANPE", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
P()
P("MANUAL DE IMPLANTACIÓN Y PRUEBAS", True, align=WD_ALIGN_PARAGRAPH.CENTER, size=24, color=AZUL)
P("Instalación directa en Windows · Puesta en marcha · Plan y registro de pruebas · Aceptación", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
for _ in range(6):
    P()
T(["Dato", "Detalle"], [
    ("Producto", f"Evaluador ANPE, versión {VERSION} (instalador EvaluadorANPE-Setup-{VERSION}.exe)"),
    ("Plataforma", "Windows 10 / 11, 64 bits. Instalación por usuario, sin necesidad de administrador (salvo el runtime de Visual C++ si faltara)."),
    ("Marco normativo", "D.S. N° 0181 – NB-SABS y Documentos Base de Contratación (DBC) modelo ANPE (9 modelos)."),
    ("Fecha de emisión", date.today().strftime("%d/%m/%Y")),
    ("Estado del documento", "Versión 1.0 — para implantación piloto"),
], [4, 12.5])
SALTO()

# ───────── CONTROL ─────────
H("Control del documento")
T(["Versión", "Fecha", "Descripción"], [(VERSION, date.today().strftime("%d/%m/%Y"), "Emisión inicial: instalación, implantación y pruebas.")], [2.5, 3, 11])
T(["Rol", "Nombre / Cargo", "Firma", "Fecha"], [("Elaboró", "", "", ""), ("Revisó (Informática / Seguridad)", "", "", ""), ("Aprobó (Autoridad / Responsable)", "", "", "")], [5, 6, 3, 2.5])

H("Contenido", 2)
for i, t in enumerate(["Introducción y alcance", "Requisitos", "Contenido del paquete y verificación de integridad", "Instalación directa en Windows (paso a paso)",
                       "Primer arranque y configuración inicial", "Plan de implantación en la entidad", "Operación y mantenimiento", "Plan de pruebas",
                       "Pruebas automatizadas — resultados", "Pruebas de instalación (IN)", "Pruebas funcionales y de aceptación (CP) con datos de ejemplo",
                       "Pruebas de seguridad (SG)", "Verificación manual de cálculo", "Solución de problemas", "Anexos"], 1):
    P(f"{i}. {t}", size=10.5).paragraph_format.space_after = Pt(1)
SALTO()

# ───────── 1 ─────────
H("1. Introducción y alcance")
P("Evaluador ANPE es una aplicación de escritorio para Windows que automatiza la evaluación, calificación y recomendación de propuestas en procesos de "
  "Contratación Aplicando Normas de Procedimiento Específicas (ANPE) en SICOES/RUPE, conforme al D.S. N° 0181 (NB-SABS). Cubre los nueve modelos de DBC ANPE: "
  "Bienes, Obras, Servicios Generales, Consultoría de Empresas, Consultoría Individual, Supervisión Técnica, Medicamentos, Seguros e Inmuebles.")
P("Este manual cubre tres objetivos:")
LI([("Implantar: ", "instalar la aplicación de forma directa con un único instalador y dejarla operativa."),
    ("Probar: ", "verificar que la instalación y el comportamiento funcional, de seguridad y de cálculo son correctos, con evidencia registrada."),
    ("Aceptar: ", "formalizar la conformidad mediante el acta del Anexo A.")])
H("1.1 Funcionamiento general", 2)
P("El usuario avanza por cinco pasos: (1) datos del proceso y actividades previas; (2) carga de propuestas en PDF y formulario V-1 de apertura; (3) evaluación preliminar "
  "(documentación legal y administrativa); (4) evaluación económica y técnica; (5) recomendación de ADJUDICACIÓN o DECLARATORIA DESIERTA (Art. 27). Finalmente genera el "
  "Informe de Evaluación (.docx) y el Libro de cálculo (.xlsx). Todo se almacena en una base de datos local cifrada (AES-256-GCM) y las acciones quedan en una bitácora encadenada por hash.")
H("1.2 Alcance y límites", 2)
LI(["La aplicación propone resultados, la decisión final corresponde a la Comisión de Calificación / Responsable de Evaluación; los cruces automáticos EE.TT. ↔ propuesta son sugerencias con evidencia.",
    "La validez de firmas digitales (PAdES) no se verifica localmente: la aplicación las detecta y remite a validar.firmadigital.bo.",
    "Esta versión funciona en un solo equipo por base de datos (no hay servidor ni concurrencia multiusuario en red)."])
NOTA("Los parámetros normativos marcados como «provisionales» en la matriz de reglas (docs/MATRIZ_REGLAS.md; Anexo C) deben ser confirmados por la entidad contra su DBC vigente antes del uso en procesos reales.", "Importante")

# ───────── 2 ─────────
H("2. Requisitos")
T(["Componente", "Mínimo", "Recomendado"], [
    ("Sistema operativo", "Windows 10 (64 bits) versión 1809+", "Windows 11 (64 bits)"),
    ("Procesador / RAM", "2 núcleos / 4 GB", "4 núcleos / 8 GB"),
    ("Disco libre", "1,5 GB (instalación ≈ 600 MB + datos)", "5 GB (con OCR y respaldos)"),
    ("Pantalla", "1366 × 768", "1920 × 1080"),
    ("Permisos", "Usuario estándar (instala por usuario). Administrador solo si falta el runtime de Visual C++ 2015-2022", "—"),
    ("Red", "No requerida para operar. Opcional para consultar la validación de firmas digitales en línea", "—"),
    ("OCR (PDF escaneados)", "Complemento OCR incluido en el paquete (Tesseract 5 + español), instalación aparte de ≈ 35 MB", "Instalarlo antes de la primera carga de propuestas"),
    ("Opcional: Office", "Microsoft Word / Excel (o LibreOffice) para abrir Informe y Libro", "Office 2016+"),
], [4, 7, 5.5])
NOTA("El instalador ya incluye todo lo necesario (Python 3.12 privado, dependencias y runtime de Visual C++): no requiere conexión a Internet ni instalar Python por separado.", "Sin dependencias previas", "E3F3E6")

# ───────── 3 ─────────
H("3. Contenido del paquete y verificación de integridad")
T(["Archivo", "Descripción"], [
    (f"EvaluadorANPE-Setup-{VERSION}.exe", "Instalador directo (autocontenido, ≈ 70 MB): aplicación, Python 3.12 embebido, dependencias y VC++ Redistributable."),
    (f"EvaluadorANPE-OCR-Setup-{VERSION}.exe", "Complemento OCR (Tesseract 5.3 + idioma español, ≈ 35 MB). Necesario para leer PDF escaneados; se instala dentro de la carpeta de la aplicación, sin administrador."),
    ("SHA256.txt", "Suma de verificación SHA-256 del instalador."),
    ("Manual_Implantacion_y_Pruebas.pdf / .docx", "Este documento (también instalado en el menú Inicio)."),
    ("ejemplos\\Bienes_CPTC\\", "DBC y tres propuestas PDF de ejemplo para las pruebas de aceptación (también copiados al instalar)."),
], [6, 10.5])
H("3.1 Verificar la integridad antes de instalar", 2)
P("Abra PowerShell en la carpeta del instalador y compare el valor mostrado con el de SHA256.txt:")
CODE(f"Get-FileHash .\\EvaluadorANPE-Setup-{VERSION}.exe -Algorithm SHA256")
P("Si los valores no coinciden, no instale: solicite un nuevo paquete a Informática.")
NOTA("El instalador no está firmado digitalmente con certificado de editor (Authenticode). Windows SmartScreen o el antivirus pueden mostrar una advertencia; ver 4.2. La verificación del SHA-256 es el control de integridad previsto.", "Advertencia")

# ───────── 4 ─────────
H("4. Instalación directa en Windows (paso a paso)")
H("4.1 Instalación interactiva", 2)
LI(["Copie el instalador a una carpeta local (por ejemplo, Descargas) y verifique el SHA-256 (3.1).",
    "Haga doble clic en EvaluadorANPE-Setup-%s.exe. Si Windows pregunta «¿Desea permitir que esta aplicación…?», acepte." % VERSION,
    "Pantalla de bienvenida → Siguiente. Lea la licencia y aviso legal (incluye la advertencia sobre la clave de la base de datos) → Acepto.",
    "Mantenga la carpeta de destino propuesta (%LOCALAPPDATA%\\Programs\\EvaluadorANPE) → Instalar.",
    "El instalador copia los archivos, instala (si falta) el runtime de Visual C++ —puede solicitar permiso de administrador—, copia un Python 3.12 embebido y privado dentro de la carpeta de la aplicación (no se instala Python en Windows, no altera el Python del sistema, el registro ni el PATH, y no choca con otras versiones de Python) y ejecuta un autodiagnóstico.",
    "Al final debe mostrarse «Autodiagnóstico OK». Marque «Iniciar Evaluador ANPE» → Finalizar."], num=True)
P("Se crean accesos directos en el Escritorio y en el menú Inicio (Evaluador ANPE, Manual de implantación y pruebas, Desinstalar; en el Escritorio, el acceso a la aplicación). La duración habitual es de 2 a 5 minutos.")
H("4.1.1 Complemento OCR (PDF escaneados)", 2)
P("Las propuestas escaneadas (imágenes) no contienen texto: sin OCR la aplicación avisa «no se pudo aplicar OCR» y no puede leer ni cruzar su contenido. Para habilitarlo, ejecute EvaluadorANPE-OCR-Setup-%s.exe DESPUÉS de instalar Evaluador ANPE: detecta la carpeta de la aplicación y copia allí Tesseract 5 con idioma español. No necesita administrador ni Internet. Reinicie la aplicación y vuelva a cargar los PDF escaneados. La lectura con OCR es mucho más lenta (varios segundos por página)." % VERSION)
H("4.2 Advertencias de Windows", 2)
T(["Mensaje", "Causa", "Acción"], [
    ("«Windows protegió su PC» (SmartScreen)", "Instalador sin firma de editor reconocida", "Verifique el SHA-256; luego «Más información» → «Ejecutar de todas formas»."),
    ("El antivirus pone el archivo en cuarentena", "Instaladores autoextraíbles sin reputación", "Solicite a Informática una excepción para la ruta del instalador."),
    ("Solicitud de administrador (UAC) durante la instalación", "Instalación del runtime Visual C++ (solo si falta)", "Aceptar con credenciales del soporte técnico."),
], [5, 5.5, 6])
H("4.3 Instalación silenciosa (despliegue masivo)", 2)
CODE(f""".\\EvaluadorANPE-Setup-{VERSION}.exe /S
.\\EvaluadorANPE-Setup-{VERSION}.exe /S /D=D:\\Aplicaciones\\EvaluadorANPE""")
P("/S instala sin interfaz; /D= define la carpeta (debe ser el último parámetro y sin comillas). El código de salida 0 indica instalación correcta.")
H("4.4 Qué se instala y dónde", 2)
T(["Elemento", "Ubicación"], [
    ("Aplicación y Python privado", "%LOCALAPPDATA%\\Programs\\EvaluadorANPE\\ (app\\, python\\)"),
    ("Registro de desinstalación", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\EvaluadorANPE"),
    ("Registro de eventos técnicos", "%APPDATA%\\EvaluadorANPE\\evaluador.log"),
    ("Bases de datos de procesos (.anpedb)", "Carpeta elegida por el usuario al crear la base (se recomienda Documentos\\EvaluadorANPE)"),
    ("Informes generados (.docx / .xlsx)", "Carpeta elegida en el paso «Informes»"),
], [6, 10.5])
H("4.5 Desinstalación y actualización", 2)
LI([("Desinstalar: ", "Configuración → Aplicaciones, o menú Inicio → Evaluador ANPE → Desinstalar. Se eliminan programa y accesos directos; "),
    ("las bases de datos (.anpedb) y los informes NO se borran ", "porque son expediente del proceso."),
    ("Actualizar: ", "ejecute el instalador de la versión nueva sobre la anterior; conserva las bases de datos. Haga antes un respaldo (7.2).")])

# ───────── 5 ─────────
H("5. Primer arranque y configuración inicial")
P("Al iniciar por primera vez no existe base de datos. La pantalla de ingreso permite «Crear nueva base de datos…» (archivo .anpedb) y definir:")
LI([("Contraseña de la base de datos: ", "cifra todo el contenido (AES-256-GCM, clave derivada con scrypt). Mínimo 10 caracteres (la aplicación lo exige)."),
    ("Usuario Administrador inicial: ", "nombre, contraseña (PBKDF2-SHA256, 600 000 iteraciones)."),
    ("Ubicación del archivo: ", "carpeta con respaldo periódico (7.2).")])
NOTA("La contraseña de la base de datos NO es recuperable: no existe llave maestra ni restablecimiento. Si se pierde, el expediente es inaccesible. Registre la clave en el sobre/medio de custodia institucional.", "Crítico", "FBE4E4")
NOTA("El Administrador solo gestiona usuarios y auditoría; NO registra procesos. Al crear la base, deje marcada la opción «Crear también un usuario Responsable de Evaluación» e ingrese con ese usuario para trabajar. En bases ya existentes, use Administración → Usuarios y roles → «+ Nuevo usuario» (rol Responsable de Evaluación) o el botón «Crear usuario Responsable…».", "Para comenzar a evaluar", "E3F3E6")
FIG("login", "Figura 1. Ingreso a la aplicación (usuario y contraseña).", 8)
H("5.1 Crear usuarios y roles", 2)
P("Menú Administración → Usuarios y roles… (solo Administrador). Roles con separación de funciones:")
T(["Rol", "Puede", "No puede"], [
    ("ADMIN", "Crear/desactivar usuarios, consultar la bitácora, respaldar la base.", "Crear, editar ni evaluar procesos (solo consulta)."),
    ("RESPONSABLE", "Crear procesos, cargar propuestas, evaluar, decidir (recomendación, reapertura con justificación) y generar informes.", "Administrar usuarios ni consultar la bitácora global."),
    ("COMISION", "Editar y evaluar; informe en borrador.", "Decidir/cerrar el proceso ni emitir el informe final."),
], [3, 7.5, 6])
FIG("usuarios", "Figura 2. Gestión de usuarios (rol Administrador).", 13)
P("Seguridad de acceso: bloqueo tras 5 intentos fallidos durante 10 minutos; todas las acciones se registran en la bitácora con encadenamiento de hash (Administración → Bitácora de auditoría; el Responsable ve su propia actividad).")
FIG("bitacora", "Figura 3. Bitácora de auditoría con verificación de la cadena de hash.", 13)

# ───────── 6 ─────────
H("6. Plan de implantación en la entidad")
T(["Fase", "Actividades", "Responsable", "Producto"], [
    ("0. Preparación", "Designar Responsable de Implantación; definir equipos; revisar requisitos (cap. 2); confirmar parámetros normativos (Anexo C).", "Máxima autoridad / Informática", "Acta de designación"),
    ("1. Instalación", "Verificar SHA-256; instalar; ejecutar pruebas IN-01 a IN-08.", "Informática", "Registro de pruebas IN"),
    ("2. Configuración", "Crear base; usuarios y roles; política de respaldos y custodia de claves.", "Administrador", "Base inicial + política"),
    ("3. Capacitación", "Taller de 4 h: flujo de 5 pasos, caso de ejemplo (cap. 11), informes.", "Responsable de Evaluación", "Lista de asistencia"),
    ("4. Piloto", "Evaluar un proceso real en paralelo con el método manual; comparar resultados (cap. 13).", "Comisión", "Informe de piloto"),
    ("5. Aceptación", "Ejecutar pruebas de aceptación (cap. 11); firmar acta (Anexo A).", "Autoridad / Usuario clave", "Acta de aceptación"),
    ("6. Producción", "Uso en procesos; respaldos; soporte.", "Todas las unidades", "Operación"),
], [2.6, 7, 3.6, 3.3], 8.5)
H("6.1 Lista de verificación previa a producción", 2)
for t in ("Instalación verificada con SHA-256 y autodiagnóstico OK",
          "Parámetros normativos confirmados contra el DBC vigente (márgenes de preferencia, umbral técnico, subsanación)",
          "Usuarios creados con rol correcto; contraseñas entregadas de forma individual",
          "Contraseña de base de datos custodiada y respaldo probado (restauración exitosa)",
          "Pruebas CP-01 a CP-12 aprobadas y acta firmada",
          "Personal capacitado; canal de soporte definido"):
    p = d.add_paragraph()
    p.add_run("☐  " + t)
    p.paragraph_format.space_after = Pt(2)

# ───────── 7 ─────────
H("7. Operación y mantenimiento")
H("7.1 Flujo de uso recomendado", 2)
LI(["Crear el proceso (botón «+ Nuevo proceso»): modelo DBC, método de selección, forma de adjudicación, precio referencial; o cargar el DBC en PDF para autocompletar.",
    "Registrar actividades previas (inspección, consultas, reunión de aclaración, enmiendas).",
    "Cargar propuestas (carpeta con una subcarpeta por proponente) y completar V-1.",
    "Evaluar preliminar, económica y técnica; revisar sugerencias del cruce automático.",
    "Calcular recomendación y generar Informe (.docx) y Libro (.xlsx) en el paso «Informes»."], num=True)
FIG("nuevo_proceso", "Figura 4. Diálogo de nuevo proceso: las listas se adaptan al modelo de DBC.", 11)
H("7.1.1 Cómo cargar las propuestas (carpetas con muchos PDF)", 2)
P("Estructura recomendada: una carpeta raíz que CONTIENE una subcarpeta por proponente; dentro de cada una pueden existir tantas subcarpetas y PDF como se desee (se leen todas, a cualquier profundidad):")
CODE("""PROPUESTAS\\
  PROPONENTE 1 EMPRESA UNO\\
     1.FormularioA-1.pdf
     2. Formulario A-4 respaldos GERENTE\\ ...pdf
  PROPONENTE 2 EMPRESA DOS\\ ...""")
LI([("Carga masiva (carpeta)…: ", "elija la carpeta raíz (la que contiene las carpetas de los proponentes, NO una carpeta de proponente). La aplicación muestra cuántos proponentes, PDF y MB detectó y pide confirmación; luego crea un proponente por subcarpeta."),
    ("Cargar carpeta del proponente…: ", "agregue o seleccione un proponente y elija SU carpeta: se cargan todos sus PDF y subcarpetas en ese proponente."),
    ("Cargar propuesta(s) PDF…: ", "elija uno o varios PDF sueltos para el proponente seleccionado."),
    ("Rutas largas: ", "las rutas de más de 260 caracteres (carpetas muy anidadas) se leen correctamente; aun así, se recomienda copiar el expediente a una ruta corta (por ejemplo C:\\\\Evaluacion\\\\) para facilitar el trabajo."),
    ("Archivos defectuosos o no PDF: ", "un PDF dañado, protegido o ilegible NO detiene la carga: se informa al final y se sigue con los demás. Imágenes (JPG/PNG) y otros archivos no se analizan: revíselos manualmente."),
    ("Tiempo y tamaño: ", "unos 200 MB por proponente pueden tardar varios minutos (más si hay OCR). El avance se muestra por archivo y puede cancelarse; lo ya cargado se conserva. Los PDF escaneados requieren Tesseract para extraer texto."),
    ("Formularios por nombre de archivo: ", "si el nombre del archivo identifica un formulario (p. ej. «FormularioA-5 Supervisor») y el contenido no pudo leerse, el V-1 lo marca como presentado con la observación «detectado por nombre de archivo»: la Comisión debe verificarlo.")])
H("7.2 Respaldo y restauración", 2)
LI(["Al abrir una base se crea automáticamente una copia .bak junto al archivo.",
    "Respaldo desde la aplicación: Archivo → Respaldo de la base… (copia cifrada, requiere la misma clave). Alternativa manual: con la aplicación cerrada, copie el archivo .anpedb (y .bak) a un medio externo o carpeta de red protegida. Frecuencia mínima: diaria en períodos de evaluación.",
    "Restauración: copie el respaldo a la ubicación deseada y ábralo con su contraseña. Probar la restauración forma parte de la aceptación (IN-07)."])
H("7.3 Cierre del proceso", 2)
P("Al generar los informes el proceso queda cerrado (solo lectura) y se registra en la bitácora. Para reabrirlo debe hacerlo el Responsable con justificación, que queda auditada.")
H("7.4 Diagnóstico", 2)
LI(["Ejecute  python.exe app\\main.py --selftest  desde la carpeta instalada: escribe autodiagnostico.txt con el resultado.",
    "Registro técnico: %APPDATA%\\EvaluadorANPE\\evaluador.log (adjuntar al reportar un incidente; no contiene contraseñas).",
    "Para el OCR use el complemento EvaluadorANPE-OCR-Setup (4.1.1) y reinicie la aplicación."])

# ───────── 8 ─────────
H("8. Plan de pruebas")
H("8.1 Objetivos y estrategia", 2)
T(["Nivel", "Alcance", "Método", "Capítulo"], [
    ("Unitarias / reglas", "Motor de reglas, números, literales, catálogo de 9 modelos", "Automatizado (pytest)", "9"),
    ("Integración", "BD cifrada, roles, flujo completo, reportes Word/Excel con recálculo en LibreOffice", "Automatizado", "9"),
    ("Interfaz", "Recorrido completo con PyQt6 en modo offscreen", "Automatizado", "9"),
    ("Instalación", "Instalación, arranque, desinstalación, silencioso, actualización", "Manual en Windows", "10"),
    ("Funcional / aceptación", "Proceso de ejemplo de punta a punta con resultado esperado conocido", "Manual guiada", "11"),
    ("Seguridad", "Cifrado, claves, bloqueo, roles, bitácora", "Manual + automatizado", "12"),
    ("Cálculo", "Verificación independiente a mano de puntajes", "Manual", "13"),
], [3.3, 7, 4, 2.2], 8.5)
H("8.2 Entorno de pruebas", 2)
LI(["Equipo de pruebas: Windows 10/11 64 bits limpio (máquina virtual o equipo real) con usuario estándar sin derechos de administrador.",
    "Datos: carpeta ejemplos\\Bienes_CPTC (DBC y 3 propuestas PDF, ver cap. 11).",
    "Evidencia: capturas de pantalla, archivos generados y registro de pruebas con fecha, versión y ejecutor."])
H("8.3 Criterios", 2)
T(["Criterio", "Condición"], [
    ("Entrada", "Paquete íntegro (SHA-256 correcto); equipo conforme al capítulo 2; manual disponible."),
    ("Salida / aceptación", "100 % de pruebas críticas aprobadas; ningún defecto crítico/alto abierto; los defectos medios/bajos con plan acordado."),
    ("Defecto crítico", "Pérdida de datos, resultado de evaluación erróneo o fallo de seguridad."),
    ("Defecto alto", "Función principal inutilizable sin alternativa."),
], [3.5, 13])
H("8.4 Honestidad sobre el alcance verificado", 2)
NOTA("Las 37 pruebas automatizadas del capítulo 9 se ejecutaron en el entorno de desarrollo (Linux, Python 3.13, interfaz en modo offscreen). El instalador de Windows se compiló con NSIS pero su ejecución sobre Windows real corresponde a las pruebas IN y CP de los capítulos 10 y 11, que deben ejecutarse y registrarse en el equipo de destino. Las columnas «Resultado» de esos capítulos se dejan en blanco por ese motivo.", "Aclaración", "E8F0FB")

# ───────── 9 ─────────
H("9. Pruebas automatizadas — resultados")
P("Comando de ejecución (desarrollo): pytest -q. Resultados reales de la última ejecución, tomados del reporte JUnit docs/resultados_pruebas_junit.xml:")
xml = DOCS / "resultados_pruebas_junit.xml"
filas = []
resumen = {}
DESC = {
    "test_engine": "Motor de reglas", "test_pdf": "Extracción PDF", "test_integracion": "Integración", "test_ui": "Interfaz"}
for tc in ET.parse(xml).getroot().iter("testcase"):
    mod = tc.get("classname").split(".")[-1]
    ok = not any(c.tag in ("failure", "error") for c in tc)
    resumen.setdefault(mod, [0, 0])
    resumen[mod][0 if ok else 1] += 1
    filas.append((DESC.get(mod, mod), tc.get("name").replace("test_", "").replace("_", " "), "APROBADO" if ok else "FALLÓ"))
T(["Módulo", "Total", "Aprobadas", "Falladas"], [(DESC.get(m, m), a + b, a, b) for m, (a, b) in resumen.items()] +
  [("TOTAL", sum(a + b for a, b in resumen.values()), sum(a for a, _ in resumen.values()), sum(b for _, b in resumen.values()))], [6, 3, 3.5, 3.5])
T(["Módulo", "Caso de prueba", "Resultado"], filas, [3.5, 10.5, 2.5], 8)

# ───────── 10 ─────────
H("10. Pruebas de instalación (IN)")
P("Ejecutar en un equipo Windows limpio. Marque el resultado (Aprobado / Falló) y anote observaciones.")
IN = [
    ("IN-01", "Integridad", "Calcular SHA-256 del instalador", "Coincide con SHA256.txt"),
    ("IN-02", "Instalación interactiva (usuario estándar)", "Ejecutar el Setup y seguir 4.1", "Termina sin errores; muestra «Autodiagnóstico OK»"),
    ("IN-03", "Accesos directos", "Revisar Escritorio y menú Inicio", "Existen Evaluador ANPE, Manual y Desinstalar; el del Manual abre el PDF"),
    ("IN-04", "Primer arranque", "Abrir la aplicación desde el acceso directo", "Aparece la pantalla de crear/abrir base; sin errores"),
    ("IN-05", "Python privado", "Ejecutar «python --version» en la carpeta instalada; comprobar el PATH del sistema", "Python 3.12.x en la carpeta de la aplicación; PATH del sistema sin cambios"),
    ("IN-06", "Instalación silenciosa", "Ejecutar el Setup con /S y /D=", "Código de salida 0; aplicación instalada en la carpeta indicada"),
    ("IN-07", "Respaldo/restauración", "Crear base, copiar .anpedb, borrar original, restaurar y abrir", "Se abre con la misma contraseña; datos intactos"),
    ("IN-08", "Actualización sobre la instalada", "Reinstalar el mismo instalador sobre la instalación", "Conserva .anpedb; abre y muestra los procesos"),
    ("IN-09", "Desinstalación", "Desinstalar desde Configuración → Aplicaciones", "Se eliminan programa y accesos; las .anpedb se conservan"),
    ("IN-11", "Complemento OCR", "Instalar el complemento OCR y cargar un PDF escaneado", "Aparece «se aplicó OCR» en las advertencias del proponente; sin el aviso «no se pudo aplicar OCR»"),
    ("IN-10", "Sin conexión", "Desconectar la red e instalar/operar", "Funciona sin Internet"),
]
T(["ID", "Prueba", "Procedimiento", "Resultado esperado", "Resultado"], [f + ("",) for f in IN], [1.5, 3.3, 4.6, 5, 2.1], 8)

# ───────── 11 ─────────
H("11. Pruebas funcionales y de aceptación (CP) con datos de ejemplo")
P("Se provee un caso completo en ejemplos\\Bienes_CPTC (Bienes, método CPTC: Calidad, Propuesta Técnica y Costo; precio referencial Bs 150 000,00; forma de adjudicación por el total):")
T(["Proponente", "Precio ofertado", "Situación prevista"], [
    ("TECNOLOGÍA ANDINA S.R.L.", "Bs 140 000,00", "Cumple todas las especificaciones; puntaje esperado 100,00"),
    ("COMPUTEC LTDA.", "Bs 130 000,00", "RAM 8 GB < 16 GB exigidos: NO CUMPLE → descalifica"),
    ("GLOBAL TECH S.A.", "Bs 160 000,00", "Excede el precio referencial → descalifica"),
], [5, 3.5, 8])
P("Resultado esperado: ADJUDICACIÓN a TECNOLOGÍA ANDINA S.R.L. por Bs 140 000,00, plazo 30 días calendario.", negrita=True)
CP = [
    ("CP-01", "Crear usuario Responsable y entrar", "Admin crea «cmamani» rol RESPONSABLE; ingresar con él", "Acceso correcto; menú de procesos visible"),
    ("CP-02", "Nuevo proceso", "«+ Nuevo proceso»: modelo Bienes, método CPTC, total, precio referencial 150000", "Proceso creado; encabezado con datos"),
    ("CP-03", "Carga del DBC", "Paso 1: cargar DBC_Bienes_ejemplo.pdf y aplicar", "Se autocompletan datos y requisitos técnicos (4 + C-2)"),
    ("CP-04", "Actividades previas", "Registrar inspección, consultas, reunión y enmiendas", "Actividades guardadas con fechas y observaciones"),
    ("CP-05", "Carga masiva de propuestas", "Paso 2: «Carga masiva (carpeta)…» y elegir ejemplos\\Bienes_CPTC\\propuestas; confirmar", "3 proponentes detectados con sus montos"),
    ("CP-06", "Apertura V-1", "Para cada proponente registrar formulario A-1 y firma «Escaneada»", "V-1 completo para los 3"),
    ("CP-07", "Evaluación preliminar", "Paso 3: evaluar documentos; todos cumplen", "Los 3 pasan a evaluación económica"),
    ("CP-08", "Evaluación económica", "Paso 4-A: revisar precios, errores aritméticos", "GLOBAL TECH descalificado: precio > referencial"),
    ("CP-09", "Cruce técnico automático", "Paso 4-B: «Cruce automático» y aceptar sugerencias", "COMPUTEC: requisito 1 sugerido NO CUMPLE; otros CUMPLE con evidencia"),
    ("CP-10", "Puntaje técnico", "ANDINA: registrar C-2 con puntaje máximo (20 + 15)", "Técnico = 35 + 35 = 70,00"),
    ("CP-11", "Recomendación", "Paso 5: «Calcular puntajes y recomendación»", "ANDINA 30 + 70 = 100,00; ADJUDICACIÓN Bs 140 000,00"),
    ("CP-12", "Informes", "Paso 6: generar Informe y Libro", "Se crean .docx y .xlsx; el proceso queda cerrado; bitácora lo registra"),
    ("CP-13", "Contenido del Informe", "Abrir el .docx", "Antecedentes, cuadros de evaluación, conclusiones y recomendación coherentes con 11"),
    ("CP-14", "Libro de cálculo", "Abrir el .xlsx; cambiar un precio y recalcular", "Fórmulas vivas actualizan evaluación y resumen"),
    ("CP-15", "Rol COMISION", "Entrar con rol COMISION", "Solo puede dejar borrador; no cierra ni genera informe"),
    ("CP-16", "PDF escaneado (opcional)", "Con Tesseract instalado, cargar un PDF escaneado", "Texto extraído por OCR; baja confianza señalada"),
]
T(["ID", "Prueba", "Procedimiento", "Resultado esperado", "Resultado"], [f + ("",) for f in CP], [1.4, 3.1, 5.4, 4.6, 2], 8)
H("11.1 Evidencia esperada (capturas de referencia)", 2)
FIG("paso1", "Figura 5. Paso 1 — Proceso y actividades previas (CP-02 a CP-04).", 16)
FIG("paso2", "Figura 6. Paso 2 — Propuestas y apertura V-1 (CP-05, CP-06).", 16)
FIG("paso3", "Figura 7. Paso 3 — Evaluación preliminar (CP-07).", 16)
FIG("paso4a", "Figura 8. Paso 4-A — Evaluación económica (CP-08).", 16)
FIG("paso4b", "Figura 9. Paso 4-B — Evaluación técnica con cruce automático; COMPUTEC descalificada por RAM (CP-09, CP-10).", 16)
FIG("paso5", "Figura 10. Paso 5 — Recomendación: ADJUDICACIÓN a TECNOLOGÍA ANDINA S.R.L. por Bs 140 000,00 (CP-11).", 16)
FIG("informes", "Figura 11. Paso 6 — Generación de informes (CP-12).", 16)
H("11.2 Documentos generados", 2)
FIG("informe_word1", "Figura 12. Informe de Evaluación (.docx), página 1 (CP-13).", 11)
FIG("libro_excel1", "Figura 13. Libro de cálculo (.xlsx), hoja V-1 (CP-14).", 16)

# ───────── 12 ─────────
H("12. Pruebas de seguridad (SG)")
SG = [
    ("SG-01", "Cifrado en reposo", "Abrir el .anpedb con un editor hexadecimal / buscar texto de un nombre de proponente", "Comienza con «ANPEDB01»; no hay texto legible"),
    ("SG-02", "Clave incorrecta", "Abrir la base con una contraseña errónea", "Rechaza; no revela información"),
    ("SG-03", "Bloqueo por intentos", "5 contraseñas de usuario erróneas", "Cuenta bloqueada 10 minutos; evento en bitácora"),
    ("SG-04", "Separación de funciones", "COMISION intenta cerrar el proceso; ADMIN intenta editar", "Acciones denegadas"),
    ("SG-05", "Integridad de bitácora", "Ver bitácora (cadena válida); alterar la base con otra herramienta", "La verificación detecta la ruptura o la base no abre"),
    ("SG-06", "Sin secretos en el log", "Revisar evaluador.log tras varias sesiones", "No contiene contraseñas ni claves"),
    ("SG-07", "Permisos de instalación", "Instalar con usuario estándar", "No se escribe fuera del perfil (salvo VC++ si falta)"),
]
T(["ID", "Prueba", "Procedimiento", "Resultado esperado", "Resultado"], [f + ("",) for f in SG], [1.4, 3.1, 5.4, 4.6, 2], 8)
P("Cubierto además por pruebas automáticas: test_bd_cifrada_y_clave (SG-01/02) y test_roles_bloqueo_y_bitacora (SG-03/04/05).", cursiva=True)

# ───────── 13 ─────────
H("13. Verificación manual de cálculo")
P("Verificación independiente del caso de ejemplo (CPTC: económica 30, técnica 70 = cumplimiento 35 + condiciones adicionales 35).")
T(["Concepto", "Cálculo", "Resultado"], [
    ("Habilitadas económicamente", "ANDINA (140 000 ≤ 150 000) · COMPUTEC (130 000) · GLOBAL (160 000 > 150 000: descalifica)", "ANDINA, COMPUTEC"),
    ("Habilitadas técnicamente", "COMPUTEC no cumple RAM mínima 16 GB → descalifica", "ANDINA"),
    ("Puntaje económico ANDINA", "30 × (precio mínimo habilitado / precio propio) = 30 × (140 000 / 140 000)", "30,00"),
    ("Puntaje de cumplimiento", "Todos los requisitos CUMPLE", "35,00"),
    ("Condiciones adicionales", "C-2: garantía adicional 20 + capacitación 15 (tope 35)", "35,00"),
    ("Total", "30 + 35 + 35", "100,00"),
    ("Recomendación", "Único habilitado con mayor puntaje total", "ADJUDICACIÓN Bs 140 000,00"),
], [4.5, 8.5, 3.5])
NOTA("En un proceso real, la entidad debe repetir esta verificación con al menos un proceso del piloto, usando el DBC vigente y el método de selección que corresponda.", "Recomendación", "E3F3E6")

# ───────── 14 ─────────
H("14. Solución de problemas")
T(["Síntoma", "Causa probable", "Solución"], [
    ("El Setup no inicia / se cierra", "Archivo dañado o bloqueado por antivirus", "Verifique SHA-256; ejecute como usuario estándar; excepción en el antivirus."),
    ("«Falta VCRUNTIME140.dll» o error al importar PyQt6", "Runtime Visual C++ no instalado", "Instale vc_redist.x64 (incluido en el paquete) con permisos de administrador y reinicie."),
    ("Autodiagnóstico falló durante la instalación", "Dependencia no instalada correctamente", "Reinstale y revise el detalle del instalador (botón «Mostrar detalles»); si persiste, adjunte evaluador.log y autodiagnostico.txt a soporte."),
    ("La aplicación no abre al hacer doble clic", "Instalación incompleta", "Ejecute el autodiagnóstico (7.4); reinstale (las bases de datos se conservan)."),
    ("«Contraseña incorrecta» al abrir la base", "Clave errónea o archivo dañado", "Pruebe con el respaldo .bak o la última copia; la clave no es recuperable."),
    ("Los PDF escaneados no se leen / «no se pudo aplicar OCR»", "Complemento OCR no instalado", "Ejecute EvaluadorANPE-OCR-Setup (4.1.1); reinicie la aplicación y recargue el PDF."),
    ("«Error inesperado» con «Dónde: archivo:línea»", "Defecto o dato atípico", "Anote el texto completo del mensaje y envíe %APPDATA%\\EvaluadorANPE\\evaluador.log a soporte."),
    ("No se abre el Informe/Libro", "No hay Word/Excel", "Instale LibreOffice o Microsoft Office."),
    ("Usuario bloqueado", "5 intentos fallidos", "Esperar 10 minutos o que el Administrador lo desbloquee."),
    ("Fórmulas del Libro muestran 0 al abrir", "Excel no recalculó", "Presione F9 o habilite el cálculo automático."),
], [4.6, 4.4, 7.5], 8.5)

# ───────── Anexos ─────────
SALTO()
H("Anexo A. Acta de aceptación")
P("En la ciudad de ____________________, a los ____ días del mes de ____________ de 20____, se realizó la verificación de la instalación y de las pruebas de aceptación de Evaluador ANPE versión %s en la entidad ______________________________________." % VERSION)
T(["Verificación", "Conforme (Sí/No)", "Observaciones"], [
    ("Instalación (IN-01 a IN-10)", "", ""), ("Pruebas funcionales (CP-01 a CP-16)", "", ""),
    ("Pruebas de seguridad (SG-01 a SG-07)", "", ""), ("Capacitación del personal", "", ""),
    ("Confirmación de parámetros normativos (Anexo C)", "", ""), ("Política de respaldos y custodia de claves", "", ""),
], [7, 3.5, 6])
P("Defectos abiertos: _____________________________________________________________")
P("Dictamen:   ☐ ACEPTADO    ☐ ACEPTADO CON OBSERVACIONES    ☐ NO ACEPTADO", negrita=True)
P()
T(["Nombre y cargo", "Firma", "Fecha"], [("", "", ""), ("", "", ""), ("", "", "")], [8, 5, 3.5])

H("Anexo B. Licencias y avisos")
LI(["La interfaz usa PyQt6, publicada bajo GPLv3 o licencia comercial de Riverbank. El uso interno en la entidad no implica redistribución; si la aplicación se redistribuye a terceros, debe cumplirse la GPLv3 (entregar el código fuente) o adquirir licencia comercial de PyQt.",
    "Python (PSF License), pdfplumber/pdfminer.six (MIT), python-docx (MIT), openpyxl (MIT), cryptography (Apache-2.0/BSD), Pillow (HPND), pypdfium2 (Apache-2.0/BSD). Tesseract OCR (Apache 2.0, build de UB-Mannheim) se distribuye en el complemento OCR.",
    "El texto completo figura en el instalador (LICENCIA_Y_AVISO.txt)."])
H("Anexo C. Parámetros normativos a confirmar por la entidad")
P("Estos valores se implementaron según el DBC modelo y deben confirmarse contra el DBC vigente de cada proceso (editable en el catálogo de reglas):")
T(["Parámetro", "Valor implementado", "Estado"], [
    ("Margen de preferencia Empresa nacional en Obras", "0,95", "Verificado con el DBC"),
    ("Margen de preferencia BPM", "0,90", "Verificado con el DBC"),
    ("Margen MyPES / OECAS / APP / Producción nacional", "0,80", "PROVISIONAL – confirmar"),
    ("Umbral técnico mínimo (métodos con puntaje)", "70 de 100 puntos", "PROVISIONAL – confirmar"),
    ("Error aritmético máximo tolerado en corrección", "2 %", "Según el DBC"),
    ("Sufijos de formularios A-2a…d, B-3, A-6 y reglas de subsanación", "Según matriz de reglas", "PROVISIONAL – confirmar"),
    ("Garantía de cumplimiento exigible", "Montos > Bs 200 000; consultoría 0,5 %", "Según el DBC"),
], [7, 4.5, 5], 8.5)
H("Anexo D. Comandos útiles")
CODE(f""".\\EvaluadorANPE-Setup-{VERSION}.exe /S                         instalación silenciosa
"%LOCALAPPDATA%\\Programs\\EvaluadorANPE\\python\\pythonw.exe" "%LOCALAPPDATA%\\Programs\\EvaluadorANPE\\app\\main.py" --selftest
"%LOCALAPPDATA%\\Programs\\EvaluadorANPE\\Desinstalar.exe" /S      desinstalación silenciosa""")

# ───────── guardar y convertir ─────────
salida = DOCS / "Manual_Implantacion_y_Pruebas.docx"
d.core_properties.title = "Manual de Implantación y Pruebas — Evaluador ANPE"
d.core_properties.author = "Equipo Evaluador ANPE"
d.save(salida)
print("DOCX:", salida)
r = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(DOCS), str(salida)], capture_output=True, text=True, timeout=300)
print("PDF:", DOCS / "Manual_Implantacion_y_Pruebas.pdf", r.returncode)
