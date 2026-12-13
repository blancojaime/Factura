# Evaluador de Propuestas ANPE (D.S. N° 0181 – NB-SABS)

Aplicación de escritorio para Windows que automatiza la **evaluación, calificación y recomendación** de propuestas en procesos ANPE
(SICOES / RUPE), para los **9 modelos de DBC**. Genera el **Informe de Evaluación y Recomendación (.docx)** y el **Libro de Tablas (.xlsx)**
listos para la firma del Responsable de Evaluación / Comisión de Calificación, dirigidos al RPA.

* Python 3.11+ · PyQt6 · SQLite **cifrado en reposo** (AES-256-GCM) · pdfplumber + Tesseract (OCR) · python-docx · openpyxl
* Documentación: [Arquitectura y BD](docs/ARQUITECTURA.md) · [Matriz de reglas de los 9 modelos](docs/MATRIZ_REGLAS.md)

## Instalación (desarrollo)
```bash
cd evaluador_anpe
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
Primer uso: **Crear nueva base de datos…** → define la *clave de la base de datos* (cifra el archivo `.anpedb`) y el usuario **Administrador**.
Luego el administrador crea los usuarios (Responsable de Evaluación, Comisión) en *Administración ▸ Usuarios y roles*.

**OCR (documentos escaneados):** instale [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki) con el idioma *Spanish*; la app lo detecta en
`C:\Program Files\Tesseract-OCR` o en el PATH (o variable `TESSERACT_CMD`). Sin Tesseract la app funciona y **avisa** qué páginas no pudo leer.

## Empaquetado a `.exe` (Windows)
```bat
build_exe.bat
```
Crea un entorno virtual, instala dependencias, **ejecuta las pruebas**, compila con PyInstaller (`anpe.spec`) y corre un **autodiagnóstico** del ejecutable.
Resultado: `dist\EvaluadorANPE\EvaluadorANPE.exe` (carpeta distribuible; puede empaquetarla con Inno Setup si desea instalador). Autodiagnóstico manual:
`EvaluadorANPE.exe --selftest` → escribe `autodiagnostico.txt`.

## Flujo de uso
| Paso | Qué hace la aplicación |
|---|---|
| **1 Proceso** | Registra CUCE, entidad, objeto, Precio Referencial, método y forma de adjudicación (total/ítems/lotes/tramos/paquetes/ramos). Carga el **DBC en PDF** y extrae EE.TT./TDR (Parte II), criterios C-2 y cronograma. Registra las **actividades previas** (Inspección Previa, Consultas Escritas, Reunión de Aclaración, Enmiendas/Aprobación): fecha, hora, estado y observaciones obligatorios → van a los Antecedentes del informe. |
| **2 Propuestas / V-1** | Carga masiva por carpeta (una subcarpeta o PDF = un proponente). Detecta formularios, NIT, montos y firmas digitales embebidas y **pre-marca PRESENTÓ / NO PRESENTÓ**; alerta de validación en `validar.firmadigital.bo`; controla la garantía de seriedad (1 % / 0,5 % si Precio Ref. > Bs200.000). |
| **3 Preliminar** | Subsanabilidad y causales de descalificación; estado **CONTINÚA / DESCALIFICA** con la justificación normativa. Decisión motivada manual con bitácora. |
| **4 Económica y técnica** | Corrección aritmética (prevalece el precio unitario), error > 2 %, numeral vs. literal, márgenes de preferencia, precio ajustado. **Cruce EE.TT. ↔ propuesta** punto por punto (CUMPLE/NO CUMPLE, mejoras beneficiosas) y puntaje C-2. |
| **5 Recomendación** | Puntajes por método y orden de prelación → **ADJUDICACIÓN** (monto y plazo) o **DECLARATORIA DESIERTA** (Art. 27: causales a, b, c). |
| **6 Informes** | `.docx` (Antecedentes … Recomendación + firmas) y `.xlsx` (V-1, Económica, V-2/V-3, Resumen) con **fórmulas vivas**. El informe final cierra el proceso; se versiona y se guarda su SHA-256. |

## Pruebas
```bash
python -m pytest -q          # 34 pruebas: motor, PDF, BD cifrada, roles, flujo completo, UI offscreen
```
Incluye una prueba que **recalcula el Excel con LibreOffice** (si está instalado) y compara cada puntaje/orden con el motor.

## Seguridad
* Base de datos ilegible sin la clave (AES-256-GCM, clave `scrypt`); cualquier modificación del archivo se detecta.
* Contraseñas PBKDF2-SHA256 (600 000 it.), política mínima, bloqueo 10 min tras 5 intentos, roles con separación de funciones.
* Bitácora de auditoría con **hash encadenado**; visor que verifica su integridad.
* **La clave de la base de datos no se puede recuperar.** Use *Archivo ▸ Respaldo* (copia cifrada) y guarde la clave en un lugar seguro.

## Límites y puntos que debe validar antes de usarlo en un proceso real
Esto es una herramienta de apoyo; **la responsabilidad de la calificación es de la Comisión / Responsable de Evaluación**.

1. **Parámetros normativos a confirmar con el DBC vigente de cada proceso.** Los factores 0,95 (Empresa nacional – Obras) y 0,90 (BPM – Medicamentos) vienen de la especificación del proyecto;
   los de MyPES/OECAS/APP y Producción nacional (0,80) son **provisionales** (la app los marca y exige confirmarlos). También conviene revisar: el significado de los sufijos A-2a/b/c/d,
   la denominación de B-3/A-6, qué omisiones son subsanables, y el umbral técnico (70/100) de consultoría. Todo es editable por proceso (Paso 1 ▸ *Márgenes*, *Formularios*) o en `anpe/rules/catalogo.py`.
2. **La extracción de PDF es una ayuda, no un oráculo.** Los DBC y propuestas reales varían en formato; la app muestra lo detectado y pide confirmación. Los PDF escaneados dependen de la calidad del OCR.
3. **El cruce técnico es heurístico** (coincidencia de términos + comparación numérica con conversión de unidades). Presenta evidencia y confianza; nada se marca sin confirmación (≥ 60 % se acepta en lote, el resto queda PENDIENTE).
4. **Firma digital:** la app detecta firmas PAdES embebidas pero **no valida la cadena de confianza**; la validación se hace en `validar.firmadigital.bo`.
5. La subasta electrónica (Bienes) y los criterios de desempate por sorteo se señalan pero **no se simulan**.
6. Interfaz verificada en modo *offscreen* y el ejecutable verificado con el autodiagnóstico en Linux; **la compilación en Windows (`build_exe.bat`) no pudo probarse en este entorno**.

## Estructura
```
main.py                     punto de entrada (--selftest)
anpe/rules/catalogo.py      9 modelos DBC como datos     anpe/rules/engine.py   motor D.S. 0181
anpe/pdf/                   extractor (OCR, firmas), dbc_parser, propuesta_parser, cruce
anpe/db/                    schema.sql, securedb.py (cifrado)     anpe/seguridad.py   roles, login, bitácora
anpe/servicios.py           casos de uso     anpe/reports/{word,excel}.py   entregables     anpe/ui/   interfaz
tests/  docs/  scripts/generar_matriz.py  anpe.spec  build_exe.bat
```

## Instalador directo para Windows y manual

- **Instalador:** `instalador/construir_instalador.sh` compila (NSIS) `instalador/dist/EvaluadorANPE-Setup-1.0.0.exe`, autocontenido (Python 3.12 privado, dependencias offline, runtime VC++). Instala por usuario, con `/S` para modo silencioso. Los binarios (`instalador/payload/`, `stage/`, `dist/`) no se versionan; el script los descarga/reconstruye.
- **Manual de Implantación y Pruebas:** `docs/Manual_Implantacion_y_Pruebas.docx` y `.pdf` (generados con `scripts/generar_manual.py`; capturas con `scripts/capturas.py`). Incluye plan de pruebas IN/CP/SG, resultados de las 34 pruebas automáticas y acta de aceptación.
- **Datos de ejemplo:** `ejemplos/Bienes_CPTC/` (resultado esperado: ADJUDICACIÓN a TECNOLOGÍA ANDINA S.R.L. por Bs 140.000,00).
- Limitación: el instalador se compiló en Linux; su ejecución en Windows debe validarse con las pruebas IN del manual.
