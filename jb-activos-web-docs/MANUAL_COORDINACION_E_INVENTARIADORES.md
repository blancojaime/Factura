---
title: "JB-Activos — Manual de coordinación e inventariadores móviles"
subtitle: "Flujo conjunto Web + Móvil, de principio a fin · Versión 3.2"
lang: es
---

Este manual explica **un solo flujo de trabajo**: el **coordinador** (que usa **JB-Activos Web**) planifica el
inventario y prepara una *carpeta de trabajo* para cada **inventariador** (que usa la **app móvil JB-Activos**
en el campo); los inventariadores devuelven una *carpeta de entrega* y el coordinador la **consolida** en la base
de datos. Si usted solo usa la aplicación móvil (sin web), lea únicamente el capítulo 4 y el 8.

![Flujo completo](figuras/v4/i03_plan_tras_entrega.png)

## 1. Visión general en 6 pasos

| # | Quién | Dónde | Qué hace |
|---|-------|-------|----------|
| 1 | Coordinador | Web · Configuración y Catálogo | Registra la entidad, el logo, la codificación y el catálogo de cuentas/auxiliares. |
| 2 | Coordinador | Web · Edificios y ambientes | Crea edificios y ambientes (o los trae de una entrega anterior). |
| 3 | Coordinador | Web · **Planificación** | Define a cada inventariador (nombre, código `INV1`, `INV2`…), fechas y **ambientes asignados**; descarga su **carpeta de trabajo** (ZIP) y su **orden de trabajo** (PDF). |
| 4 | Inventariador | Móvil · *8 · Mi carpeta de trabajo* | Instala la carpeta (un toque), inventaría, codifica, fotografía e imprime stickers. |
| 5 | Inventariador | Móvil · *8 · Mi carpeta de trabajo* | Crea la **carpeta de entrega** (ZIP) y la envía al coordinador (WhatsApp, correo, Drive o cable). |
| 6 | Coordinador | Web · Configuración → Importar | Importa la entrega: la web la reconoce, la consolida, marca la tarea como **ENTREGADA** y avisa de conflictos o diferencias de catálogo. |

**Regla de oro:** cada inventariador trabaja **ambientes distintos**. Así sus códigos nunca se repiten. Si dos personas
codifican el mismo ambiente, la web lo detecta al importar y ofrece **Resolver** (asigna el siguiente correlativo libre).

## 2. Qué lleva la carpeta de trabajo

La web genera un ZIP por inventariador. **No lo abra ni lo descomprima en el celular**: la app lo lee tal cual.

| Contenido | Para qué sirve |
|-----------|----------------|
| `inventario.xlsx` | Hojas CONFIG (entidad, formato de código, **plan del inventariador**), EDIFICIOS, AMBIENTES (solo los asignados), CUENTAS y AUX_CTA (catálogo completo). Con la opción *incluir activos*, también los ya codificados, para continuar la numeración. |
| `config/` | Logos de la entidad (izquierdo y derecho) para encabezados, stickers y actas. |
| `LEEME_INVENTARIADOR.txt` | Instrucciones breves para el inventariador. |
| `ORDEN_DE_TRABAJO_INVn.pdf` | Orden con el alcance, las fechas, los ambientes y las firmas. |
| `plan.json` | Identifica la tarea (`plan_id`, código, fechas) para que la web reconozca la entrega. |

La hoja CONFIG incluye: `plan_id`, `plan_cod_inv`, `plan_inventariador`, `plan_coordinador`, `plan_fecha_ini`,
`plan_fecha_fin`, `plan_edificios`, `plan_instrucciones`. Al instalar, la app fija automáticamente el **código** y el
**nombre** del inventariador, sin que tenga que digitarlos.

## 3. Procedimiento del COORDINADOR (Web)

### 3.1 Preparación (una sola vez)

1. Ingrese a la web con su usuario **ADMIN**. En *⚙ Configuración* complete **Entidad** (nombre completo, sigla, dirección, correo, celular).
   Puede subir los logos; verá una **vista previa** inmediata. *Novedad 3.1:* los datos que usted escribe ya no se borran
   mientras trabaja ni cuando la pantalla se actualiza sola; se conservan hasta pulsar **Guardar**.
2. En *Codificación* deje el formato por defecto (3-2-2-2-2) salvo indicación contraria de su entidad.
3. En *📚 Catálogo*, importe el Excel de cuentas y auxiliares (plantilla única) o cree los elementos a mano.

![Configuración](figuras/v4/c01_config.png)

### 3.2 Eliminar cuentas y auxiliares (novedad 3.1)

En el catálogo hay una casilla por cuenta y por auxiliar:

1. Marque una o varias casillas, o use **Seleccionar todo** / **Quitar selección**.
2. Pulse **Eliminar seleccionados** y confirme.
3. El sistema informa el resultado: elimina lo que no tiene activos y **bloquea** (con aviso) las cuentas o auxiliares que
   ya tienen activos codificados, para no dejar activos huérfanos.

![Catálogo con eliminación múltiple](figuras/v4/c02_catalogo.png)

### 3.3 Planificar a los inventariadores

1. Cree antes a los usuarios (*👥 Usuarios*) con rol **INVENTARIADOR**.
2. Abra *🗓 Planificación* → **Nueva tarea**.
3. Elija el **usuario** (se completa el nombre), el **código** (`INV1`, `INV2`…; debe ser único), las **fechas** y las **instrucciones**.
4. Marque los **edificios y ambientes** asignados. Si un ambiente ya está asignado a otro inventariador, la web pide confirmación
   y lo muestra en rojo en la tabla (*cruce de asignación*).
5. La tabla muestra **avance** (activos codificados en sus ambientes), estado y un aviso de **ambientes sin asignar**.

Estados de la tarea: **PLANIFICADA → CARPETA ENTREGADA → EN CAMPO → ENTREGADA → CONSOLIDADA**. Los cambia el sistema
(al crear la carpeta y al importar la entrega) o usted, con el selector de la fila.

![Planificación](figuras/v4/c03_plan.png)

### 3.4 Entregar la carpeta de trabajo

En la fila de cada tarea:

* **📁 Carpeta**: descarga el ZIP descrito en el capítulo 2 y pasa la tarea a *CARPETA ENTREGADA*.
* **📄 Orden**: descarga la orden de trabajo en PDF para firma.
* Envíe el ZIP al celular del inventariador (WhatsApp, correo, Drive, cable USB).

![Orden de trabajo](figuras/v4/ord-1.png)

### 3.5 Consolidar la entrega

1. *⚙ Configuración → Importar paquetes* y elija los ZIP recibidos (puede ser varios a la vez).
2. La web **reconoce** la entrega por `plan_id` o, en su defecto, por el código `INVn`.
3. Resultado en pantalla: *nuevos*, *sin cambios*, *actualizados*, *fotos subidas*, **avisos** (descripciones del catálogo
   distintas o cuentas que faltan en su catálogo) y **conflictos**.
4. La tarea queda **ENTREGADA**. Cuando verifique, márquela **CONSOLIDADA**.

![Importación](figuras/v4/i01_entrega_inv1.png)

### 3.6 Conflictos y cómo resolverlos

Un **conflicto** ocurre cuando dos entregas traen el mismo código para activos distintos (dos personas codificaron el mismo
ambiente). La web **no sobrescribe nada**. Pulse **Resolver**: al activo conflictivo se le asigna el siguiente correlativo libre,
se marca *sticker pendiente de reimprimir* y se agrega una observación. Luego imprima el sticker nuevo desde *Etiquetas*.

![Conflictos](figuras/v4/i02_conflictos.png)

### 3.7 Stickers con el nombre completo de la entidad

Desde 3.1 el sticker muestra **el nombre completo** de la entidad (se reduce la letra y se usan hasta 3 líneas; los
encabezados de todos los PDF también ajustan el nombre largo).

![Sticker](figuras/v4/stk-1.png)

## 4. Procedimiento del INVENTARIADOR (Móvil)

### 4.1 Instalación y requisitos del celular

* **Android 7.0 o superior** (API 24), cualquier marca. Procesadores ARM de 32 o 64 bits y x86_64. Sin iPhone (no hay APK para iOS).
* Cámara y GPS son **opcionales**: sin ellos se puede trabajar (sin fotos / sin coordenadas).
* Espacio recomendado: 300 MB libres + lo que ocupen las fotos. **No necesita internet** para trabajar.
* Instalar: copie `JB-Activos_v3.2.0.apk` al celular y ábralo. Si Android lo pide, habilite *Instalar apps desconocidas* para el explorador de archivos.
* **Actualizar desde la versión 3.0:** primero haga un **respaldo** (*Exportar y respaldo → Respaldo completo*); si Android indica conflicto de firma, desinstale la
  versión anterior, instale la nueva y restaure el respaldo.

### 4.2 Antes de salir a campo

1. Abra la app e ingrese (licencia y usuario según la entrega que le hizo el coordinador).
2. *8 · Mi carpeta de trabajo* → **Instalar carpeta** y elija el ZIP recibido.
3. Revise la lista **ANTES de salir a campo**: entidad, logo, formato de código, catálogo, edificios y ambientes asignados, y que el
   **código de inventariador** coincida con el de su orden de trabajo. Cada punto se marca en verde cuando está cumplido.

![Mi carpeta de trabajo](figuras/v4/10b_carpeta_trabajo.png)

### 4.3 En campo

1. *4 · Codificar*: elija edificio, ambiente y auxiliar; la app propone el siguiente correlativo y genera el código (por ejemplo `001-01-01002-03`: edificio 001, ambiente 01, cuenta 01 + auxiliar 002, correlativo 03).
2. *5 · Fichas*: complete la ficha y las **3 fotografías** (las fichas de vehículo e inmueble tienen datos propios).
3. *6 · Etiquetas*: genere el PDF de stickers e imprímalos. Pegue el sticker y marque como impreso.
4. Si se equivoca de código: *Eliminar* (si no se imprimió) o *Anular* (si ya se imprimió); no reutilice códigos.
5. Trabaje **solo los ambientes asignados**.

### 4.4 Al terminar: la carpeta de entrega

En *8 · Mi carpeta de trabajo*, revise la lista **AL TERMINAR** (activos codificados, fichas, fotos, stickers) y pulse
**Crear carpeta de entrega (ZIP)**. El archivo se llama `JB-Activos_ENTREGA_<edificio>_<INVn>_<fecha>.zip` e incluye
`inventario.xlsx` (con el plan, para que la web lo reconozca) y las fotos. Envíelo al coordinador. Conserve además un
**Respaldo completo** hasta que el coordinador confirme la consolidación.

### 4.5 Unidad de Activos Fijos (almacén)

En *2 · Almacén* están Recepción, Existencias y Documentos. En 3.1 los formularios (acta de proveedor, salida) se rediseñaron con
**campos separados, una columna y títulos de sección**, para que nada quede sobrepuesto en pantallas pequeñas.

![Acta de proveedor](figuras/v4/11d_acta_proveedor.png)

## 5. Qué documentos necesita cada quien (lista de verificación)

**El inventariador necesita, antes de salir:**

* [ ] APK instalado (v3.2.0) · [ ] carpeta de trabajo ZIP del coordinador · [ ] orden de trabajo firmada · [ ] stickers/impresora acordados · [ ] batería y cargador.

**El inventariador entrega:**

* [ ] ZIP de entrega · [ ] stickers pendientes/anulados reportados · [ ] respaldo (solo conservar).

**El coordinador necesita antes de planificar:**

* [ ] Nombre completo de la entidad y logos (JPG/PNG) · [ ] catálogo de cuentas y auxiliares (Excel) · [ ] listado de edificios y ambientes · [ ] usuarios creados.

## 6. Trabajo solo con el celular (sin web)

La app móvil es **independiente**: configure la entidad, importe el catálogo desde Excel, codifique, imprima stickers y exporte
Excel/PDF sin conexión. Para varios teléfonos sin web use *7 · Paquetes y consolidación* (paquete de trabajo / resultados), como
describe el *Manual de instalación y pruebas*.

## 6A. Después de la consultoría: nuevas adquisiciones y continuidad

**Formato del código (desde la 3.2).** `EDIF-AMB-CTAAUX-CORR`, por ejemplo `025-02-35021-01`: tres dígitos de edificio, dos de ambiente, cuenta (2) y auxiliar contable (3) **unidos sin punto**, y dos de correlativo (15 caracteres como máximo).

**Quien sigue con web + móvil.** La web conserva toda la base. Los activos nuevos se inventarían, codifican y completan en el móvil o en la web marcando **«Nueva adquisición»**; luego la Unidad de Activos Fijos los **recepciona** (acta de conformidad + formulario de ingreso con el código asignado) y lleva el **Kardex**; la **salida** a la unidad solicitante genera el formulario de salida y el acta de conformidad y descuenta del Kardex.

**Quien sigue solo con el móvil.** Al concluir la consultoría:
1. El coordinador exporta en la web: *Intercambio → ZIP con Excel + fotos (base completa)*.
2. En el celular: *7 · Paquetes → Continuidad tras la consultoría → Cargar base de la web…* y elige el ZIP.
3. El teléfono recibe **todos los activos con sus fotos**, el catálogo, edificios, ambientes y la codificación; el siguiente código de cada ambiente y auxiliar **continúa la numeración**.
4. Desde allí se usa el módulo *2 · Almacén* (recepción, kardex, salida) con el mismo procedimiento.

![Recepción en el móvil](figuras/v32/11a_almacen_recepcion.png)

![Kardex en el móvil](figuras/v32/11f_kardex.png)


## 7. Verificaciones realizadas

Antes de entregar la versión 3.1 se probó de extremo a extremo: web genera carpeta → la app Dart la instala (plan, código y
correlativos) → exporta entrega → la web la importa (nuevos, sin cambios, fotos, tarea ENTREGADA) → conflicto → **Resolver** → códigos únicos que persisten al recargar.
El modo en línea se verificó con un servidor Supabase simulado y PostgreSQL real; recomendamos una prueba piloto con su proyecto Supabase antes de producción.

## 8. Problemas frecuentes

| Síntoma | Causa y solución |
|---------|------------------|
| La app no instala el APK | Android < 7.0, o falta habilitar *Instalar apps desconocidas*. Si dice *conflicto de firma*, desinstale la anterior (haga respaldo antes). |
| "Carpeta no reconocida" al instalar | Se descomprimió o renombró el ZIP. Use el ZIP original. |
| El código de inventariador no es el mío | Reinstale la carpeta de trabajo correcta, o corríjalo en *Configuración → Equipo*. |
| La web marca CONFLICTOS | Dos personas codificaron el mismo ambiente: use **Resolver** y reimprima stickers. |
| Aviso "falta cuenta en catálogo" | El inventariador usó una cuenta que su catálogo web no tiene: créela y reimporte. |
| Los datos de Configuración se borran | Actualice con **Ctrl+F5** para cargar la versión 3.1 de la web (la anterior se refrescaba sola). |
| No puedo eliminar una cuenta | Tiene activos codificados; elimine o reasigne primero esos activos. |
