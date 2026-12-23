# JB-Personal — Gestión de Personal y Asistencia Municipal (Bolivia)

![JB](frontend/img/logo.jpg)

Sistema para Gobiernos Autónomos Municipales: personal permanente, eventual y consultores en línea; importación de relojes biométricos de **distintas marcas**, motor de asistencia, permisos con boleta PDF, instructivos con cite correlativo, planillas, informe `.docx`, consolidado para la UAI/CGE (`.txt/.csv` y `.xlsx`), respaldos cifrados y **activación por licencia**.

## Novedades de la versión 1.4.0
* **Personal se carga con el Reporte de Personal del SIGEP (Excel)**, en lugar de la plantilla manual. El sistema lo lee como registro de movimientos (alta, modificación, baja, contrato, adenda, rescisión), descarta lo ANULADO/ELIMINADO y arma el **historial de contratos de cada persona por gestión** y por **tipo de personal** (permanente, eventual, consultor en línea). Vista previa antes de guardar, selección de gestiones, resumen y filtro por gestión, reporte «Personal por gestión» (.xlsx), reimportación sin duplicados.
* **La planilla de cada mes usa el contrato vigente en ese mes** (haber, tipo de personal, altas y bajas). **Conciliación con el biométrico** en Marcaciones (personal con contrato sin marcas e IDs del reloj sin persona). Panel para poner nombre a las unidades del SIGEP. `datos_prueba/Reporte_Sigep_Personal_PRUEBA.xlsx`: reporte de prueba con la misma estructura y datos ficticios.
* La clasificación permanente/eventual no viene en el SIGEP: se infiere (sin fecha de fin o cargos electos = permanente) y debe revisarse.

## Novedades de la versión 1.3.3
* Corrige la **activación** («código inválido o alterado»): la aplicación acepta la clave de licencias vigente y la anterior; nuevo JB-Activador 1.2.0. El instalador reemplaza versiones anteriores de forma robusta (libera el puerto, abre la dirección con la versión para evitar copias viejas del navegador y avisa si responde otra versión).

## Novedades de la versión 1.3.2
* La interfaz ya no se guarda en el navegador (tras actualizar se ven los módulos nuevos sin vaciar la caché) y el menú lateral muestra la versión instalada. **JB-Activador 1.1.0** verifica que su clave coincida con la de la aplicación.

## Novedades de la versión 1.3.1
* **Ajuste a los modelos de la entidad**: contrato de consultoría individual de línea (24 cláusulas) y contratos modificatorios 1 y 2 transcritos; listas de requisitos de ítem y de consultor; datos del proceso de contratación, NIT/representante/RPA configurables; monto total por días comerciales; máximo 2 modificaciones para consultores. Personal eventual: modelo y lista base de ejemplo (no aportados).

## Novedades de la versión 1.3
* **Contratos y adendas** (personal eventual y consultores individuales en línea): datos básicos, fecha de fin calculada, codificación automática (`CT-EV-001/2026`, `CT-CIL-001/2026`, `…-AD01`), elaboración en **Word (.docx)** desde modelos con marcadores `{{VARIABLE}}`, control de vencimientos y **reporte resumen en PDF** para la Unidad Jurídica. El contrato emitido crea/amplía el contrato de planilla.
* **Archivo de documentación del personal**: lista de documentos requeridos **configurable** por categoría (ítem, eventual, consultor), carga de PDF/imagen por documento, faltantes y vencidos, **ficha individual en PDF y Word**, **informe institucional en Word** y matriz Excel.
* Datos básicos ampliados del servidor (domicilio, profesión, estado civil, teléfono, correo, nacionalidad).
* La Unidad Jurídica debe validar los textos de los modelos antes de su uso (ver manual, caps. 9 y 10).

## Novedades de la versión 1.2
1. **Módulo de Memorándums** (Designación de Cargo, Aceptación de Renuncia, Agradecimiento de Funciones): redacción desde plantillas basadas en los modelos del municipio, **PDF y Word**, escudo/membrete configurables, recepción y anulación.
2. **Control de cites:** serie única por gestión asignada al emitir, números anulados sin reutilización, números saltados visibles, continuación de numeración (ADMIN), libro de registro `.xlsx` y vista de todas las series.
3. **Efecto en el expediente:** la designación actualiza cargo y documento del contrato; la renuncia/agradecimiento registran la baja (alimentan la Planilla de Desvinculados).
4. **Coherencia verificada** entre permisos (también por horas), faltas, atrasos y multas, y todas las planillas e informes; se corrigió que un permiso sin goce por horas no descontaba. El informe Word trae el **resumen económico** y el reporte detallado los **importes en Bs**.
5. **Multas y descuentos adicionales** por servidor y mes.
6. **Consolidado de auditoría `.xlsx` ampliado** (42 columnas con toda la información de las planillas; plano: solo títulos y datos).
7. Migración automática de bases de la versión anterior, manuales con capturas y descarga en **un solo ZIP**.

## Novedades de la versión 1.1
1. **Instalador como servicio de Windows**, independiente de la sesión de usuario (`JBPersonal_Setup.exe`).
2. Nueva identidad **JB-Personal** con el logotipo e icono de Jaime Blanco.
3. Consolidado de auditoría también en **Excel plano** (solo títulos y datos).
4. **Marcaciones de cualquier marca de reloj:** autodetección, asistente de mapeo de columnas, perfiles guardados y estructura «ancha».
5. **Diseño cálido** (terracota, ámbar y crema) en la aplicación y los reportes.
6. **Planillas corregidas:** muestran a todos los empleados (los reportes de periodos abiertos se recalculan siempre).
7. **Activador externo** (`activador/`, JB-Activador): emite códigos de activación firmados por equipo; prueba de 30 días y modo solo lectura.
8. Manuales actualizados (Word, PDF y Markdown).

## Inicio rápido
```bash
cd jb-personal/backend
pip install -r requirements.txt
GAM_DATA_DIR=./data uvicorn app.main:app --port 8000      # http://127.0.0.1:8000
```
En Windows use el instalador (`desktop/JBPersonal_Setup.exe`, ver el manual). La primera vez se crea el administrador desde el navegador. Datos de prueba: `python datos_prueba/cargar_dataset.py --clave '<su clave>'`.

## Contenido
| Carpeta | Qué hay |
|---|---|
| `backend/` | API FastAPI, motor de reglas, reportes, licencia, **183 pruebas automáticas** |
| `frontend/` | Interfaz (JS puro, sin Internet) y logotipo |
| `desktop/` | Lanzador/servicio de Windows, scripts PowerShell, instalador NSIS, constructores (`build_installer.py`, `build_activador.py`) |
| `activador/` | **JB-Activador** (herramienta del emisor de licencias) |
| `db/` | DDL SQL de SQLite y PostgreSQL |
| `datos_prueba/` | Dataset de 5 servidores (CSV/DAT/XLSX) y script de carga |
| `docs/` | **`Manual_JB-Personal.docx` / `.pdf`** (manual completo con capturas) · `ARQUITECTURA.md` · `MANUAL_IMPLEMENTACION.md` · `GUIA_PRUEBAS.md` |
| `descargas/` | **`JB-Personal_v1.3.3.zip`**: instalador, manuales, hash y leeme en un solo comprimido |

## Instaladores
```bash
cd desktop
python build_installer.py --manual ../docs/Manual_JB-Personal.pdf ../docs/Manual_JB-Personal.docx   # JBPersonal_Setup.exe
python build_activador.py --clave-privada RUTA/clave_privada.pem                                    # JBActivador_Setup.exe (solo emisor)
```
Requieren Python 3.9+, NSIS (`makensis`) e Internet. **Los `.exe` no se versionan** (ni la clave privada del activador).

## Estado verificado
* 183 pruebas automáticas en verde en **SQLite y PostgreSQL 16**; cifras de liquidación contrastadas con cálculo manual.
* Interfaz recorrida con navegador automatizado (login, asistente de estructura, licencia, reportes) sin errores de JavaScript.
* Reportes `.docx`/`.xlsx` abiertos y renderizados con LibreOffice.
* **No verificado:** ejecución del instalador en Windows (se construyó en Linux) y archivos reales de Anviz/Dahua/Hikvision/Suprema. Ver `docs/ARQUITECTURA.md` §6.

> ⚠️ Los parámetros legales (descuento doble por falta, tolerancia, escalas, tasas AFP, feriados) provienen de los documentos de ejemplo y de la especificación; **deben ser validados por la Unidad Jurídica** (`docs/ARQUITECTURA.md` §5).
