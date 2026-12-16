"""Genera docs/Manual_JB_Reportes_SIGEP.(docx|pdf):  python tools/generar_manual.py

Los valores esperados de la prueba guiada y las imágenes del informe se obtienen EJECUTANDO la aplicación con la carpeta ejemplos/,
de modo que el manual siempre coincide con lo que hace el programa."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docx_utils import IMG, Manual  # noqa: E402
from app.database.db import Database  # noqa: E402
from app.service import Servicio  # noqa: E402
from app.utils.numfmt import fmt_bo, fmt_pct  # noqa: E402

VERSION = "1.6.1"
EJ = ROOT / "ejemplos"


def preparar() -> dict:
    """Procesa los ejemplos (con todas las importaciones de configuración) y deja imágenes del informe en docs/img."""
    import pymupdf
    tmp = Path(tempfile.mkdtemp(prefix="man_"))
    db = Database(tmp / "m.db")
    db.import_catalogo_excel("catalogo_fuente", EJ / "Config_Fuentes_Ejemplo.xlsx"); db.import_catalogo_excel("catalogo_organismo", EJ / "Config_Organismos_Ejemplo.xlsx")
    db.import_programas_excel(EJ / "Config_Programas_Ejemplo.xlsx"); db.import_libretas_excel(EJ / "Config_Libretas_Ejemplo.xlsx")
    db.save_entidad(nombre="Gobierno Autónomo Municipal de Ejemplo", codigo_sigep="9999", gestion=2026, mae="Juan Pérez Mamani", cargo_mae="Alcalde Municipal",
                    resp_presupuesto="María Quispe Flores", resp_tesoreria="Pedro Mamani Condori", ciudad="La Paz", logo_path=str(ROOT / "assets" / "jb_icon.png"))
    sv = Servicio(db)
    files = {k: str(EJ / v) for k, v in {"R1": "1_Ejecucion_Presupuestaria.xlsx", "R7": "7_Estructura_Programatica.xlsx", "R9": "9_Ejecucion_Prev_Com_Dev_Pag.xlsx",
                                         "R8": "8_Reporte_Cheques.xlsx", "R10": "10_Pago_Beneficiarios.pdf", "CTRL": "Devengado_por_CatProg.pdf"}.items()}
    res = sv.procesar(files, "2026-06-30")
    out = sv.generar_informes(res, tmp / "salida", excel=False)
    pdf = pymupdf.open([p for p in out if p.suffix == ".pdf" and p.name.startswith("Informe_Ejecucion")][0])
    plp = pymupdf.open([p for p in out if p.suffix == ".pdf" and p.name.startswith("Informe_Planillas")][0])
    for nombre, clv in (("p01_resumen", ("Resumen general de las planillas",)), ("p02_mensual", ("Panorama mensual",)), ("p03_matriz", ("Líquido pagable por beneficiario y mes",)),
                        ("p04_deudas", ("Identificación de deudas", "Beneficiarios con meses sin pago"))):
        i = next((k for k, pg in enumerate(plp) if all(x in pg.get_text() for x in clv)), 0)
        plp[i].get_pixmap(dpi=75).save(str(IMG / f"{nombre}.png"))

    def pagina(*claves, apaisada=False):
        for i, pg in enumerate(pdf):
            t = pg.get_text()
            if all(c in t for c in claves) and (not apaisada or pg.rect.width > pg.rect.height):
                return i
        return 0
    for nombre, idx in (("r01_caratula", 0), ("r02_resumen", pagina("Resumen ejecutivo", "Indicador clave")), ("r03_programa", pagina("Ejecución presupuestaria por Programa", "Interpretación")),
                        ("r04_catfte", pagina("Fuente y Organismo", "Resumen por Fuente")), ("r05_partidas", pagina("Ejecución presupuestaria por Partidas")),
                        ("r06_detalle", pagina("Devengado", "Pagado", "Transf.", apaisada=True))):
        pdf[idx].get_pixmap(dpi=75).save(str(IMG / f"{nombre}.png"))
    t, c, s = res.ind.totales, res.cruce.stats, res.stats
    return dict(res=res, plan=len(plp), t=t, c=c, s=s, ncat=len(res.ind.por_cat), programas=res.ind.por_programa, libretas=res.ind.por_libreta, paginas=len(pdf), ritmo=res.ind.ritmo,
                rep=s["R9_reparacion"], explic=res.explic)


V = preparar()
t, c, s, rep = V["t"], V["c"], V["s"], V["rep"]

m = Manual("JB Reportes SIGEP · Manual de implementación y prueba")
m.portada("JB Reportes SIGEP", "Manual de implementación y prueba", VERSION)

m.H("Novedades de la versión 1.6.1")
m.B([("Formato real del SIGEP (reporte RAdpPlanillaSld): ", "el módulo de planillas salariales ahora lee con exactitud las planillas exportadas del SIGEP, con sus celdas combinadas: Planilla Nº, Tipo (Mensual / Extraordinaria), Modalidad (Personal de planta, Consultores de línea…), "
      "Estado, Fecha de elaboración y, sobre todo, el PERÍODO DE PAGO (Del / Al). De ahí se obtiene el mes, que es la última columna (por ejemplo, Octubre 2025). Los PDF del mismo reporte muestran el mes y el período, pero no es necesario cargarlos: el Excel ya trae el período."),
     ("Estructura programática por bloque: ", "cada bloque «UE · Programa · Proyecto · Actividad · Fuente · Organismo» se aplica a los funcionarios que siguen; se arma la categoría programática (130.0.001) y se agrega su denominación del Reporte 7, y la denominación de la fuente y el organismo si están importadas."),
     ("Controles automáticos: ", "las filas leídas se comparan con la fila «Totales :» del reporte y con «Total Funcionarios», y se verifica Total Ingresos − Total Descuentos = Líquido Pagable. Si algo no cuadra, aparece en «Resumen por archivo» y en «Avisos»."),
     ("Mejor tipado: ", "documento de identidad, Nº de cuenta bancaria e ítem quedan como texto (no pierden ceros ni se vuelven notación científica); fechas como fecha; nueva hoja «Resumen por planilla» (mes, Nº de planilla, tipo y modalidad)."),
     ("Versión anterior 1.6.0: ", "módulo de normalización de planillas salariales (ver abajo).")])
m.pagebreak()
m.H("Novedades de la versión 1.6.0")
m.B([("Módulo «7 · Planillas Salariales»: ", "seleccione una carpeta con varios archivos Excel de planillas de estructura similar (numeración distinta; uno o varios meses; una o varias hojas por archivo) y la aplicación los consolida en una sola tabla plana. "
      "La ÚLTIMA columna es «Mes de la planilla» (por ejemplo, Marzo 2026), tomado del período de pago, del título, de la hoja, del nombre del archivo o de una columna «Mes»."),
     ("Apertura programática con el Reporte 7: ", "si en las planillas figura la categoría programática (columna, programa/proyecto/actividad o fila de grupo), se normaliza (000.0.001) y se agrega su denominación desde el Reporte 7 y, si existen, la denominación del programa."),
     ("Tolerante a distintos formatos: ", "reconoce la cabecera (incluso de dos filas), ignora títulos, subtotales, totales y cabeceras repetidas y une las columnas por su nombre; los datos de identidad (Nº, CI, nombre, cargo, ítem) quedan en columnas fijas. Exporta el Excel con resumen por mes (fórmulas SUMIFS), resumen por archivo y avisos. También por línea de comandos: --cli --planillas-dir."),
     ("Versión anterior 1.5.0: ", "Reporte 8, hoja Planillas, Informe de Planillas y hoja Prev y Compromisos (ver abajo).")])
m.pagebreak()
m.H("Novedades de la versión 1.5.0")
m.B([("Reporte 8 · Cheques (Excel): ", "nuevo reporte con tres bloques (ACR acreedores, EGA gasto y PLA planillas). Los cheques EGA se relacionan con el gasto por la clave C-31 (Nro. Doc. Origen) y aportan Nº de cheque, Nº de recibo, "
      "fecha de entrega, fecha de conciliación y estado a la Tabla Plana Integral y a la hoja «Detalle C-31» (columna Nº Cheque). Si un C-31 tuvo un cheque anulado y reemplazado, se usa el cheque vigente. Además se genera su tabla plana (4_Tabla_Plana_Reporte8_Cheques)."),
     ("Hoja «Planillas» en los Anexos: ", "pagos del Reporte 10 de tipo planilla agrupados por Nombre o Razón Social con subtotales (SUBTOTAL) de total aprobado, retenido y líquido pagado, con el Nº de cheque del R8 cuando existe."),
     ("Informe de Planillas (Word y PDF): ", "de lo general a lo particular: resumen, panorama mensual, empleados por mes, líquido pagable por beneficiario y mes (con subtotal), estado de pago, identificación de deudas y pagos pendientes, conclusión y recomendación; cada cuadro y gráfico con su interpretación."),
     ("Hoja «Prev y Compromisos» en los Anexos: ", "preventivos y compromisos por apertura programática (categoría, descripción, fecha de registro, Nº C-31, glosa, preventivo, comprometido, saldo por devengar y saldo por pagar) con subtotales por categoría."),
     ("Planillas colectivas: ", "un C-31 de planilla que paga a varios empleados se concilia sumando sus líneas del Reporte 10 y se muestra como «VARIOS BENEFICIARIOS»."),
     ("Versiones anteriores: ", "1.4.0 (PRG/PRY/ACT, fuentes y organismos, informe de lo general a lo específico, manual de activación), 1.3.0, 1.2.0.")])
m.pagebreak()
m.H("Novedades de la versión 1.4.0")
m.B([("Reporte 1 descompuesto: ", "la categoría programática se separa en PRG (programa), PRY (proyecto) y ACT (actividad); la unión de las tres es la categoría programática."),
     ("Proyecto completo en el Reporte 9: ", "el SIGEP imprime el proyecto truncado a 6 dígitos. Con la apertura programática (R1/R7) la aplicación recupera el código completo y su denominación en la Tabla Plana Integral, "
      "por prefijo único, por fuente/partida y por coincidencia exacta de montos con el R1; lo que no puede asegurar queda marcado como ambiguo."),
     ("Fuentes y organismos financiadores: ", "importación desde Excel (código y denominación; archivos de 2 columnas o un solo Excel de 4 columnas). Sus denominaciones aparecen en tablas planas, anexos e informe."),
     ("Informe de lo general a lo específico: ", "programa → categoría programática → categoría por fuente y organismo → partidas → detalle por C-31 (apaisado), y cada cuadro con interpretación, conclusión y recomendaciones de estrategia de ejecución."),
     ("Nuevo medio de pago: ", "Nº de cheque / Nº de transferencia SIGEP en la tabla integral y el detalle."),
     ("Manual de activación: ", "documento aparte para el usuario (se instala con el programa) y manual de emisión de licencias para el proveedor, con emisor gráfico y registro de licencias."),
     ("Versiones anteriores: ", "1.3.0 (arranque corregido, libretas y programas), 1.2.0 (instalador único, diseño profesional).")])
m.pagebreak()
m.H("Contenido")
for x in ["1. Introducción", "2. Requisitos del equipo", "3. Instalación", "4. Activación de la licencia", "5. Configuración inicial", "6. Prueba guiada con los archivos de ejemplo",
          "7. Uso con sus reportes reales del SIGEP", "8. Tablas planas (Excel)", "9. Informes ejecutivos (Word, PDF y Excel) · 9.6 Normalización de planillas salariales", "10. Respaldo, historial y actualización", "11. Solución de problemas",
          "Anexo A. Glosario", "Anexo B. Reglas de cruce y control", "Anexo C. Lista de verificación de la prueba (aceptación)"]:
    m.P(x, justify=False)
m.pagebreak()

# ------------------------------------------------------------------------------------------------------------------ 1
m.H("1. Introducción")
m.P("JB Reportes SIGEP es una aplicación de escritorio para Windows que trabaja 100 % sin conexión. Toma los reportes que el SIGEP exporta (Excel y PDF), los limpia, los relaciona entre sí y entrega: "
    "(a) tablas planas en Excel listas para tablas dinámicas o auditoría y (b) informes de ejecución presupuestaria y financiera en Word, PDF y Excel a una fecha de corte.")
m.T(["Reporte SIGEP", "Formato", "Para qué se usa"], [
    ["Reporte 1 · Ejecución Presupuestaria de Gastos", "Excel", "Presupuesto inicial, modificaciones, vigente, preventivo, compromiso, devengado y pagado por categoría programática (PRG.PRY.ACT), fuente, organismo y partida."],
    ["Reporte 7 · Estructura / Catálogo Programático", "Excel", "Denominación de cada apertura programática (programa, proyecto o actividad); se agrega al Reporte 1 y al Reporte 9."],
    ["Reporte 8 · Cheques (opcional)", "Excel", "Cheques de acreedores (ACR), de gasto (EGA) y de planillas (PLA): Nº de cheque y recibo, fechas de entrega y conciliación y estado."],
    ["Reporte 9 · Ejecución Prev-Com-Dev-Pag (C-31)", "Excel", "Detalle de cada comprobante C-31: fuente, organismo, banco, cuenta, libreta, partida e importes."],
    ["Reporte 10 · Pago a Beneficiarios por Cuenta", "PDF (Tesorería)", "Beneficiario, CI/NIT, cuenta, fecha de pago, nro. de pago y nro. de comprobante."],
    ["Devengado por Categoría Programática (opcional)", "PDF", "El mismo Reporte 9 impreso: la aplicación lo usa como testigo para verificar que la lectura del Excel es exacta."]], [4.2, 2, 8])
m.H("Flujo de trabajo", 2)
m.N(["Instalar y activar la licencia (capítulos 3 y 4).", "Configurar: entidad, libretas, programas, fuentes y organismos (capítulo 5).",
     "Cargar los reportes y la fecha de corte; validar columnas; procesar (capítulos 6 y 7).", "Exportar las tablas planas e informes (capítulos 8 y 9)."])

# ------------------------------------------------------------------------------------------------------------------ 2
m.H("2. Requisitos del equipo")
m.T(["Elemento", "Requisito"], [["Sistema operativo", "Windows 10 u 11, 64 bits"], ["Memoria", "4 GB (recomendado 8 GB; el Reporte 9 anual puede superar 30.000 filas)"],
                              ["Disco", "700 MB libres para la instalación + espacio para sus salidas"], ["Pantalla", "1280 × 768 o superior"],
                              ["Internet", "Solo durante la instalación (descarga del programa). Después no se necesita."], ["Otros programas", "No requiere Python ni Excel para funcionar. Para abrir resultados: Excel, Word y un lector de PDF."]], [4, 12])

# ------------------------------------------------------------------------------------------------------------------ 3
m.H("3. Instalación")
m.P("La aplicación se entrega con un único instalador de Windows: JB_Reportes_SIGEP_Instalador.exe (unos pocos MB). Es un asistente estándar: se registra en «Aplicaciones» de Windows, "
    "crea los accesos directos y puede desinstalarse desde allí. Durante la instalación descarga el programa ya compilado (unos 150 MB) desde GitHub y verifica su integridad; "
    "por eso requiere internet solo en ese momento. No necesita instalar Python ni ningún otro programa.")
m.H("3.1 Descarga del instalador", 2)
m.N(["Abra en el navegador: github.com/blancojaime/Factura, rama «claude/laughing-hawking-alkk7l», carpeta «descargas».",
     "Pulse «JB_Reportes_SIGEP_Instalador.exe» y luego el botón de descarga. Enlace directo: https://github.com/blancojaime/Factura/raw/claude/laughing-hawking-alkk7l/descargas/JB_Reportes_SIGEP_Instalador.exe",
     "También puede recibirlo directamente del proveedor por correo o mensajería."])
m.H("3.2 Instalar", 2)
m.N(["Haga doble clic en JB_Reportes_SIGEP_Instalador.exe. Windows pedirá permiso de administrador: pulse «Sí». Si aparece «Windows protegió su PC», pulse «Más información» → «Ejecutar de todas formas» (el instalador no tiene certificado de firma de código comercial).",
     "Pulse «Siguiente» y acepte la carpeta sugerida (C:\\Program Files\\JB Reportes SIGEP) o elija otra.",
     "Marque «Crear un acceso directo en el Escritorio» si lo desea y pulse «Instalar».",
     "Espere mientras se descargan e instalan los componentes (de 1 a 5 minutos según su conexión).",
     "Al finalizar, deje marcada «Abrir JB Reportes SIGEP» y pulse «Finalizar». Verá el icono verde JB en el Escritorio y en el menú Inicio."])
m.BOX("Dónde quedan sus datos:", "la base de datos, los respaldos, el logo y la licencia se guardan en %APPDATA%\\JBReportesSIGEP. Desinstalar NO borra esa carpeta: una reinstalación conserva su información.", "E8F1FF")
m.H("3.3 Qué se instala", 2)
m.B(["Programa: JBReportesSIGEP.exe con sus componentes.", "Menú Inicio: programa, manuales (usuario y activación), carpeta de ejemplos y desinstalador.",
     "Carpeta «ejemplos»: reportes ficticios y archivos de configuración para la prueba guiada (capítulo 6).", "Carpeta «manual»: este documento y el Manual de activación (PDF y Word)."])
m.H("3.4 Actualizar, desinstalar y verificar", 2)
m.B(["Actualizar: ejecute el nuevo instalador encima; conserva sus datos y su licencia. No hace falta cerrar la aplicación: el instalador cierra cualquier copia abierta.",
     "Desinstalar: Configuración de Windows → Aplicaciones → «JB Reportes SIGEP» → Desinstalar (o Menú Inicio). Para borrar también sus datos, elimine %APPDATA%\\JBReportesSIGEP.",
     "Verificar: abra «JB Reportes SIGEP» desde el Escritorio; debe aparecer la ventana de activación (capítulo 4) o la ventana principal."])
m.H("3.5 Instalación sin conexión (si no hay internet en el equipo)", 2)
m.N(["En una computadora con internet (o desde un celular), abra github.com/blancojaime/Factura, rama «claude/laughing-hawking-alkk7l», carpeta «descargas/payload» y descargue los 4 archivos JBReportesSIGEP.zip.001, .002, .003 y .004.",
     "Copie en la MISMA carpeta (por ejemplo un pendrive) el instalador JB_Reportes_SIGEP_Instalador.exe y esos 4 archivos (también sirve una subcarpeta llamada «payload»).",
     "Ejecute el instalador desde esa carpeta: detecta los archivos, verifica su integridad (SHA-256) y NO descarga nada."])
m.H("3.6 Problemas durante la instalación", 2)
m.T(["Síntoma", "Causa probable", "Solución"], [
    ["«Error sending data: (12007) No se pudo resolver el nombre de servidor»", "La computadora no resuelve el nombre de GitHub (sin internet, DNS, firewall o proxy)", "El instalador ya reintenta con tres servidores (github.com, raw.githubusercontent.com y cdn.jsdelivr.net). Si persiste, use la instalación SIN conexión (sección 3.5)"],
    ["Error de descarga", "Sin internet, firewall o proxy institucional", "Permita github.com, raw.githubusercontent.com y cdn.jsdelivr.net y repita; verifique la fecha/hora del equipo"],
    ["Error de verificación (SHA-256)", "Descarga corrupta o interceptada", "Repita; si persiste, use otra red"],
    ["El antivirus bloquea el instalador", "Falso positivo (sin firma comercial)", "Agregue una excepción para el archivo"],
    ["«No se pudieron extraer los archivos»", "Windows muy antiguo (sin tar.exe) o disco lleno", "Use Windows 10 versión 1803 o superior y libere 1 GB"],
    ["Quiere ver el detalle", "—", "Ejecute en cmd: JB_Reportes_SIGEP_Instalador.exe /LOG=C:\\instalacion.log y envíe el archivo al proveedor"]], [4.6, 5, 6.6], 8.5)

# ------------------------------------------------------------------------------------------------------------------ 4
m.H("4. Activación de la licencia")
m.P("La aplicación se activa con una llave externa (texto «JB1-…» o archivo .jbkey) emitida por el proveedor para su equipo. Sin llave funciona 15 días en modo de prueba. "
    "El procedimiento completo, con capturas, mensajes de error y preguntas frecuentes, está en el «Manual de activación» (carpeta «manual» y menú Inicio). Resumen:")
m.N(["Abra la aplicación: aparece la ventana de activación con su ID de equipo (XXXX-XXXX-XXXX-XXXX). Pulse «Copiar» y envíelo al proveedor.",
     "Cuando reciba la llave, pegue el texto (o cargue el .jbkey) en la ventana y pulse «Activar».",
     "Debe ver «✔ Licenciada a … · vence el …». Mientras espera puede pulsar «Continuar en modo de prueba»."])
m.IMG("a03_activada.png", "Figura 1. Activación correcta de la licencia.", 10)
m.BOX("Cambio de computadora:", "la licencia está atada al equipo; si cambia de computadora o reinstala Windows y el ID cambia, solicite una llave nueva (ver Manual de activación).")

# ------------------------------------------------------------------------------------------------------------------ 5
m.H("5. Configuración inicial")
m.H("5.1 Pestaña «1 · Institución»", 2)
m.P("Registre los datos de carátulas y firmas: entidad, código SIGEP, gestión, Máxima Autoridad Ejecutiva (y cargo), responsables de Presupuestos y Tesorería, ciudad y logo (PNG o JPG). Pulse «Guardar datos de la entidad».")
m.IMG("s02_institucion.png", "Figura 2. Datos de la entidad y logo.", 13)
m.H("5.2 Pestaña «2 · Configuración»", 2)
m.P("Reúne los catálogos que complementan a los reportes del SIGEP, en cuatro sub-pestañas. Todos son permanentes (se guardan en la base de datos local): se importan una vez y se aplican a cada proceso. "
    "Para todas las importaciones de Excel la aplicación busca sola la fila de cabeceras (puede haber títulos arriba), reconoce nombres parecidos y tolera que Excel quite ceros iniciales; si faltan columnas, el mensaje indica cuáles.")
m.P("Libretas bancarias", bold=True)
m.P("Excel con «Nº Libreta» y «Denominación» (opcionales: Cuenta, Banco, Fuente, Organismo). Botones: Nueva, Editar, Dar de baja (baja lógica) e Importar desde Excel. "
    "La denominación aparece en la Tabla Plana Integral, en el anexo («Pagos por Libreta») y en el informe. Las libretas que figuran en el Reporte 9 se dan de alta solas para que complete su denominación.")
m.IMG("s06_libretas.png", "Figura 3. Libretas bancarias con su denominación.", 12.5)
m.P("Programas presupuestarios", bold=True)
m.P("Excel con «Programa» (código de 3 dígitos: 000, 001, 210… ; un 0 o un 1 se completa a 000 o 001) y «Denominación». El programa es el primer grupo de la categoría programática (000.0.001 → programa 000).")
m.IMG("s10_programas.png", "Figura 4. Programas presupuestarios.", 12.5)
m.P("Fuentes y Organismos financiadores", bold=True)
m.P("Dos listas, cada una con «Código» y «Denominación» (2 columnas por fuente y 2 por organismo). Se pueden importar de dos formas: (1) un Excel de 2 columnas por cada lista («Importar Excel…» bajo Fuentes y bajo Organismos), "
    "o (2) un solo Excel de 4 columnas (Código Fuente, Denominación Fuente, Código Organismo, Denominación Organismo) con el botón «Importar fuentes y organismos desde un solo Excel». "
    "También puede crear, editar y eliminar registros a mano. Los códigos son los del SIGEP (por ejemplo, fuente 41 y organismo 113).")
m.IMG("s11_fuentes.png", "Figura 5. Fuentes de financiamiento y organismos financiadores importados.", 12.5)
m.BOX("Qué complementa cada catálogo:", "programas → denominación del programa en tablas planas, anexos e informe; fuentes y organismos → denominaciones en las tablas por fuente/organismo y en la tabla integral; "
      "libretas → denominación de la libreta y sección «Pagos por libreta bancaria». Si falta una denominación, se muestra el código y el informe lo señala.", "E8F6E8")
m.H("5.3 Pestaña «6 · Historial y Respaldos»", 2)
m.P("Cada proceso queda guardado: puede cargarlo y volver a exportar tablas e informes sin leer otra vez los archivos (se aplican las denominaciones vigentes de «2 · Configuración»). "
    "También respalda y restaura la base de datos.")
m.IMG("s09_catalogos.png", "Figura 6. Historial de procesos y respaldos.", 12.5)

# ------------------------------------------------------------------------------------------------------------------ 6
m.pagebreak()
m.H("6. Prueba guiada con los archivos de ejemplo")
m.P("El instalador deja en la carpeta «ejemplos» archivos ficticios (no son datos reales) para recorrer todas las funciones y conocer de antemano los resultados. También puede generarlos con: python tools/generar_ejemplos.py.")
m.T(["Archivo", "Tipo", "Contenido"], [
    ["1_Ejecucion_Presupuestaria.xlsx", "Reporte 1", "15 partidas de 9 categorías (6 actividades y 3 proyectos con código largo); incluye una cabecera repetida y una celda combinada"],
    ["7_Estructura_Programatica.xlsx", "Reporte 7", "9 aperturas programáticas con su denominación"],
    ["8_Reporte_Cheques.xlsx", "Reporte 8", "Cheques en el formato nativo del SIGEP (RPagListadoCheques): bloques ACR, EGA y PLA; incluye un cheque anulado y reemplazado y cheques aún no conciliados"],
    ["9_Ejecucion_Prev_Com_Dev_Pag.xlsx", "Reporte 9", f"{s['R9']['documentos']} comprobantes C-31 en estructura jerárquica; partida truncada (2.2.2.10 → 2.2.2.1) y proyectos truncados a 6 dígitos (126270), como hace el SIGEP"],
    ["10_Pago_Beneficiarios.pdf", "Reporte 10", f"{s['R10']['registros']} pagos: transferencias, planillas de sueldos de 3 meses (6 empleados; en abril falta uno), pagos SIP y un pago anulado"],
    ["Devengado_por_CatProg.pdf", "Control", "El Reporte 9 impreso, para verificar la lectura"],
    ["Config_Libretas_Ejemplo.xlsx", "Configuración", "3 libretas: Nº y denominación (+ cuenta, banco, fuente, organismo)"],
    ["Config_Programas_Ejemplo.xlsx", "Configuración", "6 programas: código y denominación"],
    ["Config_Fuentes_Ejemplo.xlsx / Config_Organismos_Ejemplo.xlsx", "Configuración", "Fuentes (2) y organismos (3): 2 columnas cada archivo"],
    ["Config_Fuentes_y_Organismos_Ejemplo.xlsx", "Configuración", "Las mismas fuentes y organismos en un solo Excel de 4 columnas"],
    ["demo_validacion\\ (carpeta)", "Demostración", "Reporte 1 con cabeceras renombradas para probar la validación de columnas"]], [5.2, 2.2, 8.7], 8.5)
m.H("6.1 Escenarios incluidos", 2)
m.T(["Escenario", "Cómo debe verse en los resultados"], [
    ["Pago por transferencia con clave C-31 completa (ej. 4.1.1.1.0.0)", f"Método de cruce «C31» ({c['r10_cruce_por_c31']} pagos)"],
    ["Pago por planilla (comprobante 5.0)", f"Método de cruce «NRO_PAGO» ({c['r10_cruce_por_nro_pago']} líneas del R10; se vincula por el Nº de pago); en la tabla integral el pago aparece como «VARIOS BENEFICIARIOS»"],
    ["Cheque del Reporte 8 (grupo EGA)", f"Se relaciona por la clave C-31: {c['r8_ega_relacionados']} de {c['r8_ega']} cheques EGA con su Nº de cheque, recibo, fechas y estado; {c['r8_anulados']} anulados (reemplazados) no se usan; {c['r8_sin_conciliar']} sin conciliar"],
    ["Empleado sin pago en un mes", "En el informe de planillas, FERNANDEZ LIMACHI RENE figura sin pago en abril: aparece en «Identificación de deudas» con el pendiente estimado"],
    ["Pago por cheque (en el R9, no en el R10)", f"«PAGO SIN REGISTRO EN R10»; medio de pago «Cheque / otro medio» con su Nº de cheque · Bs {fmt_bo(c['monto_pago_sin_r10'])}"],
    ["Devengado sin pago aún", f"«PENDIENTE DE PAGO»: {c['devengados_pendientes']} devengados por Bs {fmt_bo(c['monto_devengado_pendiente'])} (uno es de un documento no aprobado)"],
    ["Documento ELABORADO (no aprobado)", f"Bs {fmt_bo(V['explic']['devengado']['no_aprobados'])}: está en el R9 y no en el R1; la diferencia R9–R1 queda «explicada»"],
    ["Preventivo revertido (Reversión)", "Dos comprobantes (+5.000 y −5.000, secuencia 1) que se anulan entre sí"],
    ["Pagos SIP y pago anulado", f"Solo en el R10: {c['r10_sin_cruce_sip']} SIP y {c['r10_sin_cruce_anulado']} anulado"],
    ["Proyectos con código largo (3)", f"El R9 trae «126270»; la aplicación recupera el proyecto completo: {rep.get('cat_resueltas_montos', 0)} líneas por montos y {rep.get('cat_resueltas_fuente_partida', 0)} por fuente y partida"]], [6.5, 9.6], 8.5)
m.H("6.2 Paso a paso", 2)
m.P("Paso 0 · Importar la configuración (una sola vez)", bold=True)
m.N(["Abra la pestaña «2 · Configuración» → «Libretas bancarias» → «Importar desde Excel…» y elija ejemplos\\Config_Libretas_Ejemplo.xlsx. Debe indicar «3 libretas importadas».",
     "Sub-pestaña «Programas presupuestarios» → «Importar desde Excel…» → ejemplos\\Config_Programas_Ejemplo.xlsx. Debe indicar «6 programas importados».",
     "Sub-pestaña «Fuentes y Organismos»: pulse «Importar Excel…» bajo Fuentes (Config_Fuentes_Ejemplo.xlsx → 2) y bajo Organismos (Config_Organismos_Ejemplo.xlsx → 3). "
     "Alternativa: «Importar fuentes y organismos desde un solo Excel (4 columnas)…» con Config_Fuentes_y_Organismos_Ejemplo.xlsx (Fuentes: 2 · Organismos: 3)."])
m.P("Paso 1 · Cargar los archivos y la fecha de corte", bold=True)
m.N(["Vaya a la pestaña «3 · Carga y Procesamiento».",
     "Abra la carpeta «ejemplos» (Menú Inicio → Archivos de ejemplo), seleccione los 6 reportes (1_, 7_, 8_, 9_, 10_ y Devengado_) y arrástrelos juntos sobre la ventana: se clasifican solos (o use «Examinar…» en cada recuadro).",
     "Escriba la fecha de corte 30/06/2026 y verifique que la gestión sea 2026."])
m.IMG("s03_carga.png", "Figura 7. Los archivos de reportes cargados (el Reporte 8 se arrastra igual y se clasifica solo).", 14)
m.P("Paso 2 · Validar columnas (cuando el SIGEP cambia un nombre)", bold=True)
m.P("Pulse «1 · Validar columnas». Con los ejemplos todo se reconoce. Para ver el emparejamiento inteligente use, en lugar del Reporte 1, el archivo ejemplos\\demo_validacion\\1_Ejecucion_Presupuestaria_CABECERAS_CAMBIADAS.xlsx: "
    "la pantalla propone lo que cambió (≈ sugerido) y marca con ✖ lo obligatorio que no pudo emparejar; usted elige la columna y confirma. Lo confirmado se recuerda.")
m.IMG("s04_validacion.png", "Figura 8. Validación de columnas con cabeceras renombradas.", 14)
m.P("Paso 3 · Procesar", bold=True)
m.P("Pulse «2 · Procesar y consolidar». En segundos aparecen las tarjetas de estado y el detalle en la consola.")
m.IMG("s05_procesado.png", "Figura 9. Resultado del procesamiento de los ejemplos.", 15)
m.P("Resultados esperados (compárelos con su pantalla):", bold=True)
m.T(["Indicador", "Valor esperado"], [
    ["R1: filas leídas / válidas / descartadas", f"{s['R1']['filas_leidas']} / {s['R1']['filas_validas']} / {sum(s['R1']['descartadas'].values())} (cabecera repetida) · {s['R1']['rangos_descombinados']} rango descombinado"],
    ["R9: documentos C-31 / líneas de gasto", f"{s['R9']['documentos']} / {s['R9']['lineas_detalle']}"],
    ["R8: cheques leídos", f"{s['R8']['filas_validas']} ({s['R8']['ega']} EGA · {s['R8']['acr']} ACR · {s['R8']['pla']} PLA); EGA relacionados con el R9: {c['r8_ega_relacionados']}"],
    ["Planillas (R10 tipo planilla)", f"{len(V['res'].ind.planillas)} pagos · {V['res'].ind.planillas['beneficiario'].nunique()} empleados · líquido Bs {fmt_bo(V['res'].ind.planillas['liquido'].sum())} · retenido Bs {fmt_bo(V['res'].ind.planillas['retenido'].sum())}"],
    ["R10: pagos extraídos", f"{s['R10']['registros']} · Σ total autorizado Bs {fmt_bo(s['R10']['suma_total_autorizado'])} = Total General del PDF"],
    ["Control contra el PDF «Devengado por Cat. Prog.»", f"{sum(x['ok'] for x in V['res'].auditoria['checks'])} de {len(V['res'].auditoria['checks'])} controles coinciden"],
    ["Claves truncadas por SIGEP restauradas", f"{rep['objetos_reparados']} partidas · proyectos: {rep.get('cat_resueltas_fuente_partida', 0)} líneas por fuente/partida + {rep.get('cat_resueltas_montos', 0)} por montos · {rep.get('filas_cat_ambigua', 0)} sin resolver"],
    ["Presupuesto Vigente / Devengado / Pagado", f"Bs {fmt_bo(t['pres_vigente'])} / Bs {fmt_bo(t['devengado'])} / Bs {fmt_bo(t['pagado'])}"],
    ["% Devengado/Vigente · % Pagado/Devengado", f"{fmt_pct(t['pct_dev'])} · {fmt_pct(t['pct_pag_dev'])} (ritmo lineal esperado al 30/06: {fmt_pct(V['ritmo'])})"],
    ["Conciliación R9–R10", f"{c['r9_docs_pago_con_r10']} de {c['r9_docs_pago']} documentos de pago = {fmt_pct(c['pct_conciliacion_cantidad'])} ({fmt_pct(c['pct_conciliacion_monto'])} en importe); diferencias de importe: {c['dif_monto_cruces']}"],
    ["R10 sin cruce", f"{c['r10_sin_cruce']} ({c['r10_sin_cruce_sip']} SIP + {c['r10_sin_cruce_anulado']} anulado)"],
    ["C-31 pendientes de pago", f"{c['devengados_pendientes']} · Bs {fmt_bo(c['monto_devengado_pendiente'])}"],
    ["Diferencia Devengado R9 − R1", f"Bs {fmt_bo(V['explic']['devengado']['dif'])}, explicada por documento(s) ELABORADO"]], [7, 9.1], 8.5)
m.P("Programas (Tabla «Ejecución presupuestaria por Programa» del informe):", bold=True)
m.T(["PRG", "Denominación", "P. Vigente", "Devengado", "Pagado", "% Dev."],
    [[r.programa, r.desc_programa, fmt_bo(r.pres_vigente), fmt_bo(r.devengado), fmt_bo(r.pagado), fmt_pct(r.pct_dev, 1)] for r in V["programas"].itertuples()] +
    [["", "TOTAL", fmt_bo(t["pres_vigente"]), fmt_bo(t["devengado"]), fmt_bo(t["pagado"]), fmt_pct(t["pct_dev"], 1)]], [1, 5.2, 2.2, 2.2, 2.2, 1.3], 8.5)
m.P("Pagos por libreta bancaria:", bold=True)
m.T(["Nº Libreta", "Denominación", "N° pagos", "Total pagado (Bs)"], [[r.libreta, r.denominacion, r.documentos, fmt_bo(r.pagado)] for r in V["libretas"].itertuples()] +
    [["", "TOTAL (igual al Pagado del Reporte 9)", int(V["libretas"]["documentos"].sum()), fmt_bo(V["libretas"]["pagado"].sum())]], [3, 6, 1.6, 3], 8.5)
m.P("Paso 4 · Exportar y revisar", bold=True)
m.P("Siga los capítulos 8 y 9. En la «Tabla Plana Integral» compruebe: (a) las columnas PRG, PRY (código completo), ACT y la «Denominación de la Apertura Programática»; la columna «Cómo se obtuvo el PRY completo» indica «montos» o «fuente y partida» "
    "para los tres proyectos, y «PRY según R9» muestra el código truncado 126270; (b) «Denominación de la Fuente/Organismo»; (c) «Medio de Pago», «Nº Cheque» y «Nº Transferencia SIGEP»; "
    "(d) filtre «Estado de Conciliación» para ver cada escenario de la tabla 6.1.")

# ------------------------------------------------------------------------------------------------------------------ 7
m.H("7. Uso con sus reportes reales del SIGEP")
m.H("7.1 Qué exportar", 2)
m.B(["Los cinco archivos deben corresponder a la misma entidad, gestión y rango de fechas (por ejemplo, 01/01/2026 al corte).",
     "Reportes 1, 7 y 9: exporte a Excel (.xlsx/.xls) sin modificarlos; no borre filas ni cambie cabeceras (la aplicación limpia todo sola).",
     "Reporte 10: es el PDF de Tesorería «Reporte de Pago a Beneficiario por Cuenta» (transferencias electrónicas). Use el original, no escaneado.",
     "Reporte 8 · Cheques (opcional): Excel «RPagListadoCheques» del SIGEP con los bloques ACR, EGA y PLA; la aplicación reconoce su diseño (celdas combinadas incluidas) sin modificarlo.",
     "PDF de control (recomendado): «Devengado por Categoría Programática» del mismo rango que el Reporte 9."])
m.H("7.2 Fecha de corte", 2)
m.P("El Reporte 1 es un acumulado y no se puede filtrar por fecha. Si la fecha de corte es anterior a la fecha con que exportó los reportes, la aplicación excluye del R9 y R10 los movimientos posteriores y le avisa; para cortes pasados conviene exportar los reportes del SIGEP a esa fecha.")
m.H("7.3 Lo que debe saber de los datos del SIGEP", 2)
m.B([("Categoría programática = PRG.PRY.ACT: ", "en el Reporte 1 se separan programa (PRG), proyecto (PRY) y actividad (ACT). Un PRY distinto de 0 indica un proyecto."),
     ("Claves truncadas en el Reporte 9: ", "el SIGEP imprime la partida a 7 caracteres (2.2.2.10 → 2.2.2.1) y el proyecto a 6 dígitos (12627058400000 → 126270). La aplicación restaura el proyecto completo con el R1/R7 en tres niveles: "
      "(1) un único proyecto del catálogo empieza con esos dígitos; (2) varios candidatos pero solo uno con la fuente/organismo/partida de la línea; (3) varios candidatos con la misma fuente y partida: se reparten los preventivos "
      "entre ellos solo si cada proyecto suma EXACTAMENTE lo que figura en el R1. Lo que no se puede asegurar queda como «ambigua» (nunca se inventa). Con datos reales, esto recuperó la gran mayoría de las líneas y cuadró al centavo con el R1."),
     ("Documentos no aprobados: ", "el R9 lista documentos ELABORADO/VERIFICADO que el R1 no cuenta; la diferencia se explica automáticamente."),
     ("Reporte 10 solo de transferencias: ", "los pagos por cheque aparecen como «sin registro en R10» y llevan su Nº de cheque."),
     ("Reporte 8: ", "solo el grupo EGA se relaciona con el gasto (su «Nro. Doc. Origen» es la clave C-31); el grupo ACR (acreedores: aportes a la Gestora, impuestos y otros, partidas 13110, 13120, 13130…) se conserva en su tabla plana pero no se relaciona con el gasto; el grupo PLA (planillas) se relaciona con el Reporte 10 por Nº de pago y beneficiario. Un C-31 con varios cheques usa el vigente (no anulado)."),
     ("Planillas: ", "un mismo comprobante (por ejemplo 132.0) paga a muchos beneficiarios; se vinculan por el Nº de pago.")])

# ------------------------------------------------------------------------------------------------------------------ 8
m.H("8. Tablas planas (Excel)")
m.P("Pestaña «4 · Tablas Planas»: elija la carpeta y pulse el botón de cada tabla o «Exportar las tablas planas» (3, y una cuarta con el Reporte 8 si se cargó). Todas tienen encabezados en la fila 1, filtros, panel congelado, sin celdas combinadas; códigos y partidas son texto, fechas son fechas e importes son números.")
m.IMG("s07_planas.png", "Figura 10. Exportación de las tablas planas.", 14)
m.T(["Archivo", "Contenido principal"], [
    ["1_Tabla_Plana_Ejecucion_Presupuestaria_AAAAMMDD.xlsx", "Reporte 1 + Reporte 7: PRG, denominación del programa, PRY, ACT, categoría programática, apertura programática, fuente y organismo (con denominación), partida e importes y saldos."],
    ["2_Tabla_Plana_Integral_Presupuesto_Tesoreria_AAAAMMDD.xlsx", "Una fila por línea del Reporte 9 + Tesorería + libreta: PRG, PRY completo, ACT, denominación de la apertura programática (proyecto/actividad), cómo se obtuvo el PRY completo, "
     "fuente/organismo con denominación, medio de pago, Nº cheque, Nº recibo, fecha entregado, fecha conciliación y estado del cheque (Reporte 8), Nº transferencia SIGEP, beneficiario, CI/NIT, cuenta, fechas, estado de conciliación y clave C-31. Incluye filas «solo Tesorería» (SIP y anulados)."],
    ["3_Tabla_Plana_Reporte10_Pagos_AAAAMMDD.xlsx", "El PDF del Reporte 10 convertido a tabla: una fila por pago, glosas en una celda, claves normalizadas y componentes de la clave C-31."],
    ["4_Tabla_Plana_Reporte8_Cheques_AAAAMMDD.xlsx", "Una fila por cheque del Reporte 8 (ACR, EGA y PLA): grupo, C-31 normalizado, Nº cheque, Nº recibo, beneficiario, fechas (emisión, entrega, conciliación, anulación), estado, importe y, para los EGA, la categoría programática, partida, fuente, organismo y glosa del C-31 relacionado en el Reporte 9."]], [6.5, 9.6], 8.5)
m.BOX("Consejo:", "en Excel los importes se muestran con el separador de su configuración regional (en Bolivia: 1.250.430,50). Para tablas dinámicas use la Tabla 2 y filtre «Origen del Registro».", "E8F1FF")

# ------------------------------------------------------------------------------------------------------------------ 9
m.H("9. Informes ejecutivos (Word, PDF y Excel)")
m.P("Pestaña «5 · Informes»: elija la carpeta, marque los formatos y pulse «Generar informes a la fecha de corte». La casilla «Incluir TODAS las filas…» agrega al Word/PDF todas las filas de las tablas detalladas "
    "(puede generar cientos de páginas); sin marcar, se muestran las de mayor importe y el listado íntegro va siempre en el anexo Excel.")
m.IMG("s08_informes.png", "Figura 11. Generación de informes.", 14)
m.H("9.1 Estructura: de lo general a lo específico", 2)
m.T(["Sección", "Contenido"], [
    ["1. Resumen ejecutivo", "Redacción automática con los porcentajes y el ritmo lineal esperado a la fecha de corte."],
    ["2. Ejecución global", "Inicial, modificaciones, vigente, preventivo, compromiso, devengado, pagado y saldos."],
    ["3. Por Programa", "Tabla por PRG con su denominación (a)."],
    ["4. Por Categoría Programática", "Tabla por PRG.PRY.ACT con su apertura programática (b)."],
    ["5. Por Categoría, Fuente y Organismo", "Resumen por fuente/organismo y tabla categoría × fuente × organismo (c)."],
    ["6. Por Partidas", "Clasificador por objeto del gasto (d)."],
    ["7. Detalle por C-31", "Páginas apaisadas: programa, categoría, C-31 (Prev.Com.Dev.Pag.Sec.SIP), fecha, partida, fuente, organismo, glosa, beneficiario, Nº cheque, Nº transferencia, devengado y pagado (e)."],
    ["8. Análisis complementario", "Grupo de gasto, pagos por libreta, SIP, saldos y devengados pendientes, conciliación R9–R10."],
    ["9–10. Verificación y estrategia", "Controles de integridad; conclusiones generales y estrategia recomendada; firmas."]], [5.3, 10.8], 8.5)
m.H("9.2 Interpretación, conclusión y recomendaciones", 2)
m.P("Debajo de cada tabla aparece un recuadro verde con tres partes, redactadas a partir de los números del propio cuadro: «Interpretación de los datos» (qué muestran: concentración, mayores saldos, avance frente al ritmo esperado), "
    "«Conclusión» (qué significa) y «Recomendaciones de estrategia de ejecución» (acciones sugeridas: priorizar categorías de mayor saldo, cronogramas de contratación, coordinación con Tesorería por fuente, reprogramación de saldos sin ejecución, "
    "regularización de SIP, promoción de pagos por transferencia). Son orientaciones de gestión generadas automáticamente: deben revisarse con criterio del responsable y conforme a la normativa vigente.")
m.IMG("r03_programa.png", "Figura 12. Tabla por programa con su interpretación y conclusión.", 10)
m.IMG("r04_catfte.png", "Figura 13. Resumen por fuente y organismo (con denominaciones) y categoría × fuente × organismo.", 10)
m.IMG("r05_partidas.png", "Figura 14. Ejecución por partidas con su análisis.", 10)
m.IMG("r06_detalle.png", "Figura 15. Ejecución detallada por C-31 en hoja apaisada (programa, categoría, C-31, fecha, partida, fuente, organismo, glosa, beneficiario, cheque, transferencia, devengado y pagado).", 15)
m.H("9.3 Anexos Excel", 2)
m.P("Hojas con fórmulas vivas (SUMA, SUBTOTAL, porcentajes y saldos): Resumen, Por Cat. Programática, Por Programa, Cat x Fte-Org, Por Fuente-Organismo, Por Grupo de Gasto, Cat.Prog x Partida, Por Partida, "
    "Detalle C-31 (todas las filas; con Nº Cheque, Nº Recibo, fechas y estado del cheque del Reporte 8), Planillas, Prev y Compromisos, Pagos por Libreta, Devengados pendientes y Gastos SIP; además el Excel de auditoría contra el PDF de control.")
m.H("9.4 Hoja «Planillas» y hoja «Prev y Compromisos»", 2)
m.P("Planillas: se filtran los pagos del Reporte 10 de tipo planilla (sin anulados) y se agrupan por Nombre o Razón Social; cada grupo termina en una fila «Subtotal» (fórmula SUBTOTAL, se recalcula al filtrar) con Total Aprobado, Retenido (= aprobado − líquido) y Líquido Pagado, y la hoja cierra con el TOTAL GENERAL. Cada línea trae mes de la planilla (tomado de la glosa «MES DE …»), fecha, Nº de pago, estado y, si se cargó el Reporte 8, el Nº de cheque con su estado y fechas.")
m.P("Prev y Compromisos: una fila por preventivo, agrupadas por apertura programática (Cat. Programática y descripción), con fecha de registro, Nº C-31, glosa, monto preventivo, monto comprometido, devengado, pagado y los saldos por comprometer, por devengar y por pagar (fórmulas) más la situación del trámite; subtotal por categoría y total general. No incluye documentos ELABORADO/VERIFICADO.")
m.H("9.5 Informe de Planillas (Word y PDF)", 2)
m.P("Se genera junto con los demás informes cuando el Reporte 10 trae planillas: Informe_Planillas_AAAAMMDD.docx y .pdf. Contenido: 1) resumen general; 2) panorama mensual (aprobado, retenido, líquido, promedio y variación); 3) cantidad de empleados por mes con altas y no pagados; "
    "4) líquido pagable por beneficiario y mes con subtotal por mes (hoja apaisada) y mapa de calor; 5) estado de pago en Tesorería y de los cheques de planilla (Reporte 8); 6) identificación de deudas: beneficiarios con meses sin pago y pendiente estimado, y devengado vs. pagado de servicios personales (Reporte 9); "
    "7) conclusión y recomendación final. Cada tabla y gráfico lleva su interpretación; el pendiente estimado es una referencia (líquido promedio × meses sin pago) y debe confirmarse con Recursos Humanos.")
m.IMG("p02_mensual.png", "Figura 17. Panorama mensual de las planillas con su gráfico e interpretación.", 10)
m.IMG("p03_matriz.png", "Figura 18. Líquido pagable por beneficiario y mes.", 14)
m.IMG("p04_deudas.png", "Figura 19. Identificación de deudas y pagos pendientes.", 10)
m.P(f"Antes de firmar el informe: complete los nombres de responsables (pestaña 1) y las denominaciones (pestaña 2) y revise las observaciones de la sección final. (El informe de ejemplo tiene {V['paginas']} páginas.)")
m.IMG("r01_caratula.png", "Figura 16. Carátula del informe.", 8)

m.H("9.6 Módulo «7 · Planillas Salariales» (normalización)", 2)
m.P("Use este módulo cuando tenga una carpeta con los Excel de las planillas de sueldos de uno o varios meses. No necesita procesar los demás reportes. Pasos: 1) abra la pestaña «7 · Planillas Salariales»; 2) elija la carpeta de planillas; "
    "3) (opcional) indique el Reporte 7 o pulse «Usar el R7 cargado» para agregar la denominación de la apertura programática; 4) elija la carpeta de salida y pulse «Normalizar planillas salariales». Se genera Planillas_Salariales_Normalizadas_AAAAMMDD.xlsx.")
m.T(["Hoja del Excel", "Contenido"], [
    ["Planillas normalizadas", "Tabla plana: N° correlativo, archivo, hoja y fila de origen, Planilla Nº, tipo, modalidad, período de pago (Del y Al), estado, fecha de elaboración, CI, nombre, cargo, ítem, cuenta bancaria, UE, programa, proyecto, actividad, categoría programática (000.0.001), apertura programática (denominación del R7), fuente y organismo, demás columnas de la planilla (importes numéricos) y, como ÚLTIMA columna, «Mes de la planilla». Filtros y fila 1 fija."],
    ["Resumen por mes", "Filas y totales por mes (fórmulas SUMIFS vivas) de líquido pagable, total ingresos, descuentos y haber básico."],
    ["Resumen por planilla", "Filas y totales por mes, Nº de planilla, tipo y modalidad (SUMIFS vivas)."],
    ["Resumen por archivo", "Por cada archivo y hoja: Nº de planilla, tipo, modalidad, período de pago, mes detectado, filas leídas, funcionarios según el reporte, control contra «Totales» y observaciones."],
    ["Avisos", "Archivos ilegibles, filas sin mes, aperturas que no figuran en el Reporte 7."]], [4.2, 11.9], 8.5)
m.P("Cómo identifica el mes (en este orden): columna «Mes» de la fila; PERÍODO DE PAGO del reporte del SIGEP (se toma el mes de la fecha «Del»; las columnas «Periodo de pago (Del)» y «(Al)» quedan en la tabla); título sobre la cabecera («PLANILLA DE … MARZO 2026»); nombre de la hoja (Abril, Mayo…); nombre del archivo (Planilla_Marzo, 2026-06). Si no indica el año se usa la gestión de la entidad (pestaña 1). "
    "Las filas «Subtotal», «Total» y las cabeceras repetidas por salto de página no se incluyen; las filas de grupo con una categoría programática («CATEGORÍA PROGRAMÁTICA: 000.0.001») se propagan a los empleados siguientes. Si un archivo tiene una estructura muy distinta y no se reconoce, aparece en «Resumen por archivo» con su observación; envíe una muestra para ajustar el lector.")
m.P("Prueba con los ejemplos: la carpeta ejemplos\\planillas contiene 7 archivos: tres de formato libre (Marzo; Abril y Mayo en dos hojas; Junio con cabecera de dos filas y numeración A-001…) y cuatro en el formato del SIGEP (RAdpPlanillaSld: planillas 170/175 de Octubre y 180/185 de Noviembre). Se obtienen 33 filas, 6 meses (Marzo, Abril, Mayo, Junio, Octubre y Noviembre de 2026), con las aperturas 000.0.001, 001.0.001 y 100.0.001 y sus denominaciones tomadas del Reporte 7 de ejemplo, y los controles «cuadran con Totales» de las planillas del SIGEP.")

# ------------------------------------------------------------------------------------------------------------------ 10-11
m.H("10. Respaldo, historial y actualización")
m.B(["Cada proceso queda guardado; en «6 · Historial y Respaldos» puede cargarlo y reexportar sin releer los archivos.",
     "Respaldo automático de la base al abrir (cada 12 horas) y manual con «Respaldar BD ahora»; se conservan los últimos 15 en %APPDATA%\\JBReportesSIGEP\\respaldos.",
     "Restaurar: «Restaurar respaldo…»; antes se respalda el estado actual.", "Actualizar el programa: ejecute el nuevo instalador encima; sus datos y su licencia se conservan."])
m.H("11. Solución de problemas")
m.T(["Síntoma", "Causa probable", "Solución"], [
    ["«Faltan columnas obligatorias»", "El SIGEP cambió el nombre de una cabecera", "En la validación elija la columna correcta; se recordará"],
    ["El PDF del Reporte 10 da 0 registros", "PDF escaneado, protegido o de otro reporte", "Use el PDF original exportado del SIGEP (texto seleccionable)"],
    ["Aviso «Σ de registros difiere del Total General del PDF»", "Filas cortadas o diseño distinto", "Revise la tabla 3; envíe el PDF al proveedor"],
    ["Muchos «R10 sin cruce: otros»", "Reportes de distinto rango de fechas o entidad", "Exporte R9 y R10 con el mismo rango"],
    ["«(sin descripción…)» en categorías", "Falta el Reporte 7 o está incompleto", "Cargue el Reporte 7 del mismo período"],
    ["Proyectos «ambiguos» en la tabla integral", "Varios proyectos con la misma fuente y partida y montos que no permiten separarlos con certeza", "Es una limitación del reporte; se conserva el código truncado y se marca «ambigua»"],
    ["«No se encontraron las columnas requeridas» al importar", "El Excel no tiene cabeceras reconocibles", "Use «Código/Programa/Nº Libreta» y «Denominación»; para el Excel de 4 columnas, «Código Fuente», «Denominación Fuente», «Código Organismo», «Denominación Organismo»"],
    ["Denominación vacía en una tabla", "El código no está en el catálogo", "Agréguelo en «2 · Configuración» y vuelva a generar el informe"],
    ["La aplicación no abre", "Error al iniciar o ya hay otra copia abierta", "Revise el mensaje y %APPDATA%\\JBReportesSIGEP\\error.log; búsquela en la barra de tareas"],
    ["Mensajes de licencia", "Ver el Manual de activación (sección 6)", "—"]], [4.6, 5.2, 6.3], 8.5)

# ------------------------------------------------------------------------------------------------------------------ anexos
m.H("Anexo A. Glosario")
m.T(["Término", "Significado"], [
    ["C-31", "Comprobante de ejecución del gasto del SIGEP (preventivo, compromiso, devengado y pago)."],
    ["Clave C-31", "Identificador único Nº Prev.Nº Com.Nº Dev.Nº Pag.Nº Sec.Nº SIP (ej. 113.1.1.1.0.0)."],
    ["PRG / PRY / ACT", "Programa, proyecto y actividad: los tres componentes de la categoría programática (000.0.001)."],
    ["Apertura programática", "Cada categoría programática con su denominación (Reporte 7)."],
    ["SIP", "Gasto Sin Imputación Presupuestaria: pagado por Tesorería sin preventivo/compromiso."],
    ["Fte. / Org.", "Fuente de financiamiento y organismo financiador."],
    ["Partida / Objeto", "Clasificador por objeto del gasto (ej. 2.1.2). El primer dígito es el grupo de gasto."],
    ["Ritmo lineal esperado", "Porcentaje del año transcurrido a la fecha de corte; referencia para comparar la ejecución."],
    ["Conciliación R9–R10", "Porcentaje de documentos de pago del Reporte 9 hallados en el Reporte 10 de Tesorería."]], [4, 12.1])
m.H("Anexo B. Reglas de cruce y control")
m.N(["R1 + R7: se unen por la categoría programática normalizada; no se pierde ninguna fila del R1. El R1 se descompone en PRG, PRY y ACT.",
     "R9 + R1/R7: el proyecto truncado del R9 se completa por prefijo único, por fuente/partida o por coincidencia exacta de montos (solo si es único).",
     "R9 + R10: 1.º por clave C-31 exacta; 2.º por Nro. de Pago; 3.º sin cruce con su motivo (SIP, anulado u otro).",
     "Devengado pendiente = devengado − pago de cada grupo Prev-Com-Dev del Reporte 9.",
     "Controles: suma del detalle del R9 = Total del reporte; suma del R10 = Total General del PDF; R1 = R7 por categoría; R9 = PDF de control; diferencia R9−R1 explicada por documentos no aprobados."])
m.H("Anexo C. Lista de verificación de la prueba (aceptación)")
m.T(["#", "Prueba", "Resultado esperado", "OK"], [
    ["1", "Instalar con JB_Reportes_SIGEP_Instalador.exe", "Acceso en Menú Inicio y Escritorio; figura en Aplicaciones instaladas", "☐"],
    ["2", "Abrir la aplicación sin licencia", "Ventana de activación con ID de equipo y opción de prueba", "☐"],
    ["3", "Activar con llave válida o continuar en prueba", "Se abre la ventana principal (con llave: «Licenciada a … · vence el …»)", "☐"],
    ["4", "Pegar una llave alterada", "«La llave no es auténtica»", "☐"],
    ["5", "Guardar entidad y logo", "Mensaje en la barra de estado", "☐"],
    ["6", "Importar libretas, programas, fuentes y organismos de ejemplo", "3 libretas · 6 programas · 2 fuentes · 3 organismos", "☐"],
    ["7", "Soltar los 6 reportes (incluido el Reporte 8) y procesar con corte 30/06/2026", "Valores de la tabla del capítulo 6.2", "☐"],
    ["8", "Tabla Plana Integral", "PRG/PRY/ACT, PRY completo, denominaciones, medio de pago, Nº cheque/transferencia", "☐"],
    ["9", "Generar informes", "Secciones de lo general a lo específico, con interpretación, conclusión y recomendaciones; detalle apaisado", "☐"],
    ["9b", "Informe de Planillas y hojas «Planillas» y «Prev y Compromisos» de los anexos", "Informe_Planillas (Word y PDF); subtotales por beneficiario y por categoría; Nº de cheque en «Detalle C-31»", "☐"],
    ["9c", "Pestaña «7 · Planillas Salariales» con la carpeta ejemplos\\planillas y el R7 de ejemplo", "33 filas, 6 meses (Marzo–Junio y Octubre–Noviembre 2026), mes como última columna, período de pago y apertura programática con denominación", "☐"],
    ["10", "Cargar el proceso desde el historial", "Se pueden reexportar tablas e informes", "☐"],
    ["11", "Respaldar y restaurar la BD", "Archivo .db en respaldos; la restauración funciona", "☐"],
    ["12", "Desinstalar desde Aplicaciones y reinstalar", "No quedan archivos del programa; datos y licencia se conservan", "☐"]], [0.8, 5.8, 8.2, 1.2], 8.5)
m.guardar("Manual_JB_Reportes_SIGEP")
