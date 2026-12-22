---
title: "JB-Activos — Manual de usuario y metodología de inventariación y codificación"
subtitle: "Versión 3.0"
lang: es
---

# 1. Propósito

**JB-Activos** (antes *SPEC-AF Inventario*) es una aplicación para teléfonos Android/iOS que funciona **sin internet** y permite:

1. Entrar con **usuario y contraseña** (roles: Administrador, Inventariador y Unidad de Activos Fijos). Se prueba **15 días gratis** y luego se activa con un **código de activación** emitido por el autor para cada equipo.
2. Registrar **edificios** y sus **ambientes**, con el **responsable** elegido de una lista desplegable (o registrando un nombre nuevo).
3. Cargar el **catálogo contable** (cuentas y auxiliares) **desde un solo Excel** con estructura definida (§4.4).
4. **Codificar** cada activo con un código de **15 caracteres como máximo, con separadores**: `025-02-35021-01`.
5. **Imprimir stickers** (PDF con logo, entidad, edificio, código, ambiente, auxiliar y QR).
6. Completar la **ficha** de cada activo con **fotografías** y, para **vehículos** (revalúo técnico) e **inmuebles** (avalúo técnico), una **ficha técnica** especial con 4 fotos y su **PDF individual**.
7. **Eliminar** códigos creados por error antes de imprimir o **anularlos** después de imprimir, con **reporte de anulados** por edificio y ambiente.
8. Emitir el **Reporte de Asignación**, el **Acta de Visita** y el **reporte de anulados** (PDF y Excel).
9. Trabajar en **equipo** y **consolidar** las bases de varios inventariadores.
10. Gestionar la **Unidad de Activos Fijos** (acta de conformidad del proveedor, ingreso y salida de almacén, acta de entrega): vea el manual **`MANUAL_UNIDAD_ACTIVOS_FIJOS`**.

# 2. La metodología en una página

| Fase | Quién | Qué se hace | Pantalla de la app |
|---|---|---|---|
| **0. Preparación** | Administrador / Coordinador | Configura entidad, logo, codificación y usuarios; carga el catálogo; registra edificio y ambientes; reparte el trabajo | Configuración · Catálogo · Edificios · Paquetes |
| **1. Codificar** | Cada inventariador, en su ambiente | Elige el ambiente, indica **qué tipos de activo hay y cuántos**; la app asigna cuenta y correlativo | Codificar ambiente |
| **1b. Etiquetar** | Inventariador | Imprime los stickers y los pega | Etiquetas |
| **2. Ficha y fotos** | Inventariador | Registra dimensiones, color, material, estado, etc. y las fotografías; ficha técnica de vehículos e inmuebles | Fichas de activos |
| **3. Cierre del edificio** | Inventariador / Coordinador | Reporte de asignación, acta de visita firmada, reporte de anulados, paquete de resultados | Reportes y actas · Paquetes |
| **4. Consolidación** | Coordinador | Importa los paquetes de todos y exporta a Excel | Paquetes · Exportar |

**Regla de oro:** *un ambiente = un inventariador.* Así los códigos de cada equipo nunca chocan.

# 3. El código del activo

## 3.1 Estructura

```
   EDIFICIO - AMBIENTE - AUXILIAR CONTABLE (cuenta + auxiliar) - CORRELATIVO
     025    -   02     -     35   +   021      -    01      →  025-02-35021-01   (15 caracteres)
```

* Cada segmento se rellena con **ceros a la izquierda** según su longitud configurada.
* El código **impreso** (sticker, QR, pantallas, Excel `CODIGO_AF`) lleva **3 guiones** (la cuenta y el auxiliar contable van **unidos, sin punto**) y **no puede pasar de 15 caracteres**; por eso los 5 segmentos suman como máximo **12 dígitos**. Por defecto: edificio 3, ambiente 2, cuenta 2, auxiliar 3, correlativo 2.
* El código **almacenado** (`CODIGO_NUM` en Excel) lleva solo los dígitos: `025023502101`.
* El **correlativo reinicia en 1** para cada combinación *edificio + ambiente + cuenta + auxiliar*.
* El auxiliar determina la cuenta: al elegir «SILLAS» la app ya sabe su cuenta contable.

## 3.2 Longitudes configurables

Por defecto **3-2-2-2-2** (edificio, ambiente, cuenta, auxiliar, correlativo = 11 dígitos). Puede redistribuirlos en **Configuración → Codificación** (p. ej. 2-2-2-2-3) mientras la suma no pase de 11; la app muestra el total impreso y bloquea *Guardar* si se excede los 15 caracteres.

> **Importante:** defina las longitudes **antes** de codificar y use **la misma configuración en todos los teléfonos**. Cambiarlas después no modifica los stickers ya pegados.

# 4. Fase 0 — Preparación (Administrador / Coordinador)

## 4.0 Acceso, usuarios y licencia

![Ingreso, activación y prueba de 15 días](figuras/v3/g01_acceso.png)

1. **Primer uso:** la app pide crear al **Administrador** (usuario y contraseña). Guarde esa contraseña.
2. **Ingreso:** usuario y contraseña. Roles: **Administrador** (todo), **Inventariador** (codificar, fichas, reportes) y **Unidad de Activos Fijos** (módulo de almacén).
3. **Prueba gratuita de 15 días** desde el primer uso. Al vencer, la app pide el **código de activación**.
4. **Activar:** en la pantalla de activación aparece el **ID de equipo** (p. ej. `A1B2-C3D4-E5F6`). Envíelo al autor; él le devolverá un **código de activación** válido **solo para ese equipo**. Péguelo y pulse *Activar*. Los datos no se pierden al activar.
5. **Olvidé la contraseña del Administrador:** en el ingreso, *¿Olvidó su contraseña?* → envíe el ID de equipo al autor → pegue el **código de recuperación** y defina una contraseña nueva.
6. Cada usuario puede cambiar su contraseña desde el **menú de cuenta** (icono de persona en el inicio).

## 4.1 Pantalla de inicio

![Inicio: contadores y accesos animados según el rol](figuras/v3/g02_inicio.png)

Los accesos cambian según el rol. Un cartel avisa cuántos días de prueba o licencia quedan.

## 4.2 Configuración

Menú **Configuración** (5 pestañas):

![Configuración](figuras/v3/g03_config.png)

* **Entidad:** nombre, sigla, logos, empresa ejecutora, título del servicio y pie de página (alimentan stickers, reportes y actas).
* **Codificación:** longitudes de los segmentos (§3.2).
* **Equipo:** código del inventariador (`INV1`, `INV2`…), nombre y hoja de etiquetas (columnas × filas).
* **Usuarios:** altas, bajas, roles y restablecimiento de contraseñas (solo Administrador).
* **Unidad AF:** activa el módulo de almacén y define los datos de la Unidad de Activos Fijos (ver manual específico).

## 4.3 Edificios y ambientes (responsable por lista desplegable)

![Edificios y ambientes](figuras/v3/g04_edificios.png)

1. **Edificio:** el código se sugiere solo (`001`, `002`…). Complete descripción, sector, dirección, responsable y cargo; capture el **GPS** y las fotos.
2. **Ambientes** (`01`, `02`…): el campo **Responsable** es una **lista desplegable** con los nombres ya registrados; elija uno o use **«Registrar otro nombre…»** para añadir uno nuevo, que quedará disponible en adelante.

## 4.4 Catálogo contable desde Excel

![Catálogo contable](figuras/v3/g05_catalogo.png)

1. Menú **⬆** del catálogo → **Descargar plantilla Excel** (también en `docs/ejemplos/plantilla_catalogo_contable.xlsx`).
2. Llénela y use **Importar catálogo completo (.xlsx)**. Un solo libro con dos hojas:

**Hoja `PLAN_DE_CUENTAS`**

| Columna | Obligatoria | Contenido |
|---|---|---|
| `COD_CTA` | Sí | Código corto de la cuenta (solo dígitos; `1` → `01`) |
| `PARTIDA` | No | Partida presupuestaria (ej. `43100`) |
| `DESCRIPCION_PARTIDA` | No | Nombre de la partida |
| `CUENTA` | No | Código contable completo |
| `DESCRIPCION_CUENTA` | Sí | Nombre de la cuenta |
| `TIPO_FICHA` | No | `GENERAL` (por defecto), `VEHICULO` o `INMUEBLE` |

**Hoja `AUXILIARES`**

| Columna | Obligatoria | Contenido |
|---|---|---|
| `COD_CTA` | Sí | Cuenta a la que pertenece el auxiliar (debe existir) |
| `COD_AUX` | No | Código del auxiliar; **si se deja vacío, la app asigna el siguiente correlativo de la cuenta** |
| `DES_AUXILIAR` | Sí | Nombre (SILLAS, MESAS, CAMILLAS…) |
| `TIPO_FICHA` | No | Vacío = hereda de la cuenta |

Reglas: códigos como **texto**; reimportar **no duplica**; las filas con error se informan y las demás se importan. El detalle completo está en el *Manual de instalación y pruebas*, anexo 14.6.

3. **Auxiliares nuevos:** al crear un auxiliar a mano (botón **Auxiliar**) o desde *Codificar ambiente*, la app propone automáticamente el **siguiente número correlativo** dentro de su cuenta.
4. También puede exportar el catálogo e importar los archivos separados de versiones anteriores.

## 4.5 Reparto del trabajo: paquetes de trabajo

**Paquetes y consolidación → Crear paquete de trabajo**: elija el edificio y **solo los ambientes** de ese inventariador; comparta el ZIP. Contiene edificio, ambientes elegidos, catálogo, entidad, logos y codificación; **no incluye activos**.

## 4.6 Instalación del paquete por cada inventariador

1. Instale la app, cree/ingrese con su usuario y, en **Configuración → Equipo**, ponga su código (`INV1`…).
2. **Paquetes → Importar paquetes…** y elija el ZIP recibido.

# 5. Fase 1 — Codificar el ambiente y pegar los stickers

## 5.1 Codificar

![Codificar ambiente](figuras/v3/g06_codificar.png)

1. **Codificar ambiente** → elija **edificio** y **ambiente**.
2. **Agregar** → busque el tipo de activo; la app muestra su cuenta. Indique la **cantidad**.
3. ¿Falta el tipo de activo? Pulse **Nuevo auxiliar** (atajo directo): elija la cuenta, escriba el nombre, y el código correlativo se asigna solo.
4. **Generar N códigos**: se crean los activos con estado **PENDIENTE**.

Ejemplo (ambiente `03` del edificio `025`): 4 sillas y 2 camillas → `025-03-01.02-01 … 04` y `025-03-05.01-01 … 02`.

## 5.2 Imprimir los stickers

En **Etiquetas** elija edificio y ambiente (o un solo activo), la **posición inicial** en la hoja y **Generar PDF**; confirme *Sí, marcar* para registrar que se imprimieron. Para un solo sticker, use el icono **QR** en la ficha.

![Sticker generado](figuras/v3/p06_sticker.png)

**Pegue cada sticker** antes de llenar la ficha.

## 5.3 Eliminar o anular un código

* **Antes de imprimir el sticker:** en *Fichas de activos* mantenga pulsado un activo, marque los que se crearon por error y pulse **🗑 Eliminar seleccionados**. Los demás **se renumeran** (sin huecos).
* **Después de imprimir:** el activo **no se elimina; se ANULA** (botón 🚫). Indique el motivo (error de codificación, sticker dañado, duplicado, baja, otro) y, si desea, cree un **código de reemplazo**. El correlativo anulado **queda reservado**.
* El **Reporte de códigos ANULADOS** (Reportes y actas, PDF o Excel) los agrupa por **edificio y ambiente** con motivo, fecha y usuario.

![Reporte de anulados](figuras/v3/p03_anulados.png)

# 6. Fase 2 — Ficha y fotografías

![Fichas de activos](figuras/v3/g07_fichas.png)

1. **Fichas de activos**: el filtro *pendientes* muestra lo que falta (⏳); los completos tienen ✔. Existe además el filtro **Anulados**.
2. Abra el activo → **✏ Editar**. Verifique que el código coincida con el sticker.
3. Complete descripción, cantidad, **estado** (obligatorio: BUENO, REGULAR, MALO, DE BAJA), material, color, marca, serie, dimensiones, costo, responsable y observaciones.
4. Tome las **fotografías** (se comprimen automáticamente). Los vehículos e inmuebles usan **4 fotos** (§6.1).
5. **Guardar cambios**. El código y la ubicación contable no se modifican.

Atajo: **⧉ Duplicar en lote** crea copias idénticas (p. ej. 30 pupitres).

![Detalle del activo](figuras/v3/g08_detalle.png)

## 6.1 Fichas técnicas: vehículos (revalúo) e inmuebles (avalúo)

Si el auxiliar pertenece a una cuenta con tipo **VEHICULO** o **INMUEBLE** (se define en el catálogo), la ficha muestra campos adicionales:

* **Vehículo (pesado o liviano)** — para el **revalúo técnico**: placa, clase, categoría, marca/modelo/año, chasis, motor, cilindrada, combustible, kilometraje u horas de uso, estado de motor, carrocería, neumáticos, valor de adquisición, vida útil y valor de mercado. Cuatro fotos: **frente, posterior, lateral derecho y lateral izquierdo** (más placa/serie).
* **Inmueble** — para el **avalúo técnico**: folio real, superficies de terreno y construcción, estructura, servicios básicos, estado de conservación y valores.

![Ficha técnica de vehículo (PDF)](figuras/v3/p01_ficha_vehiculo.png)

![Ficha técnica de inmueble (PDF)](figuras/v3/p02_ficha_inmueble.png)

Desde el detalle de **cualquier activo**, el icono **PDF** genera su **reporte individual** (vehículo, inmueble o ficha general) para compartir o imprimir.

# 7. Fase 3 — Cierre del edificio

## 7.1 Reporte de Asignación de Activos Fijos

**Reportes y actas → Reporte de Asignación** (un edificio o todos) → **PDF** o **Excel**: por ambiente y auxiliar, cantidad por estado, subtotal por ambiente y total. La columna **PENDIENTE** debe llegar a 0. Los códigos anulados no se cuentan.

## 7.2 Acta de Visita

**Reportes y actas →** edificio **→ Preparar acta**: fecha, hasta 6 firmantes y **Generar acta (PDF)**. Incluye logos, constancia, cuadro de ambientes con responsables y firmas.

## 7.3 Entregar el trabajo

**Paquetes → Entregar mi trabajo → Crear paquete de resultados**: ZIP con `inventario.xlsx` y la carpeta `fotos/`. Entregue **al final de cada jornada**.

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

`CODIGO_AF` (con separadores, 15 caracteres) · `CODIGO_NUM` (único, solo dígitos) · `COD_EDIF` · `EDIFICIO` · `COD_AMB` · `AMBIENTE` · `COD_CTA` · `CUENTA` · `COD_AUX` · `AUXILIAR` · `CORRELATIVO` · `CODIGO_ANT` · `DESCRIPCION` · `CANTIDAD` · `ESTADO` · `MATERIAL` · `COLOR` · `MARCA` · `SERIE` · `ALTO` · `ANCHO` · `LARGO` · `COSTO_UNIT` · `COSTO_TOTAL` · `DONACION` · `RESPONSABLE` · `CARGO` · `FOTO_1` · `FOTO_2` · `FOTO_3` · `FOTO_SERIE` · `OBSERVACION` · `FECHA_REGISTRO` · `FECHA_MODIFICACION` · `INVENTARIADOR` · `FICHA_COMPLETA` · `STICKER_IMPRESO` · `ANULADO` · `MOTIVO_ANULACION` · `FECHA_ANULACION` · `TIPO_FICHA` · `DATOS_TEC` · `FOTO_4` · `UID`

> Si abre el Excel y `CODIGO_NUM` pierde ceros o aparece en notación científica, formatee la columna como **Texto** (el dato exportado ya es texto).


# 9. Reglas de oro y buenas prácticas

1. **Un ambiente = un inventariador.**
2. **Misma configuración en todos los teléfonos** (longitudes y catálogo): use el paquete de trabajo.
3. **Codifique, imprima y pegue** antes de llenar fichas. Antes de imprimir se puede eliminar; después, se anula.
4. **Cada inventariador con su código** (`INV1`, `INV2`…) y su propio usuario.
5. **Cierre del ambiente:** PENDIENTE en 0, fotos tomadas, acta firmada.
6. **Respaldo diario:** *Exportar y respaldo → Crear respaldo* y envíelo a otro dispositivo.
7. **Entrega diaria** del paquete de resultados.
8. **Guarde la contraseña del Administrador** y el ID de equipo; sin ellos la recuperación requiere al autor.

# 10. Qué hacer ante un conflicto de consolidación

Un conflicto significa que dos equipos asignaron **el mismo código a dos activos distintos** (normalmente porque ambos codificaron el mismo ambiente y auxiliar). Se resuelve así (el equipo **B** es el que cambiará de código; el equipo **A** conserva el suyo):

1. Anote los códigos informados (ej. `025-03-01.02-01`) y verifique en el sitio qué activo físico lleva cada sticker.
2. **Equipo B:** elimine en su teléfono el activo en conflicto (si su sticker ya se imprimió, **anúlelo**: ficha → 🚫).
3. **Equipo B:** importe el paquete de resultados del equipo **A** (**7 · Paquetes → Importar**). Ahora el teléfono de B conoce los códigos de A.
4. **Equipo B:** vuelva a **codificar** ese activo (**3 · Codificar ambiente**): recibirá el siguiente correlativo libre. Imprima el nuevo sticker y **reemplace** el anterior; complete la ficha y las fotos.
5. **Equipo B:** entregue de nuevo su paquete de resultados y reimporte en el coordinador. El conflicto desaparece.

> **No** elimine ni recodifique antes de importar el paquete de A: el correlativo volvería a ser el mismo.


# 11. Mejoras de la versión 3.0

| Versión anterior | JB-Activos 3.0 |
|---|---|
| Sin control de acceso | **Usuarios y contraseñas** con roles; **15 días de prueba** y activación por equipo |
| Código de 15 dígitos sin separadores en el impreso | Código impreso **025-02-35021-01** (≤ 15 caracteres con separadores) y longitudes configurables |
| Catálogo en dos archivos | **Un Excel** con cuentas y auxiliares; auxiliares nuevos con **correlativo automático** |
| Responsable escrito a mano | **Lista desplegable** + «registrar otro nombre» |
| Eliminar libremente | **Eliminar y renumerar** antes de imprimir; **anular** después, con reporte por edificio y ambiente |
| Ficha única | **Fichas técnicas** de vehículos e inmuebles con 4 fotos y **PDF individual** |
| Sin almacén | **Unidad de Activos Fijos**: acta del proveedor, ingreso, salida y acta de entrega |
| Íconos simples | Identidad **JB-Activos**: logo, íconos de color y animaciones |

# 12. Preguntas frecuentes

**¿Puedo cambiar el auxiliar de un activo ya codificado?** No: forma parte del código impreso. Si no se imprimió, elimínelo y recodifique; si ya se imprimió, **anúlelo** y cree el reemplazo.

**¿Se pierden datos si se cierra la app o vence la prueba?** No. Todo se guarda en el teléfono; al vencer la prueba solo se pide activar.

**¿Funciona sin señal?** Sí, todo. Solo necesita internet para descargar la app o enviar archivos.

**¿Cómo imprimo el PDF de stickers?** Compártalo a una app de impresión o llévelo a imprimir con **escala 100 %** sobre hojas autoadhesivas A4.

**¿Puedo usar otro tamaño de hoja?** Sí: *Configuración → Equipo*.

**¿Puedo usar la misma activación en otro teléfono?** No: cada código está firmado para un único ID de equipo.

**¿Se pueden modificar los formularios del almacén?** Los modelos del manual de la Unidad AF son adaptados de normativa pública; la entidad puede ajustar textos y firmantes en *Configuración → Unidad AF*.
