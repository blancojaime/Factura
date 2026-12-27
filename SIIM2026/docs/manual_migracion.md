# 1. Para qué sirve

SIIM 2026 puede **restaurar la base de datos del SIIM antiguo** (Visual FoxPro, archivos `SAT*.DBF`) para continuar trabajando con toda la historia del municipio: padrón, bienes, liquidaciones, pagos, otros ingresos y tablas. No hace falta que el SIIM antiguo esté instalado ni que funcione en Windows 11: el sistema lee directamente los archivos del respaldo.

> **Caso real probado.** Se probó con el respaldo de un municipio (31 457 contribuyentes, 295 549 liquidaciones, 74 383 formularios de caja). La importación tarda **unos 15 segundos** en una computadora común y la base de datos resultante pasa la verificación de integridad.

# 2. Qué se migra y qué no

| Se migra | Detalle |
|---|---|
| Municipio y parámetros | Nombre, código INE, rango de gestiones, tasa de interés, costo de reposición de formulario |
| Zonas y barrios | Se reemplazan los de ejemplo |
| Cotizaciones | Dólar y UFV de todos los días registrados (tipo de día hábil/feriado) |
| Tablas base | Material en vías, construcción por zona, departamentos, depreciación, escalas IPBI e IPVA, valores de vehículos, topes y PUA de patentes, fechas de vencimiento (IPBI, IPVA, patentes) |
| Padrón | Contribuyentes (mismo número PMC), inmuebles, vehículos y actividades económicas |
| Clasificador de recursos | Rubros y subniveles de «Otros ingresos» |
| Liquidaciones y pagos | IPBI, IPVA y patentes de todas las gestiones, con sus pagos (fecha, cajero, descuentos, mantenimiento de valor, intereses y multas) |
| Otros ingresos | Formularios únicos de caja (FUC) con su detalle y estado |
| Usuarios | Se crean **desactivados**, con clave nueva obligatoria |

| No se migra | Motivo |
|---|---|
| Rectificatorias (`SATREC*`) y planes de pago (`SATPLAN`) | Estructura distinta; son pocos registros. Consérvelos en el respaldo original |
| Bitácora antigua (`SATTROL`) | Se conserva el archivo original; SIIM 2026 inicia su propia bitácora |
| Contraseñas | Estaban codificadas con un método propio del sistema antiguo; por seguridad se asignan claves nuevas |
| Tabla zona‑superficie de patentes (`SATPORCE`) | La base antigua no trae los rangos de superficie |

Las liquidaciones históricas se importan **tal como estaban** (no se recalculan): lo pagado sigue siendo lo pagado.

# 3. Requisitos

1. SIIM 2026 **versión 1.1.0 o posterior**, instalado en una instalación **nueva**: sin contribuyentes ni liquidaciones. (Si ya registró datos o cargó los de demostración, el sistema se niega a importar para no mezclar información.)
2. Ingresar con el usuario **administrador**.
3. El respaldo del SIIM antiguo: un archivo **.ZIP** (puede venir un ZIP dentro de otro) o la carpeta `DATA` con los archivos `SATNOMBR.DBF`, `SATINMUS.DBF`, etc.
4. Unos 500 MB libres por cada 100 MB del respaldo (la base resultante suele pesar 5 a 6 veces menos que los DBF).

# 4. Procedimiento paso a paso

1. Instale y active SIIM 2026 (ver Manual de Implementación y Manual de Licencias) y cree el administrador.
2. Vaya a **Utilitarios ▸ Restaurar SIIM antiguo**.
3. Presione **Analizar respaldo (no graba)…** y elija el `.ZIP`. Verá cuántos registros tiene cada tabla del respaldo. Con esto confirma que el archivo es el correcto sin modificar nada.
4. Presione **Restaurar respaldo del SIIM antiguo…**, elija el `.ZIP` y confirme. El sistema crea antes un respaldo de seguridad y muestra una barra de avance. **No cierre el programa** durante el proceso.
5. Al terminar aparece el **informe de migración** (también se guarda como `informe_migracion_siim_antiguo.txt` en la carpeta de reportes) con el resumen, los avisos y los supuestos de traducción.

![Resultado de la restauración del SIIM antiguo](img/migracion_resultado.png){w=165}

6. Cierre y vuelva a abrir el sistema. El panel de inicio ya muestra los contribuyentes y los bienes migrados.

# 5. Verificación después de migrar (lista de control)

| N.º | Verifique | Dónde |
|---|---|---|
| 1 | Los totales del informe coinciden con el análisis previo (ver la tabla de abajo) | Informe de migración |
| 2 | Cantidad de contribuyentes, inmuebles y vehículos coincide con el SIIM antiguo | Panel de inicio / Reportes ▸ Estadísticas |
| 3 | Recaudación de un año conocido (por ejemplo 2018) coincide con el reporte del SIIM antiguo | Reportes ▸ Recaudación mensual/anual |
| 4 | Cuenta corriente de 3 contribuyentes elegidos al azar | Padrón ▸ Cuenta corriente |
| 5 | Una muestra de **vehículos**: tipo, procedencia y cilindrada | Padrón ▸ F‑027 ▸ Vehículos |
| 6 | Tasa de interés vigente (Mantenimiento ▸ Generales ▸ Tasa de interés) | Mantenimiento |
| 7 | Usuarios: active a cada persona y asígnele una clave | Mantenimiento ▸ Usuarios |
| 8 | Cargue cotizaciones del dólar y UFV hasta hoy | Mantenimiento ▸ Generales |
| 9 | Cargue las **tablas de la gestión vigente** de IPBI e IPVA (la base antigua sólo trae valores hasta cierta gestión) | Mantenimiento ▸ Tablas |

## 5.1 Ejemplo: caso real probado

| Concepto | Base antigua | SIIM 2026 | Observación |
|---|---|---|---|
| Contribuyentes | 31 457 | 31 457 | 31 439 activos y 18 incompletos |
| Inmuebles | 48 007 | 48 007 | 41 892 activos |
| Vehículos | 164 | 164 | 160 activos |
| Actividades económicas | 2 | 2 | |
| Liquidaciones (IPBI + IPVA + patentes) | 295 553 | 295 549 | 4 se omiten: no tienen contribuyente o gestión válidos |
| Liquidaciones pendientes de pago | ≈ 20 045 | 20 042 | |
| Pagos importados | — | 275 507 | Bs 4 618 455 en total |
| Formularios únicos de caja | 74 396 | 74 383 | 13 con número de transacción repetido |
| Detalle de FUC | 188 256 | 180 944 | Sólo líneas de FUC existentes |
| Cotizaciones dólar/UFV | 13 721 | 13 720 | Se omite 1 fila sin fecha |
| Usuarios | 10 | 6 | Se omite el usuario «SIIM» y los repetidos; quedan desactivados |

Los avisos del informe indicaron que las tablas de **IPBI** traían datos hasta la gestión **2010** y las de **IPVA** hasta **1999**: para liquidar gestiones posteriores hay que cargar las tablas vigentes (Mantenimiento ▸ Tablas IPBI/IPVA o importar desde Excel).

# 6. Traducción de códigos (supuestos)

El sistema antiguo guardaba muchos datos como códigos numéricos. SIIM 2026 los traduce según el Manual del SIIM 98; el código original se conserva en el campo `legacy` de cada registro para poder auditarlo.

{{SUPUESTOS}}

> Verifique una muestra de **vehículos** (tipo y procedencia) y de **exenciones**: son los códigos que el Manual del SIIM no detalla completamente. Si un código estuviera mal traducido se corrige con una sola consulta, sin volver a importar.

# 7. Solución de problemas

| Mensaje | Causa | Solución |
|---|---|---|
| «No se encontró SATNOMBR.DBF…» | El ZIP o la carpeta no es la base del SIIM antiguo, o contiene otra versión | Elija el ZIP que contiene los archivos `SAT*.DBF` (puede estar dentro de otro ZIP) |
| «Esta instalación ya tiene datos…» | Se registraron datos o se cargó la demostración | Use una instalación nueva (o restaure un respaldo vacío de SIIM 2026) |
| «Sólo el administrador puede restaurar…» | Rol insuficiente | Ingrese con el administrador |
| «Falta valor de Material en vías… gestión 2019» | Las tablas de esa gestión no existían en la base antigua | Cargue las tablas vigentes en Mantenimiento ▸ Tablas IPBI |
| No se puede cobrar: «cargue las cotizaciones hasta…» | La última UFV importada es anterior a hoy | Cargue las cotizaciones recientes |
| La importación se interrumpió | Corte de luz o cierre del programa | No quedan datos a medias (operación atómica): reabra, y repita en una instalación nueva |

# 8. Seguridad y privacidad

- El respaldo del SIIM antiguo contiene **datos personales** de los contribuyentes: guárdelo cifrado o en un medio de acceso restringido y elimine las copias innecesarias.
- La importación **no modifica** el respaldo original ni lo envía a ningún lugar.
- Las cuentas antiguas quedan desactivadas hasta que el administrador las active con una clave nueva.
