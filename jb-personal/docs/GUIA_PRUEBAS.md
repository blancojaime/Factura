# JB-Personal — Guía de pruebas con casos reales

Resumen para GitHub; la guía completa (con lista de aceptación) está en `Manual_JB-Personal.docx/.pdf` capítulo 9.

Dataset **ficticio** de **octubre de 2026** (22 días hábiles, sin feriados). Se regenera con `python datos_prueba/generar_dataset.py`.

| Archivo (`datos_prueba/`) | Uso |
|---|---|
| `personal.csv` | 5 servidores: 2 permanentes, 2 eventuales, 1 consultor en línea |
| `biometrico_octubre_2026.csv` / `.dat` / `.xlsx` | Las mismas 408 marcas en 3 formatos |
| `permisos_octubre_2026.csv` | 6 permisos (5 aprobados + 1 pendiente) |
| `cargar_dataset.py` | Carga todo por la API y descarga los reportes (`--url http://127.0.0.1:8765`) |

## Escenarios (jornada 08:00‑12:00 / 14:30‑18:30, tolerancia 10 min, grave > 30 min)
| Servidor | Modalidad / haber | Incidencias |
|---|---|---|
| 1001 Mamani Quispe Juan Carlos | Permanente 6.000 | 06/10 08:12 (12) · 20/10 14:48 (18) · 14/10 omisión de salida |
| 1002 Vargas Rojas María Elena | Permanente 4.500 | 02/10 08:25 (25) · 07/10 08:45 (45 grave) · 15/10 falta |
| 2001 Choque Condori Luis Alberto | Eventual 3.800 | 12‑13/10 licencia médica · 21/10 permiso 08‑10 y llega 10:05 · 28/10 media falta |
| 2002 Flores Apaza Carla Andrea | Eventual 3.500 (alta 01/10) | 09/10 sin goce · 14/10 14:52 (22) · 22/10 omisión de entrada |
| 3001 Salazar Copa Miguel Ángel | Consultor 7.000 (concluye 30/10) | 08/10 y 19/10 justificados con fiscal · 13/10 08:50 (50 grave) · 27/10 permiso pendiente |

## Procedimiento
1. Crear administrador; completar *Configuración*; activar o usar la prueba de 30 días.
2. *Personal → Importar* `personal.csv` (5 creados). *Marcaciones → Importar* el `.dat` (408 nuevas); el `.csv` después: 0 nuevas / 408 duplicadas.
3. Registrar los 6 permisos. *Reportes* → octubre 2026 (se recalculan solos).

## Resultados esperados (calculados a mano)
| Servidor | Faltas | Min. | Días desc. | Ganado | AFP | Desc. asist. | **Líquido** |
|---|---|---|---|---|---|---|---|
| 1001 Mamani | 0 | 30 | 0 | 6.000,00 | 762,60 | 0,00 | **5.237,40** |
| 1002 Vargas | 1 | 70 | 2,5 | 4.500,00 | 571,95 | 375,00 | **3.553,05** |
| 2001 Choque | 0,5 | 0 | 1 | 3.800,00 | 482,98 | 126,67 | **3.190,35** |
| 2002 Flores | 0 | 22 | 1 | 3.500,00 | 444,85 | 116,67 | **2.938,48** |
| 3001 Salazar | 1 | 50 | 2 | 7.000,00 | 0,00 | 466,66 | **6.533,34** |
| **Total** | | | | **24.800,00** | **2.262,38** | **1.085,00** | **21.452,62** |

**Reportes:** (1) informe `.docx`: 5 servidores / 110 días-hombre, regular 94 días (85,45 %), atrasos 4 (172 min), licencias 2 / 3 días, **permisos por horas 1 / 2 h**, faltas 3 / 2,5 días y **resumen económico** (faltas 660,00 · atrasos 75,00 · permisos sin goce y exceso de consultor 350,00 · total descuentos 3.347,38 · líquido 21.452,62); (2) Nuevo personal: Flores; (3) Desvinculados: Salazar (30/10, conclusión de contrato); (4) Planilla de sueldos con **los 5 empleados**: Permanentes 10.500,00 / 8.790,45, Eventuales 7.300,00 / 6.128,83, Consultores 7.000,00 / 6.533,34, total 24.800,00 / 21.452,62; (5) detallado con importes por servidor: 154 filas de detalle, **17** imputaciones (incluye 1 permiso por horas); (6a) consolidado `.txt` UTF‑8 (5 filas, tabulador) y (6b) **`.xlsx` plano ampliado** (fila 1 = **42 títulos** con toda la información de las planillas + 5 filas, sin formato ni fórmulas).

## Estructuras de reloj (marcaciones)
| Archivo | Esperado |
|---|---|
| ZKTeco ATTLOG `.dat` | Autodetectado, 408 marcas |
| CSV con `Employee ID, Name, Authentication Date and Time` / `Person ID, Name, Time` / `No; Nombre; Fecha/Hora` | Autodetectado |
| `Cod|Dia|E1|S1|E2|S2` (cabeceras desconocidas) | Requiere *Analizar estructura*: «varias horas por fila», ID = col 1, fecha = col 2, horas = col 3‑6, cabecera = fila 1 → perfil guardado |
| Excel con título, hoja «Resumen» y hoja «Marcaciones» (cabecera fila 3) | Detecta hoja y fila |

## Pruebas negativas y de control
Permiso de consultor sin fiscal → rechazado · reimportar el mismo archivo → rechazado · mes sin personal → error claro · personal cargado **después** de procesar → la planilla lo incluye · periodo cerrado → bloqueado · `UPDATE`/`DELETE` de la bitácora o `UPDATE` de marcas → rechazado por la base · respaldo alterado/hash/contraseña incorrectos → no restaura · código de activación de otro equipo/vencido/alterado → rechazado · prueba vencida → escrituras y reportes con error 402, consultas y respaldos funcionan · usuario CONSULTA → 403 · nombre `=HYPERLINK(...)` → texto en Excel.

## Memorándums, cites y multas
| Acción | Esperado |
|---|---|
| Redactar los 3 tipos desde plantilla | Cargo en mayúsculas, fechas en palabras, decreto, plazos (3 días hábiles / 30 días calendario); sin `{variable}` sin resolver |
| Emitir dos memorándums de distinto tipo | Cites `PREFIJO/N°001/2026`, `…/N°002/2026` (serie única, número asignado al emitir) |
| Editar/eliminar uno emitido | Error 409 (inalterable) |
| Emitir con `[COMPLETAR: …]` pendiente | Error; no consume número |
| Aceptación de renuncia con «registrar la baja» | Contrato con baja y causal Renuncia; el cite queda como documento; sale en Desvinculados (días e importe proporcionales) |
| Anular (motivo ≥ 10 caracteres) | ANULADO, baja revertida, el siguiente cite es +1 |
| Fijar próximo número adelante / atrás / sin ser ADMIN | Adelante: saltados visibles · atrás: error · 403 |
| Emitir con baja en periodo cerrado | Error y **no se consume** el número |
| Multa de Bs 150 | Líquido −150 en planilla, informe, detallado y auditoría; anular restituye |

## Coherencia (mes junio/2019, valores calculados a mano)
A (permanente 6.000: 1 falta, 52 min, 2 h sin goce, multa 150) → **4.637,40** · B (eventual 3.000: ½ falta, 1 día sin goce, 2 días de licencia) → **2.418,70** · C (consultora 7.000: 1 falta, 2 días + 2 h justificados) → **6.475,00** · D (alta 17/06, 4.500) → **1.533,09** · E (baja 14/06, 5.000) → **2.036,76**. La suite verifica que planillas, reporte detallado, consolidado `.txt/.xlsx` e informe Word coincidan con la liquidación.

Automáticas: `cd backend && python -m pytest tests -q` → **183 pruebas** (SQLite y PostgreSQL 16).


## Contratos, adendas y archivo (v1.3)
Automáticas (`tests/test_zy_contratos.py`, `tests/test_zz_archivo.py`, migración v1.2→v1.3):
fechas de fin (fin de mes, bisiesto, días), monto en letras, códigos CT-EV/CT-CIL/AD01…, no reutilización de números anulados, efecto en planilla (marzo/2027: ingreso el 15 → 16 días), modelos .docx propios (marcadores partidos en varios runs, `[COMPLETAR]`), reporte PDF resumen, vencimientos, carga de archivos (rechazo de ejecutables renombrados, vacíos, >10 MB), estados VENCIDO/POR_VENCER/NO_APLICA, reportes PDF/Word/Excel, roles 403, bitácora íntegra y bloqueo por licencia.
Manuales: capítulo 14.4c del manual Word/PDF.


## Pruebas del reporte SIGEP (v1.4)
Use `datos_prueba/Reporte_Sigep_Personal_PRUEBA.xlsx` (ficticio). Analizar → 63 filas, 62 válidas, 19 personas, 40 vigencias (2024: 9 · 2025: 18 · 2026: 19). Importar todo y reimportar → 0 nuevos, sin duplicados. C.I. `9200099-1S` → complemento 1S. Consultor con adenda continua → un contrato con el fin ampliado. Excel ajeno → error «No parece un Reporte de Personal del SIGEP».
