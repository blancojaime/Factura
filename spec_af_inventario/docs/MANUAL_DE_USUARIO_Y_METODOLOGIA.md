---
title: "SPEC-AF Inventario — Manual de usuario y metodología de inventariación y codificación"
subtitle: "Versión 2.0"
lang: es
---

# 1. Propósito

**SPEC-AF Inventario** es una aplicación para teléfonos Android/iOS que funciona **sin internet** y permite:

1. Registrar **edificios** (unidades educativas, establecimientos de salud, módulos policiales, otros) y sus **ambientes**.
2. Cargar el **plan de cuentas contable** y los **auxiliares contables** (silla, mesa, camilla…).
3. **Codificar** cada activo fijo con un código único de **hasta 15 dígitos**, presentado con separadores: `EDIF-AMB-CTA.AUX-CORRELATIVO`.
4. **Imprimir stickers** (PDF listo para imprimir) con logo, entidad, edificio, código, ambiente, auxiliar y QR.
5. Completar la **ficha** de cada activo (dimensiones, color, material, estado, marca, serie, responsable…) con **3 fotografías**.
6. Emitir el **Reporte de Asignación de Activos Fijos** (PDF y Excel) y el **Acta de Visita** (PDF).
7. Trabajar en **equipo**: varios inventariadores en un mismo edificio y **consolidar** sus bases (Excel + fotos) en una sola.

# 2. La metodología en una página

| Fase | Quién | Qué se hace | Pantalla de la app |
|---|---|---|---|
| **0. Preparación** | Coordinador | Configura entidad, logo y codificación; carga el catálogo contable; registra el edificio y sus ambientes; reparte los ambientes | Configuración · Catálogo · Edificios · Paquetes |
| **1. Codificar** | Cada inventariador, en su ambiente | Elige el ambiente, indica **qué tipos de activo hay y cuántos**; la app asigna cuenta y correlativo y genera los códigos | 3 · Codificar ambiente |
| **1b. Etiquetar** | Inventariador | Imprime los stickers, los pega en cada activo | 4 · Etiquetas |
| **2. Ficha y fotos** | Inventariador | Identifica cada activo por su sticker; registra dimensiones, color, material, estado, etc. y toma **3 fotografías** | 5 · Fichas de activos |
| **3. Cierre del edificio** | Inventariador / Coordinador | Reporte de asignación (control de cantidades), acta de visita firmada, paquete de resultados | 6 · Reportes y actas · 7 · Paquetes |
| **4. Consolidación** | Coordinador | Importa los paquetes de todos los inventariadores en una sola base y la exporta a Excel | 7 · Paquetes · Exportar |

**Regla de oro:** *un ambiente = un inventariador.* Así los códigos de cada equipo nunca chocan entre sí.

# 3. El código del activo

## 3.1 Estructura

```
   EDIFICIO - AMBIENTE - CUENTA . AUXILIAR - CORRELATIVO
     025    -   02     -  35    .   021    -   00001
```

* Cada segmento se rellena con **ceros a la izquierda** según su longitud configurada.
* Los **guiones y el punto son solo de presentación** (sticker, QR, pantallas y Excel). El código almacenado (columna `CODIGO_15` del Excel) **no los lleva** y tiene como máximo **15 dígitos**.
* El **correlativo reinicia en 1** para cada combinación *edificio + ambiente + cuenta + auxiliar*.
* El auxiliar determina la cuenta: al elegir "SILLAS" la app ya sabe a qué cuenta contable pertenece.

## 3.2 Longitudes

Por defecto: edificio 3 · ambiente 2 · cuenta 2 · auxiliar 3 · correlativo 5 = **15 dígitos**
(ejemplo `025-02-35.021-00001`). Si prefiere códigos más cortos, por ejemplo 3-2-2-2-2 (ejemplo
`025-02-35.21-01`), cámbielas en **Configuración → Codificación**; la suma nunca puede pasar de 15 y
la app bloquea el guardado si se excede.

> **Importante:** defina las longitudes **antes** de codificar y use **la misma configuración en todos los teléfonos**. Cambiarlas después no modifica los stickers ya pegados.

# 4. Fase 0 — Preparación (Coordinador)

## 4.1 Pantalla de inicio

![Pantalla de inicio: contadores y los 7 pasos de la metodología](figuras/f01_inicio.png)

Los botones están numerados en el orden de trabajo.

## 4.2 Configuración de la entidad, logo, codificación y equipo

Menú **Configuración** (tres pestañas):

![Configuración: Entidad, Codificación y Equipo](figuras/f02_config.png)

**Pestaña Entidad**

1. **Nombre de la entidad**: p. ej. *Gobierno Autónomo Municipal de Sorata*. Se imprime en cada sticker y en los reportes.
2. **Sigla**: p. ej. *GAMS*. Se imprime en vertical, sobre una franja verde, junto al logo.
3. **Logo de la entidad**: pulse *Galería* (o *Cámara*) y elija la imagen. Se recomienda PNG con fondo transparente.
4. **Empresa ejecutora**, su **logo**, el **título del servicio** y el **pie de página** (dirección, correo, celular) alimentan el **Acta de Visita**.
5. Pulse **Guardar entidad**.

**Pestaña Codificación:** ajuste las longitudes (+/−). Se muestra el total y un ejemplo del código; si la suma pasa de 15 el botón *Guardar* se desactiva.

**Pestaña Equipo:** cada teléfono debe tener su **código de inventariador** (`INV1`, `INV2`, `INV3`…) y su nombre. Ese código se incluye en el nombre de las fotos, en el identificador interno de cada activo y en los paquetes, y permite saber quién registró qué. Aquí también se define la **hoja de etiquetas** (por defecto 3 columnas × 8 filas = 24 stickers por hoja A4).

## 4.3 Edificios y ambientes

![Edificios, formulario de edificio y ambientes](figuras/f03_edificios.png)

1. **1 · Edificios y ambientes → Edificio**: el código se sugiere solo (`001`, `002`…); también puede ingresar el que use la entidad (p. ej. `105`). Complete descripción, sector, dirección, responsable y cargo; capture el **GPS** (📍) y las fotos del edificio y del acta.
2. Toque el edificio y agregue sus **ambientes** (`01`, `02`… se sugieren solos). Opcionalmente indique el **responsable del ambiente**: sale en el acta de visita.

## 4.4 Catálogo contable

![Catálogo: cuentas con sus auxiliares](figuras/f04_catalogo.png)

* Menú **⬆ → Importar Plan de Cuentas (.xlsx)** con las columnas `cod_cta, partida, descripcion_partida, cuenta, descripcion_cuenta`.
* Menú **⬆ → Importar Auxiliares (.xlsx)** con `cod_cta, cod_aux, des_auxiliar`. Importe **primero** las cuentas.
* También puede agregar cuentas y auxiliares a mano (botones **Cuenta** y **Auxiliar**).
* Reimportar no duplica: actualiza por código. Los archivos de ejemplo están en `docs/ejemplos/`.

## 4.5 Reparto del trabajo: paquetes de trabajo

Con el edificio, los ambientes y el catálogo listos, el coordinador **crea un paquete de trabajo por inventariador**:

1. **7 · Paquetes y consolidación**.
2. Elija el **edificio** y marque **solo los ambientes** que corresponden a ese inventariador.
3. **Crear paquete de trabajo** → comparta el ZIP (WhatsApp, Bluetooth, cable o correo).

Cada paquete contiene el edificio, **solo** los ambientes elegidos, el catálogo contable completo, los datos de la entidad, los logos y la configuración de codificación. **No incluye activos.**

![Paquetes y consolidación; Exportar y respaldo](figuras/f09_paquetes.png)

## 4.6 Instalación del paquete por cada inventariador

1. Instale la app en el teléfono y, en **Configuración → Equipo**, ponga su código (`INV1`, `INV2`…).
2. **7 · Paquetes → Importar paquetes…** y elija el ZIP recibido.
3. Se aplican la entidad, los logos y la codificación (solo si el teléfono aún no tiene activos) y se crean el edificio y su ambiente asignado. El inventariador ya puede trabajar con **exactamente los mismos códigos** que el resto del equipo.

# 5. Fase 1 — Codificar el ambiente y pegar los stickers

## 5.1 Codificar

![Codificar ambiente: elegir ambiente, buscar auxiliar y listar tipos y cantidades](figuras/f05_codificar.png)

1. **3 · Codificar ambiente**.
2. Elija **edificio** y **ambiente**.
3. Pulse **Agregar** y busque el tipo de activo (*silla, mesa, camilla…*). Al elegirlo, la app muestra la **cuenta contable** a la que pertenece.
4. Indique **cuántos hay en el ambiente** y agregue. Repita para cada tipo.
5. Pulse **Generar N códigos**. La app asigna el correlativo de cada uno y crea **N activos** con estado **PENDIENTE**.

Ejemplo (ambiente `03 CONSULTORIO 3` del edificio `105`): 4 sillas y 2 camillas generan
`105-03-01.004-00001 … 00004` y `105-03-05.001-00001 … 00002`.

## 5.2 Imprimir los stickers

Al terminar aparece el cuadro **"N códigos generados → Imprimir stickers"**. También puede ir a **4 · Etiquetas (stickers)**.

![Pantalla de etiquetas](figuras/f06_etiquetas.png)

1. Elija **edificio** y **ambiente** (o *Todos*). Marque/desmarque los activos: puede imprimir **todo el ambiente** o **un activo específico**.
2. El interruptor *Solo etiquetas no impresas* oculta las que ya imprimió.
3. **Iniciar en posición**: si la hoja de stickers ya fue usada parcialmente, indique en qué casilla (1–24) comenzar.
4. **Generar PDF** → se abre la hoja para compartir/imprimir (también puede guardarlo y llevarlo a imprimir).
5. Confirme **"Sí, marcar"** para registrar que esas etiquetas ya fueron impresas.

Para reimprimir **un solo sticker**: abra la ficha del activo y pulse el icono **QR** de la barra superior.

![Sticker generado (PDF A4, 3 × 8): entidad, código, logo + sigla, edificio, ambiente, auxiliar y QR](figuras/f10_pdf_sticker.png)

**Pegue cada sticker en su activo** antes de pasar a la ficha: así el código físico y el de la base coinciden.

# 6. Fase 2 — Ficha y fotografías

![Fichas de activos: lista, ficha por completar, fotos y detalle con QR](figuras/f07_fichas.png)

1. **5 · Fichas de activos**. El interruptor **"Solo fichas pendientes de completar"** muestra lo que falta (icono naranja ⏳). Los completos tienen ✔ verde.
2. Toque un activo y pulse **✏ Editar**. Verifique que el código de la pantalla coincida con el sticker pegado.
3. Complete: **descripción**, **cantidad**, **estado** (obligatorio: BUENO, REGULAR, MALO, DE BAJA), **material**, **color**, marca, serie, código anterior, **dimensiones** (alto, ancho, largo en metros), costo, donación, responsable y observaciones.
4. Tome **3 fotografías**: general, detalle y placa/serie (el cuarto recuadro es opcional). Las fotos se **comprimen automáticamente** (≤ 1200 px).
5. **Guardar cambios**: la ficha pasa a *completa*. La ubicación contable y el código **no se pueden modificar** (están impresos en el sticker).

Atajos: **⧉ Duplicar en lote** crea varias copias idénticas (misma ficha y fotos, sin serie), útil para 30 pupitres iguales.

# 7. Fase 3 — Cierre del edificio

![Reportes y actas; formulario del acta](figuras/f08_reportes.png)

## 7.1 Reporte de Asignación de Activos Fijos

**6 · Reportes y actas → Reporte de Asignación** (un edificio o todos) → **PDF** o **Excel**.

Presenta, por **ambiente** y **auxiliar**, la cantidad de activos por **estado** (BUENO, DE BAJA, REGULAR…), con **subtotal por ambiente** y **total general**, con encabezado verde de la entidad. Si aún quedan fichas sin completar aparece la columna **PENDIENTE**: úsela como **control de cierre** (debe llegar a 0).

## 7.2 Acta de Visita

**6 · Reportes y actas →** elija el edificio **→ Preparar acta**:

1. Fecha de la visita (o déjela en blanco para llenar a mano).
2. Hasta 6 firmantes (nombre y cargo); los vacíos quedan como casillas en blanco para firmar.
3. **Generar acta (PDF)**.

El acta incluye los logos de la ejecutora y de la entidad, el texto de constancia, el cuadro **COD AMBIENTE · CANTIDAD · RESPONSABLE** (llenado automáticamente con los datos registrados) y el cuadro de firmas. Imprímala, fírmela en el lugar y archívela.

![Reporte de asignación (PDF) y Acta de visita (PDF)](figuras/f11_pdf_reporte.png)

## 7.3 Entregar el trabajo

**7 · Paquetes → Entregar mi trabajo → Crear paquete de resultados** (con el mismo edificio y ambientes). El ZIP contiene `inventario.xlsx` (todas las hojas) y la carpeta `fotos/`. Envíelo al coordinador. Se recomienda entregar **al final de cada jornada**.

# 8. Fase 4 — Consolidación (Coordinador)

1. Reúna los ZIP de resultados de todos los inventariadores (p. ej. los 3 de un edificio de 3 ambientes).
2. **7 · Paquetes y consolidación → Importar paquetes…** y seleccione **todos los ZIP a la vez**.
3. La app los fusiona **por código** (no por número interno) y muestra el resultado:

| Resultado | Significado |
|---|---|
| **Activos nuevos** | Se agregaron a la base consolidada |
| **Sin cambios** | Ya estaban (reimportar el mismo paquete **no duplica**) |
| **Actualizados** | Mismo activo con una modificación más reciente |
| **⚠ Conflictos** | El mismo código corresponde a **dos activos distintos** (dos equipos codificaron el mismo ambiente y auxiliar). **No se sobrescribe nada**; revise y corrija |
| **Errores** | Filas incompletas o con códigos incompatibles (por ejemplo, configuraciones de codificación distintas) |

4. Las **fotos** se copian junto con los registros (sus nombres incluyen el código del inventariador y no se repiten).
5. Para llevar todo a la **base de datos institucional**: **Exportar y respaldo → Exportar Excel + fotos (.zip)**. El libro `inventario.xlsx` tiene las hojas `AUXILIAR` (activos), `EDIFICIOS`, `AMBIENTES`, `CUENTAS`, `AUX_CTA` y `CONFIG`. Repita para cada edificio sobre la misma base consolidada; así se acumulan todos los edificios.

**Columnas de la hoja AUXILIAR** (clave natural para cargar a su base de datos):

`CODIGO_AF` (con separadores) · `CODIGO_15` (único, sin separadores) · `COD_EDIF` · `EDIFICIO` · `COD_AMB` · `AMBIENTE` · `COD_CTA` · `CUENTA` · `COD_AUX` · `AUXILIAR` · `CORRELATIVO` · `CODIGO_ANT` · `DESCRIPCION` · `CANTIDAD` · `ESTADO` · `MATERIAL` · `COLOR` · `MARCA` · `SERIE` · `ALTO` · `ANCHO` · `LARGO` · `COSTO_UNIT` · `COSTO_TOTAL` · `DONACION` · `RESPONSABLE` · `CARGO` · `FOTO_1` · `FOTO_2` · `FOTO_3` · `FOTO_SERIE` · `OBSERVACION` · `FECHA_REGISTRO` · `FECHA_MODIFICACION` · `INVENTARIADOR` · `FICHA_COMPLETA` · `STICKER_IMPRESO` · `UID`

> Si abre el Excel y `CODIGO_15` aparece como `1,05E+14`, formatee la columna como **Texto** (el dato exportado ya es texto).

# 9. Reglas de oro y buenas prácticas

1. **Un ambiente = un inventariador.** Si dos equipos codifican el mismo ambiente y el mismo tipo de activo, generarán el mismo código y la consolidación informará un conflicto.
2. **Misma configuración en todos los teléfonos** (longitudes y catálogo). Se garantiza instalando el **paquete de trabajo** del coordinador.
3. **Codifique, imprima y pegue** antes de llenar fichas; no reutilice stickers de otro activo.
4. **Cada inventariador con su código** (`INV1`, `INV2`…).
5. **Cierre del ambiente:** columna PENDIENTE del reporte en 0, fotos tomadas, acta firmada.
6. **Respaldo diario:** *Exportar y respaldo → Crear respaldo* y envíelo a otro dispositivo.
7. **Entrega diaria:** paquete de resultados al coordinador. Si un inventariador corrige datos después, vuelva a entregar: el cambio más reciente prevalece.
8. Evite paquetes gigantes: si un ZIP supera ~200 MB, entregue por ambiente.

# 10. Qué hacer ante un conflicto de consolidación

Un conflicto significa que dos equipos asignaron **el mismo código a dos activos distintos** (normalmente porque ambos codificaron el mismo ambiente y auxiliar). Se resuelve así (el equipo **B** es el que cambiará de código; el equipo **A** conserva el suyo):

1. Anote los códigos informados (ej. `105-03-01.004-00001`) y verifique en el sitio qué activo físico lleva cada sticker.
2. **Equipo B:** elimine en su teléfono el activo en conflicto (ficha → 🗑). Esto libera el código.
3. **Equipo B:** importe el paquete de resultados del equipo **A** (**7 · Paquetes → Importar**). Ahora el teléfono de B conoce los códigos de A.
4. **Equipo B:** vuelva a **codificar** ese activo (**3 · Codificar ambiente**): recibirá el siguiente correlativo libre. Imprima el nuevo sticker y **reemplace** el anterior; complete la ficha y las fotos.
5. **Equipo B:** entregue de nuevo su paquete de resultados y reimporte en el coordinador. El conflicto desaparece.

> **No** elimine ni recodifique antes de importar el paquete de A: el correlativo volvería a ser el mismo.

# 11. Mejoras incorporadas respecto al procedimiento original

| Procedimiento original | Mejora en SPEC-AF Inventario 2.0 |
|---|---|
| Elegir cuenta y luego auxiliar | Se elige **solo el auxiliar** con buscador; la cuenta se asigna automáticamente |
| Codificar activo por activo | **Codificación por lote** por ambiente (tipo + cantidad) |
| Códigos sin formato | Código con **separadores** y máximo de 15 dígitos, validado |
| Stickers hechos aparte | **PDF de stickers** (24 por hoja) con logo, entidad, edificio, ambiente, auxiliar, código y QR; reimpresión individual y **posición inicial** en hojas usadas |
| Sin control de avance | Estado **PENDIENTE**, filtro de fichas pendientes, marca de etiqueta impresa |
| Bases separadas por inventariador | **Paquetes de trabajo y de resultados** con consolidación por código, **detección de conflictos** y fotos con nombres únicos |
| Reportes manuales | **Reporte de asignación** (PDF/Excel) y **Acta de visita** (PDF) generados desde los datos |
| Entidad fija | **Entidad, logos y pie de página configurables** |

# 12. Preguntas frecuentes

**¿Puedo cambiar el auxiliar de un activo ya codificado?** No: el auxiliar forma parte del código impreso. Elimine el activo y recodifique con el auxiliar correcto (y cambie el sticker).

**¿Se pierden datos si se cierra la app?** No. Todo se guarda en el teléfono al instante.

**¿Funciona sin señal?** Sí. Cámara y GPS funcionan sin datos móviles. Solo necesita internet para descargar la app y, si lo desea, para enviar los paquetes por WhatsApp/correo.

**¿Cómo imprimo el PDF de stickers?** Compártalo a una app de impresión o guárdelo y ábralo desde una computadora/ciber; use **escala 100 % / tamaño real** (no "ajustar a página") sobre hojas autoadhesivas A4 de 3 × 8.

**¿Puedo usar otro tamaño de hoja de stickers?** Sí: *Configuración → Equipo*: columnas (1–5) y filas (1–14) por hoja.
