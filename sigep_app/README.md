# JB Reportes SIGEP

> **Versión 1.6.1** · Módulo «Planillas Salariales» (reconoce el formato real del SIGEP *RAdpPlanillaSld*: Planilla Nº, tipo, modalidad, **período de pago**, estructura programática por bloque, controles contra «Totales»): une una carpeta de Excel de planillas (uno o varios meses) en una sola tabla plana con el mes al final y la denominación de la apertura programática del Reporte 7 (`--cli --planillas-dir`). Novedades 1.5.0: Reporte 8 (cheques) relacionado con el C-31, hoja «Planillas» e Informe de Planillas (Word/PDF), hoja «Prev y Compromisos» por apertura programática, folleto de distribución.
>
> **Descargas**: instalador de Windows, versión portable y manual en la sección **Releases** del repositorio. Manual: [`docs/Manual_JB_Reportes_SIGEP.pdf`](docs/Manual_JB_Reportes_SIGEP.pdf) · Activación: [`docs/Manual_Activacion_JB_Reportes_SIGEP.pdf`](docs/Manual_Activacion_JB_Reportes_SIGEP.pdf) · Emisión de licencias (proveedor): [`docs/Manual_Emision_Licencias_JB.pdf`](docs/Manual_Emision_Licencias_JB.pdf) · Folleto: [`docs/Folleto_JB_Reportes_SIGEP.pdf`](docs/Folleto_JB_Reportes_SIGEP.pdf) · Datos de prueba ficticios: [`ejemplos/`](ejemplos).

Aplicación de escritorio (Windows, 100 % offline) que **limpia, relaciona y consolida los reportes nativos del SIGEP**
(Presupuesto y Tesorería) y genera **tablas planas normalizadas** e **informes de ejecución presupuestaria y financiera**
(Word, PDF y Excel) a una fecha de corte.

| Reporte SIGEP | Formato | Qué aporta |
|---|---|---|
| **1** Ejecución Presupuestaria de Gastos | Excel | Cat. Prog. · Fte · Org · Partida · Inicial / Modif. / Vigente / Prev. / Comp. / Dev. / Pagado |
| **7** Estructura / Catálogo Programático | Excel | Cat. Prog. + descripción literal (se inyecta en R1 y R9) |
| **8** Cheques (opcional) | Excel | Grupos ACR (acreedores), EGA (gasto, se relaciona por C-31) y PLA (planillas): Nº cheque, Nº recibo, fecha entregado, fecha conciliación, estado |
| **9** Ejecución Prev-Com-Dev-Pag (C-31) | Excel (jerárquico) | Detalle transaccional por documento, Fte/Org, banco, cuenta y libreta |
| **10** Pago a Beneficiarios por Cuenta | PDF (Tesorería) | Beneficiario, CI/NIT, cuenta, fecha de pago, nro. de pago, nro. de comprobante |
| *Devengado por Cat. Prog.* (opcional) | PDF | Mismo R9 impreso por SIGEP: **testigo independiente** para auditar la lectura del Excel |

---

## 1. Lo que se descubrió al analizar los archivos reales (y cómo lo resuelve la app)

El diseño se validó con reportes reales de un GAM (gestión 2026, corte 24/11/2026). Reglas verificadas:

1. **El Reporte 9 no es una tabla**: es una secuencia jerárquica por documento
   (`etiquetas → datos del documento → etiquetas Fte/Org/Banco/Cuenta/Libreta → datos → etiquetas de detalle → líneas → Total: → Total Documento: → Resumen:`).
   El parser (`etl/r9_parser.py`) lo aplana en **documentos** (1 fila por C-31) y **detalle** (1 fila por línea de gasto), elimina los subtotales y
   audita internamente (suma del detalle vs. `Total Documento` y vs. `Total` general).
2. **Clave única C-31 = 6 componentes**: `Nº Prev . Nº Com . Nº Dev . Nº Pag . Nº Sec . Nº SIP` (p. ej. `113.1.1.1.0.0`).
   Las tres columnas «Nº» del R9 son Com, Dev y Pag (correlativo de pago); el R9 no lista gastos SIP, por lo que el 6.º componente es 0.
3. **Dos formatos de `Nro. Cbte.` en el Reporte 10**: 6 partes (formularios `C`/`S`) y 2 partes (`132.0` = comprobante de **planilla**, un mismo
   comprobante paga a muchos beneficiarios). Los de planilla no traen el C-31 completo: se cruzan por **`Nro. Pago` (R10) = `Nº de` (R9)**.
   Estrategia: 1.º clave C-31 exacta, 2.º `Nro. Pago`, 3.º «sin cruce» con motivo (SIP, anulado u otro).
4. **El Reporte 10 es solo de transferencias electrónicas (TRB)**. Los pagos por cheque/otro medio figuran en el R9 pero no en el R10 y se marcan
   *«PAGO SIN REGISTRO EN R10 (posible cheque u otro medio)»*.
5. **SIGEP trunca campos en el Reporte 9** (también en su versión PDF): partida a 7 caracteres (`2.2.2.10 → 2.2.2.1`) y proyecto a 6 dígitos
   (`12627058400000 → 126270`). La app los restaura con los catálogos R1/R7 **solo cuando el candidato es único**; si es ambiguo conserva el valor y lo marca.
6. **El R9 incluye documentos aún no aprobados** (`ELABORADO`/`VERIFICADO`) que el R1 no computa. La diferencia R9 − R1 se explica exactamente por ellos.
7. El texto del R10 desborda las celdas y varía el ancho de columnas **página por página**; las filas se cortan entre páginas: se detectan las fronteras
   de cada página y se asignan palabras completas por solapamiento (los números pegados —banco+cuenta— se parten por carácter).

### Resultados con los archivos de ejemplo
| Control | Resultado |
|---|---|
| R1: 800 filas leídas → 786 válidas (13 cabeceras repetidas + 1 fila de continuación de celda combinada) | ✔ |
| R1 vs R7: totales por categoría | ✔ 0 diferencias, 0 filas sin descripción |
| R9: 36.403 filas → **3.622 documentos / 7.054 líneas**; suma = total del reporte (48.432.510,50 / 23.346.970,13 / 23.345.941,13 / 22.814.397,09) | ✔ |
| R10: 149 págs → **2.152 pagos**; suma = «Total General» impreso (20.239.432,09 / 19.055.003,30) | ✔ |
| PDF de control (724 págs): 3.622 documentos, 4 totales, total autorizado y estado por documento | ✔ 8/8 coinciden |
| Conciliación R9–R10: 1.919 / 2.024 pagos = **94,81 %** (95,64 % en importe); diferencia de importes en los cruces: **0,00** | ✔ |
| R10 sin cruce: 233 = 48 SIP + 185 anulados (0 «otros») | ✔ explicado |
| Devengado − Pagado (R9) = 531.544,04 = suma de los 14 devengados pendientes detectados | ✔ |
| Devengado R9 − R1 = 21.781,61 = 14.730,00 (ELABORADO) + 7.051,61 (VERIFICADO) | ✔ explicado |

---

## 2. Arquitectura

```
sigep_app/
├── main.py                    # GUI · --cli (sin interfaz) · --selftest
├── installer/JBReportesSIGEP.iss   # instalador Inno Setup (ligero, descarga el paquete)
├── docs/                      # manual (docx/pdf) y emisión de licencias
├── ejemplos/                  # reportes SIGEP ficticios para probar (tools/generar_ejemplos.py)
├── tools/                     # emisor_licencias.py · generar_ejemplos.py · generar_manual.py
├── requirements.txt / requirements-dev.txt
├── JBReportesSIGEP.spec        # configuración PyInstaller
├── build_exe.bat              # compilación en un clic (Windows)
├── app/
│   ├── config.py              # rutas (datos en %APPDATA%\JBReportesSIGEP), grupos de gasto
│   ├── licencia.py            # activación por llave externa firmada (Ed25519) + prueba de 15 días
│   ├── service.py             # orquestación: validar columnas → ETL → cruce → BD → exportar
│   ├── database/              # schema.sql (DDL) · db.py (CRUD, respaldo automático, procesos)
│   ├── etl/
│   │   ├── columns.py         # diccionario de alias + fuzzy matching + aprendizaje
│   │   ├── excel_reader.py    # R1/R7: descombinar, detectar cabecera, quitar basura/subtotales, ffill
│   │   ├── r9_parser.py       # R9 jerárquico → documentos + detalle (+ auditoría interna)
│   │   ├── r10_pdf.py         # R10 PDF → tabla plana (columnas por página, celdas multilínea)
│   │   ├── control_pdf.py     # PDF «Devengado por Cat. Prog.» → comparación contra el Excel
│   │   ├── keys.py            # normalización Cat. Prog., clave C-31, Nro. Cbte.
│   │   └── merge.py           # R1+R7 · R9+R10+Libretas · reparación de claves · pendientes de pago
│   ├── reports/
│   │   ├── indicadores.py · narrativa.py   # cálculo y redacción dinámica
│   │   ├── excel_out.py       # tablas planas + anexos con fórmulas (SUM, IFERROR) + auditoría
│   │   ├── charts.py          # matplotlib 200 dpi (barras, anillo por fuente, grupos)
│   │   └── informe.py · word_report.py · pdf_report.py
│   ├── ui/                    # CustomTkinter: main_window.py · dialogs.py · widgets.py
│   └── utils/numfmt.py        # 1.250.430,50 · lectura de importes US/BO
├── assets/
└── tests/                     # 10 pruebas unitarias sintéticas + 1 de integración (SIGEP_SAMPLES)
```

**Stack**: Python 3.12+, pandas/numpy (ETL), openpyxl y xlrd (lectura Excel), pdfplumber (R10 por coordenadas), PyMuPDF (PDF de control, 700+ págs en
segundos), python-docx, reportlab (PDF directo, no depende de Word), matplotlib, **xlsxwriter** (escritura de Excel: formatos por columna, fórmulas con
valor en caché), CustomTkinter + tkinterdnd2, SQLite.

### Esquema SQLite (`app/database/schema.sql`)
`entidad` · `libreta` · `programa_presupuestario` · `catalogo_fuente` · `catalogo_organismo` · `alias_columna` · `proceso` ·
`r1_ejecucion` · `r7_catalogo` · `r9_documento` (clave única `proceso_id + clave_c31`) → `r9_detalle` (FK `documento_id`) ·
`r10_pago` · `cruce_c31` (FK a `r10_pago` y `r9_documento`) · `auditoria_control` · `contratacion_ref` *(estructura de llaves lista para la futura Tabla 11)*.
Claves foráneas activas (`PRAGMA foreign_keys=ON`), borrado en cascada por proceso, respaldo automático (API de backup de SQLite, últimos 15).

---

## 3. Instalación y ejecución (desarrollo)

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python main.py                    # abre la aplicación
python -m pytest -q               # pruebas
python main.py --selftest         # autodiagnóstico de motores y generadores
```

Sin interfaz (automatización):
```bash
python main.py --cli --r1 1.xlsx --r7 7.xlsx --r9 9.xlsx --r10 10.pdf --ctrl Devengado.pdf --corte 2026-11-24 --salida salidas --entidad "GAM de ..."
```

> En Linux, `tkinter` puede requerir `sudo apt install python3-tk`.

## 4. Instalador y compilación (Windows)

**Para usuarios:** descargue **`descargas/JB_Reportes_SIGEP_Instalador.exe`** y ejecútelo (asistente estándar, se registra en *Aplicaciones* y trae desinstalador;
descarga el programa compilado desde este repositorio y verifica su SHA-256). Ver el manual (cap. 3).

**Cómo se genera (automático):** el flujo `.github/workflows/instalador.yml` (ejecución manual, modo *real*) en un Windows limpio:
corre las pruebas → compila con PyInstaller (`JBReportesSIGEP.spec`) → autodiagnóstico del `.exe` → empaqueta y divide el programa en partes de 45 MB con SHA-256
(`descargas/payload/`) → genera `installer/parts.inc` y compila `installer/JBReportesSIGEP.iss` con Inno Setup → **verifica el instalador**
(instalación silenciosa, registro en Windows, acceso directo, autodiagnóstico, procesamiento de los ejemplos, desinstalación limpia) → publica el instalador.

**Compilación manual:** `build_exe.bat` genera `dist\JBReportesSIGEP\JBReportesSIGEP.exe`; el instalador se arma con Inno Setup 6.1+ (`iscc installer\JBReportesSIGEP.iss`, requiere `parts.inc`).

## 5. Uso

1. **Institución**: entidad, código SIGEP, gestión, MAE, responsables y logo (se usan en carátula y firmas).
2. **Configuración** (catálogos que complementan los reportes; incluye *fuentes y organismos financiadores* con Código + Denominación, 2 columnas cada uno, desde Excel): *libretas bancarias* (Nº de libreta + denominación; cuenta/banco/fuente/organismo opcionales) y
   *programas presupuestarios* (código de 3 dígitos + denominación), con alta/edición/baja manual o **importación desde Excel**. Las denominaciones se agregan a las
   tablas planas, a los anexos y al informe (secciones «Ejecución por Programa Presupuestario» y «Pagos por libreta bancaria»). Las libretas del R9 se dan de alta solas.
3. **Carga y Procesamiento**: ingrese la fecha de corte y **suelte los archivos** (se clasifican por contenido) o use *Examinar*.
   *Validar columnas* muestra qué cabeceras cambiaron de nombre (✔ exacto · ≈ sugerido · ✖ faltante); lo que confirme se **recuerda**.
   *Procesar* muestra registros leídos, filas basura eliminadas, columnas renombradas, % de conciliación, C-31 pendientes de pago y R10 sin cruce.
4. **Tablas planas** (con PRG/PRY/ACT, proyecto completo restaurado del R9 y denominaciones): (1) Ejecución R1+R7, (2) Integral Presupuesto-Tesorería R9+R10+Libretas, (3) Reporte 10 normalizado — sin celdas combinadas,
   encabezado en fila 1, filtros, códigos como texto, fechas como fecha, importes numéricos.
5. **Informes**: Word + PDF (carátula, resumen redactado, cuadros por Cat. Prog./Fuente/Grupo, SIP, saldos, conciliación, verificación, conclusiones y
   firmas, con gráficos 200 dpi) y **anexos Excel con fórmulas vivas** (`SUM`, `IFERROR`, saldos y porcentajes) por estructura programática y partida,
   más el Excel de auditoría contra el PDF de control.
6. **Catálogos e Historial**: nombres de Fuentes/Organismos, procesos guardados (recargar sin releer archivos), respaldo y restauración.

---

## 6. Supuestos y límites (a tener en cuenta)

- **Formato numérico**: los informes Word/PDF usan `1.250.430,50`. En los Excel los importes son números con formato `#,##0.00`; Excel los muestra
  con el separador de la configuración regional del equipo (en Bolivia, `1.250.430,50`).
- **Fecha de corte**: R9 y R10 se filtran por fecha de aprobación/pago; el **R1 es un acumulado y no puede filtrarse**, por eso la app avisa si el último
  movimiento es anterior al corte. Para un corte pasado conviene exportar los reportes del SIGEP a esa fecha.
- **Nombres de Fuente/Organismo**: no se incluyen nombres oficiales «de fábrica» para no inventar denominaciones; se cargan en *Catálogos*.
  Mientras tanto aparecen como «Fte. 41 / Org. 113».
- **Etiquetas de las tres columnas «Nº» del R9**: el export no trae el segundo renglón de la cabecera; se asignan por posición (Com, Dev, Pag) y la
  coincidencia exacta con la clave de 6 partes del R10 (100 % de los C-31 no SIP cruzan) confirma esa lectura.
- Proyectos truncados por SIGEP con **más de un candidato** no pueden restaurarse (en el ejemplo, 7 códigos / 87 líneas): quedan marcados como ambiguos.
- Si el PDF del Reporte 10 cambia de diseño, la validación de columnas y la auditoría contra el «Total General» del propio PDF avisan de la diferencia.
- El `.exe` debe compilarse en Windows (PyInstaller no compila entre sistemas). La configuración de empaquetado se verificó compilando y ejecutando
  `--selftest` en Linux; la compilación en Windows no pudo ejecutarse en el entorno de desarrollo.

## 7. Licencia
Activación con llave externa firmada y atada al equipo (ver el manual, cap. 4, y `docs/EMISION_DE_LICENCIAS.md`). Sin llave: 15 días de prueba.
