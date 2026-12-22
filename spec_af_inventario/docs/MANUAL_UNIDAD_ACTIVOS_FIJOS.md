---
title: "JB-Activos — Manual de la Unidad de Activos Fijos: uso y pruebas del módulo de almacén"
subtitle: "Versión 3.0"
lang: es
---

# 1. Para qué sirve este módulo

La **Unidad de Activos Fijos** administra los activos **nuevos** que llegan a la entidad *después* (o independientemente) del inventario hecho por la empresa contratada. El módulo sigue el flujo documental habitual de la administración de bienes y servicios del Estado:

```
 PROVEEDOR ──► ① Acta de Conformidad (proveedor)
                    │
                    ▼
              ② Formulario de INGRESO a Almacenes de Activos Fijos
                    │   (se codifican los activos y se imprimen stickers; quedan «EN ALMACÉN»)
                    ▼
              ③ Formulario de SALIDA de Almacenes de Activos Fijos
                    │
                    ▼
              ④ Acta de Conformidad de ENTREGA a la Unidad Solicitante
                        (los activos pasan a «EN USO» con su código definitivo)
```

Cada documento se genera en **PDF** con logo de la entidad, número correlativo anual (`ACP-0001/2026`, `IAF-0001/2026`, `SAF-0001/2026`, `ACE-0001/2026`), tablas de ítems y cuadros de firma. Todo funciona **sin internet**.

> **Sobre los formatos.** Los modelos de documento fueron adaptados a partir de la normativa y manuales públicos (consulte las fuentes en el §9). Cada entidad puede tener formularios propios aprobados; por eso la app permite configurar el nombre de la unidad y de quien firma la entrega. Verifique con su asesor legal/de control interno si requiere ajustes de forma.

# 2. Preparación (Administrador)

1. Ingrese como **Administrador**.
2. **Configuración → pestaña Unidad AF**: active el interruptor del módulo, escriba el **nombre de la unidad**, el **responsable** (firma la entrega), su **cargo** y **Guardar**.
3. **Configuración → pestaña Usuarios**: cree el usuario de la Unidad con el rol **Unidad de Activos Fijos** (verá solo el acceso al módulo y los reportes).
4. Verifique que el **catálogo contable** tenga los auxiliares de los bienes que se recibirán (si falta uno, cree el auxiliar: el código correlativo se asigna solo).
5. Verifique en **Edificios** que exista un edificio/ambiente que sirva de **almacén** (p. ej. edificio `001 ALMACÉN CENTRAL`, ambiente `01 ALMACÉN DE ACTIVOS FIJOS`).

![Configuración de la Unidad AF](figuras/v3/g03_config.png)

# 3. Paso 1 — Acta de Conformidad del proveedor

Pantalla **Unidad de Activos Fijos → 1 · Recepción → Nueva acta de conformidad**.

![Hub de la Unidad AF](figuras/v3/g09_almacen_1.png)

| Campo | Qué escribir |
|---|---|
| Proveedor / NIT | Razón social y NIT |
| Documento de respaldo y N° | Orden de compra, contrato, factura, nota de remisión o donación |
| Fecha | Fecha de entrega |
| Unidad solicitante / Lugar de entrega | Destino previsto |
| Entrega | Nombre y C.I. de quien entrega por el proveedor |
| Comisión de recepción | Nombre y cargo de los miembros (hasta 3) |
| **Activos recibidos → Agregar** | Auxiliar (buscador), descripción/característica, marca, modelo, cantidad y costo unitario |
| Observaciones | Conformidad, garantía, etc. |

Pulse **Guardar acta y generar PDF**. El acta queda en la lista como **«Pendiente de ingreso a almacén»**.

![Acta de conformidad e ingreso (PDF)](figuras/v3/p04_almacen_a.png)

# 3A. Flujo recomendado desde la versión 3.2: activos ya codificados

El propósito principal de la Unidad es **dar continuidad** a la inventariación, codificación y registro de información de los activos fijos **nuevos** que la entidad adquiera durante la consultoría y después de ella. Por eso la **Recepción** parte de los activos que ya completaron su ficha:

1. **Inventariar y codificar** el activo nuevo (*Codificar* o *Activos → Activo*) marcando **«Nueva adquisición (por ingresar a almacén)»**. Recibe su código y su sticker como cualquier activo.
2. **Completar la ficha técnica con fotos** (estado, características, costo, al menos una fotografía).
3. En **Recepción → Por recepcionar** aparecen los activos nuevos: los que tienen ficha y fotos dicen *listo para conformidad*; los demás indican qué les falta y no se pueden marcar.
4. Marque los listos → **Recepcionar** → complete proveedor, documento de respaldo y comisión → **Generar acta de conformidad e ingreso**. Se emiten en un solo paso:
   * el **Acta de Conformidad de Entrega (proveedor)** con los códigos de los activos;
   * el **Formulario de Ingreso a Almacenes** con el **código ya asignado** (no se recodifica; el sticker pegado sigue valiendo).
5. Los activos quedan **EN ALMACÉN** y el ingreso se registra en el **Kardex**.
6. Cuando la unidad solicitante pide el activo: pestaña **Almacén** → marque → **Entregar** → se emiten el **Formulario de Salida** (con el código del activo que sale) y el **Acta de Conformidad de la unidad solicitante**; la salida **descuenta del Kardex**.

![Recepción de activos codificados](figuras/v32/11a_almacen_recepcion.png)

![Kardex por auxiliar contable](figuras/v32/11f_kardex.png)

La **«Acta directa»** (secciones 3 y 4) sigue disponible para bienes que llegan sin haber sido inventariados: allí el sistema codifica al registrar el ingreso.

## Kardex por auxiliar contable

Pestaña **Kardex** (móvil) / **3 · Kardex** (web). Muestra, por cada auxiliar contable (código = cuenta + auxiliar, por ejemplo `01002 · SILLAS`):

| Columna | Contenido |
|---|---|
| Fecha / Documento | Fecha y número del formulario de ingreso (`IAF-…`) o de salida (`SAF-…`) |
| Detalle | Proveedor (ingreso) o unidad solicitante (salida) |
| Códigos de activo | Los códigos de cada activo que entra o sale |
| Entra / Sale / Saldo | Control de **cantidad** con saldo acumulado |
| Entrada / Salida / Saldo Bs | Control de **valor** (cantidad × costo unitario) |

El botón **Kardex PDF** emite el documento **«Kardex de Activos Fijos por Auxiliar Contable»** (hoja horizontal, una tabla por auxiliar, con firmas del responsable de almacén y del jefe de la unidad). El Kardex se calcula con los formularios de ingreso y de salida: no se digita.


# 4. Paso 2 — Ingreso a almacén

1. En la lista de actas, menú ⋮ de la que corresponda → **Registrar ingreso a almacén**.
2. Elija **edificio** y **ambiente** donde quedan los activos mientras estén en almacén → **Registrar ingreso**.
3. La app **codifica automáticamente** cada unidad (cantidad × auxiliar) con el código `EDIF-AMB-CTAAUX-CORR` (p. ej. `001-09-01002-06`), los crea con situación **EN ALMACÉN** y estado **NUEVO**, y genera el **Formulario de Ingreso a Almacenes de Activos Fijos**.
4. Imprima los **stickers** (*Etiquetas*) y péguelos en los bienes.

El acta pasa a **«Ingresada a almacén»** y ya no puede eliminarse.

# 5. Paso 3 — Salida de almacén y entrega

Pestaña **Almacén**:

![En almacén y entrega](figuras/v3/g10_almacen_2.png)

1. Marque los activos que salen (puede buscar por código o descripción) → **Entregar (N)**.
2. Complete: **Unidad solicitante**, N°/referencia de la solicitud, **Recibe** (nombre) y **cargo**, y el **destino** (edificio y ambiente definitivos). Observaciones.
3. **Registrar salida y generar documentos**.
4. La app:
   * Cambia la situación a **EN USO**.
   * Si el destino es otro edificio/ambiente, **recodifica** cada activo con el correlativo que corresponde en su nuevo ambiente (hay que **reimprimir el sticker**; el código anterior queda como referencia).
   * Genera el **Formulario de Salida de Almacenes de Activos Fijos** y el **Acta de Conformidad de Entrega a la Unidad Solicitante** (con firmas del responsable de la unidad y de quien recibe).

![Salida y acta de entrega (PDF)](figuras/v3/p05_almacen_b.png)

# 6. Paso 4 — Documentos y reimpresión

Pestaña **Documentos**: lista de todos los documentos emitidos con su número y fecha. Toque uno para **abrir/compartir el PDF** nuevamente (se regenera con los datos guardados).

Desde *Fichas de activos* los activos entregados aparecen con su código definitivo y pueden completarse (fotos, estado, ficha técnica) igual que el resto.

# 7. Guion de pruebas (con resultados esperados)

Use datos de prueba; luego puede borrarlos restaurando un respaldo.

| N.º | Acción | Resultado esperado | ✔ |
|---|---|---|---|
| 1 | Ingresar como Administrador → Configuración → Unidad AF: activar y guardar | Mensaje «Unidad de Activos Fijos guardada»; en el inicio aparece el mosaico del módulo | |
| 2 | Crear usuario `almacen1` con rol Unidad de Activos Fijos; salir e ingresar con él | Solo ve el módulo de almacén y reportes; no ve Configuración ni Usuarios | |
| 3 | Nueva acta: proveedor «COMERCIAL PRUEBA», NIT, orden de compra N.º 15, 3 comisión | Se guarda; el PDF muestra `ACP-0001/<año>` | |
| 4 | Agregar 5 SILLAS (Bs 350) y 2 ESCRITORIOS (Bs 1.200) | Total Bs 4.150,00 en el formulario y en el PDF | |
| 5 | Intentar guardar sin proveedor o sin ítems | La app lo impide con un aviso | |
| 6 | Registrar ingreso en `001/01` | Se generan 7 activos EN ALMACÉN con correlativos `01…05` (sillas) y `01…02` (escritorios); PDF `IAF-0001/<año>` | |
| 7 | Verificar que el acta ya no se puede eliminar | Opción «Eliminar acta» ausente | |
| 8 | Pestaña En almacén: marcar 3 sillas → Entregar a «DIRECCIÓN ADMINISTRATIVA», recibe «Juan Pérez», destino otro ambiente | Se generan `SAF-0001/<año>` y `ACE-0001/<año>`; las sillas pasan a EN USO con **nuevos códigos** del ambiente de destino | |
| 9 | Ver En almacén | Quedan 4 activos (2 sillas, 2 escritorios) | |
| 10 | Pestaña Documentos | 4 documentos listados; cada PDF se abre y comparte | |
| 11 | Entregar 1 activo al **mismo** ambiente donde está | Conserva su código; solo cambia a EN USO | |
| 12 | Reporte de Asignación del edificio de destino | Cuenta las 3 sillas entregadas | |
| 13 | Anular un activo ya con sticker (ver manual de usuario §5.3) | Queda ANULADO y no aparece en «En almacén» | |
| 14 | Crear respaldo y restaurarlo | Documentos y activos del módulo se conservan | |

**Criterio de aceptación:** pruebas 3, 6, 8 y 10 en OK.

# 8. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| No aparece el módulo en el inicio | Módulo desactivado o usuario sin permiso | Admin: Configuración → Unidad AF, activar; revisar el rol del usuario |
| No encuentro el auxiliar del bien | No está en el catálogo | Cree el auxiliar (botón «Nuevo auxiliar»); el código se asigna solo |
| No hay edificio de destino | Falta registrar edificios/ambientes | Edificios y ambientes → crear |
| Los códigos cambiaron al entregar | Destino distinto al almacén | Es lo esperado: reimprima los stickers |
| El PDF sale sin logo | No se cargó el logo de la entidad | Configuración → Entidad |

# 9. Fuentes consultadas para los modelos

* AGETIC, *Manual de Procedimientos de Activos Fijos*: <https://agetic.gob.bo/sites/default/files/2025-02/MANUAL-DE-PROCEDIMIENTOS-ACTIVOS-FIJOS-firmado-firmado-firmado-firmado.pdf>
* AGETIC, *Manual de Uso de Documentos Digitales (llenado de plantillas)*: <https://agetic.gob.bo/sites/default/files/2025-02/Manual%20de%20Uso%20de%20Documentos%20Digitales%20%28Llenado%20de%20Plantillas%29.pdf>
* Normas Básicas del Sistema de Administración de Bienes y Servicios (DS N.º 0181): <https://asfi.gob.bo/images/ASFI/DOCS/TRANSPARENCIA/Contrataciones_SABS/NB-SABS_DS_N_0181.pdf>
