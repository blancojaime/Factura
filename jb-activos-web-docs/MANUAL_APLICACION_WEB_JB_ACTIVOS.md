---
title: "JB-Activos Web (PWA) — Manual de instalación, uso y pruebas"
subtitle: "Aplicación web progresiva en línea, complemento de la app móvil JB-Activos · Versión 1.2"
lang: es
---

# 1. ¿Qué es JB-Activos Web y para qué sirve?

**JB-Activos Web** es la versión **en línea** de JB-Activos. Es una **Aplicación Web Progresiva (PWA)**: se abre desde el navegador (Chrome, Edge, Safari), se puede **instalar** en el teléfono o en la computadora como si fuera una aplicación, y varios inventariadores **trabajan sobre una misma base de datos compartida**, cada uno con su usuario y contraseña.

Hace en línea **todo lo que hace la app móvil**: registro de edificios y ambientes, catálogo contable, codificación, stickers con QR, fichas con fotografías, fichas técnicas de vehículos e inmuebles, eliminar/anular códigos, reportes (asignación, anulados, acta de visita) y el módulo completo de la **Unidad de Activos Fijos** (acta de conformidad del proveedor, ingreso a almacén, salida y acta de entrega).

## 1.1 ¿Cuándo usar la app móvil y cuándo la web?

| Situación en el lugar de trabajo | Herramienta recomendada |
|---|---|
| **Sin internet / sin señal** (zonas rurales) | **App móvil JB-Activos** (funciona 100 % sin conexión) |
| **Con internet** (oficinas, unidades educativas con servicio, centros de salud) | **JB-Activos Web**: todos los inventariadores alimentan la **misma base** en tiempo casi real |
| Coordinación, control de avance, reportes finales, Unidad de Activos Fijos | **JB-Activos Web** (computadora o celular) |
| Respaldo y entrega a la entidad | Excel/ZIP desde cualquiera de las dos (mismo formato) |

![Cómo se complementan la aplicación móvil y la web](figuras/esquema_complemento.png)

## 1.2 Mejoras de complemento incorporadas

1. **Mismo formato de paquetes** (ZIP con `inventario.xlsx` + carpeta `fotos/`): lo que hace la web lo lee la app móvil y viceversa. *Esta compatibilidad se verificó con una prueba automática* (la app móvil importa el Excel generado por la web).
2. **Paquete de trabajo desde la web**: el coordinador prepara en la web el paquete (edificio + ambientes + catálogo + configuración) que instala cada inventariador que sale a una zona **sin internet**.
3. **Importación de resultados** de la app móvil a la base en línea: sin duplicar, con **detección de conflictos** por código.
4. **Código único garantizado por la base de datos**: aunque dos personas codifiquen el mismo ambiente a la vez, la base **no permite repetir un código** y la web asigna el siguiente correlativo libre.
5. **Panel de avance por inventariador** en la pantalla de inicio (codificados, fichas pendientes, sin sticker, anulados, en almacén).
6. **Trabajo con señal intermitente**: si se pierde la conexión, las fichas y fotos se guardan en una **cola** y se envían solas al volver la señal.
7. **Roles y aprobación de usuarios** por el administrador, y **fotografías en un depósito privado**.
8. **Modo DEMO** sin servidor para practicar o capacitar sin riesgo.

# 2. Cómo está construido (explicado sin tecnicismos)

* **El sitio web (la «aplicación»)** son archivos estáticos (carpeta `jb-activos-web/` del repositorio). Se publican gratis en un servicio de alojamiento (GitHub Pages, Netlify, Cloudflare Pages…).
* **El servidor de datos** es un proyecto gratuito en **Supabase**: guarda usuarios (con contraseñas cifradas), la base de datos (PostgreSQL) y las fotografías.
* El navegador conversa con Supabase por internet de forma cifrada (HTTPS). La seguridad la dan las **reglas de acceso por rol** incluidas en `schema.sql`: nadie sin usuario habilitado puede ver ni modificar datos.

| Pieza | Costo | Quién la administra |
|---|---|---|
| Sitio web (hosting estático) | Gratis | Usted |
| Supabase (usuarios + base + fotos) | Plan gratuito suficiente para empezar¹ | Usted (cuenta propia) |

¹ Los límites del plan gratuito (tamaño de base y de fotos, pausa de proyectos inactivos) cambian con el tiempo: **revíselos en la página de precios de Supabase** antes de iniciar un inventario grande. Si se acerca al límite, exporte un ZIP de respaldo y evalúe el plan de pago.

> **Modo DEMO:** si no configura Supabase, la aplicación funciona igual pero **guarda todo solo en ese navegador** (un solo equipo). Sirve para aprender y capacitar; **no** para trabajar en equipo.

# 3. Preparar el servidor en línea (Supabase) — una sola vez

Tiempo estimado: 20 minutos. Necesita un correo electrónico.

## Paso 1. Crear la cuenta y el proyecto

1. Entre a **supabase.com** → *Start your project* → ingrese con su correo o con su cuenta de GitHub.
2. *New project*: elija su **organización**, escriba un **nombre** (por ejemplo `jb-activos`), cree una **contraseña de base de datos** (guárdela en un lugar seguro; no se usa en la aplicación) y elija la **región más cercana** (por ejemplo *South America (São Paulo)*).
3. Espere 1–2 minutos a que el proyecto esté listo.

## Paso 2. Crear las tablas y las reglas de seguridad

1. Menú izquierdo → **SQL Editor** → **New query**.
2. Abra el archivo **`schema.sql`** (en la carpeta `jb-activos-web/supabase/` del repositorio), **copie todo su contenido**, péguelo en el editor y pulse **Run**.
3. Debe aparecer *Success. No rows returned*. Se puede volver a ejecutar sin problema.

> Este archivo crea las tablas, el depósito privado de fotos `fotos` y las reglas por rol. Se **probó en un PostgreSQL real**: ejecución repetida sin errores, el primer usuario queda como administrador, un usuario sin rol no puede leer ni escribir, un inventariador no puede cambiarse el rol ni la configuración, y no se pueden repetir códigos.

## Paso 3. Permitir el ingreso con usuario y contraseña (sin confirmación por correo)

1. Menú izquierdo → **Authentication** → **Sign In / Providers** (o *Providers*) → **Email**.
2. Asegúrese de que **Email** esté activado y **desactive «Confirm email»** (la aplicación usa usuarios como `maria` y los convierte internamente en `maria@gmail.com`; no se envía ningún correo. El dominio interno se define en `EMAIL_DOMINIO` de `config.js` y debe ser un dominio real, porque Supabase rechaza dominios inexistentes («Email address … is invalid»)).
3. Guarde (*Save*).

## Paso 4. Copiar la dirección y la clave pública

1. Menú izquierdo → **Project Settings** (engranaje) → **API** (o *Data API*).
2. Copie:
   * **Project URL** — algo como `https://abcdwxyz.supabase.co`
   * **anon public key** (clave «anon» / «publishable»): una cadena larga.
3. **NO copie ni use la clave «service_role»**: es secreta. La clave «anon» es pública por diseño; la protección está en las reglas del Paso 2.

## Paso 5. Poner esos dos datos en la aplicación

Abra el archivo **`config.js`** del sitio con el Bloc de notas y complete:

```
export const CONFIG_WEB = {
  SUPABASE_URL: 'https://abcdwxyz.supabase.co',
  SUPABASE_ANON_KEY: 'sb_publishable_...(su clave pública, larga)...',
  EMAIL_DOMINIO: 'gmail.com',
};
```

Guarde el archivo (con comillas simples, sin borrar comas ni llaves).

# 4. Publicar el sitio

Elija **una** de las opciones. Todas dan una dirección `https://…` (necesaria para instalar la PWA y usar cámara y GPS).

## Opción A (la más simple): Netlify «Drop»

1. Descargue el sitio ya empaquetado: **`releases/JB-Activos-Web_sitio.zip`** del repositorio y **descomprímalo**.
2. Edite `config.js` (Paso 5).
3. Entre a **app.netlify.com/drop**, cree una cuenta gratuita y **arrastre la carpeta** descomprimida a la página.
4. Netlify le entrega una dirección como `https://nombre-aleatorio.netlify.app`. Puede cambiar el nombre en *Site configuration → Change site name*.

Para actualizar: edite o reemplace archivos y arrastre la carpeta de nuevo (*Deploys → Drag and drop*).

## Opción B: GitHub Pages

1. Edite `jb-activos-web/config.js` en el repositorio y guarde (*Commit*).
2. Repositorio → **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Incorpore la rama de trabajo a **`main`** (el flujo `jb-activos-web.yml` publica al hacer cambios en `main`).
4. La dirección será `https://SU_USUARIO.github.io/Factura/` (la ve en *Settings → Pages*).

> El repositorio es **público**: el archivo `config.js` con su URL y clave «anon» quedaría visible. Eso es aceptable por diseño (la clave «anon» es pública), pero si prefiere no exponerlo, use la Opción A.

## Opción C: solo practicar (modo DEMO)

Deje `config.js` vacío y abra `index.html` desde cualquier hosting (o desde `http://localhost`). No necesita Supabase.

# 5. Instalar la aplicación en el teléfono o la computadora

| Dispositivo | Pasos |
|---|---|
| **Android (Chrome)** | Abra la dirección → menú ⋮ → **Instalar aplicación** (o *Agregar a la pantalla principal*). Aparece el ícono **JB-Activos** |
| **iPhone / iPad (Safari)** | Abra la dirección en Safari → botón **Compartir** → **Añadir a pantalla de inicio** |
| **Windows / Mac (Chrome o Edge)** | Abra la dirección → ícono de instalar en la barra de direcciones → **Instalar** |

Permita el uso de **cámara** y **ubicación** cuando el navegador lo pida (para fotos y GPS del edificio).

# 6. Primer ingreso, usuarios y roles

![Pantalla de ingreso](figuras/w01_login.png)

1. **El primer usuario que se registra queda como Administrador.** Abra la dirección, pulse **Solicitar acceso**, escriba usuario (minúsculas, sin espacios: `admin`), nombre y contraseña (mínimo 6 caracteres) → **Enviar solicitud**. Ingresará directamente.
2. Los demás pueden:
   * **Solicitar acceso** ellos mismos (quedan **PENDIENTES** hasta que el administrador les asigne un rol), o
   * ser creados por el administrador en **Configuración → Usuarios → + Nuevo usuario** (con rol y contraseña inicial).
3. **Roles:**

| Rol | Puede |
|---|---|
| **ADMIN** | Todo: configuración, usuarios, catálogo, codificar, fichas, reportes, Unidad AF, intercambio |
| **INVENTARIADOR** | Edificios, catálogo, codificar, stickers, fichas y fotos, reportes, intercambio |
| **ALMACEN** (Unidad de Activos Fijos) | Módulo de almacén, fichas y reportes (solo lectura del resto) |
| **PENDIENTE** | Nada, hasta que el administrador lo habilite |

![Usuarios y roles (administrador)](figuras/w14_usuarios.png)

4. Cada usuario puede cambiar su contraseña en **Configuración → Conexión y cuenta**. El administrador puede **desactivar** usuarios en cualquier momento.

![Pantalla de inicio con el avance por inventariador](figuras/w02_inicio.png)

# 7. Uso del sistema, paso a paso

El menú superior cambia según su rol. En el celular se desplaza hacia los lados.

![Vista en un teléfono](figuras/w11_movil.png)

## 7.1 Configuración inicial (Administrador)

**Configuración → Entidad:** nombre, sigla, empresa ejecutora, título del servicio, pie de página, **logos** y tamaño de la hoja de stickers (columnas × filas). **Guardar entidad.**

**Configuración → Codificación:** longitudes de los segmentos del código. El código impreso lleva 3 guiones (la cuenta y el auxiliar contable van unidos, **sin punto**) y **no puede pasar de 15 caracteres** (máximo 12 dígitos). Por defecto 3-2-2-3-2: `025-02-35021-01`. La pantalla avisa en rojo si se excede. **Defina esto antes de codificar y use la misma configuración en la app móvil.**

![Longitudes del código](figuras/w13_config_cod.png)

**Configuración → Unidad AF:** active el módulo de almacén, escriba el nombre de la unidad y quién firma las entregas.

## 7.2 Catálogo contable desde Excel

![Catálogo](figuras/w05_catalogo.png)

**Catálogo → Plantilla** descarga el Excel modelo; llénelo y use **Importar Excel**. Estructura exacta (la misma de la app móvil):

* Hoja **`PLAN_DE_CUENTAS`**: `COD_CTA`\*, `PARTIDA`, `DESCRIPCION_PARTIDA`, `CUENTA`, `DESCRIPCION_CUENTA`\*, `TIPO_FICHA` (GENERAL, VEHICULO o INMUEBLE).
* Hoja **`AUXILIARES`**: `COD_CTA`\* (cuenta a la que pertenece), `COD_AUX` (**si queda vacío, el sistema asigna el siguiente número de esa cuenta**), `DES_AUXILIAR`\*, `TIPO_FICHA`.
* (\*) obligatorias. Reimportar no duplica; las filas con error se informan y las demás se cargan. Detalle completo en el *Manual de instalación y pruebas*, anexo 14.6.

También puede crear cuentas y auxiliares a mano (**+ Cuenta**, **+ Auxiliar**): el código del auxiliar se propone solo.

## 7.3 Edificios, ambientes y responsables

![Edificios y ambientes](figuras/w04_edificios.png)

* **Edificios → + Edificio**: código sugerido, descripción, sector, dirección, **GPS (📍 Capturar)**, responsable y cargo.
* **Ambientes** (botón de cada edificio → **+ Ambiente**): el **responsable** se elige de una **lista desplegable** con los nombres ya registrados, o con **«➕ Registrar otro nombre…»** para añadir uno nuevo.

## 7.4 Codificar un ambiente

![Codificar ambiente](figuras/w06_codificar.png)

1. **Codificar** → elija **edificio** y **ambiente**.
2. **+ Agregar** → busque el tipo de activo (sillas, mesas…) y ponga la **cantidad**. Si el tipo no existe, use **+ Nuevo auxiliar** (el código se propone solo).
3. **Generar N códigos.** El sistema asigna la cuenta y el correlativo (que **reinicia en 1** por ambiente + cuenta + auxiliar) y muestra los códigos, por ejemplo `001-01-01.02-01 … 03`.

> **Varios usuarios a la vez:** la base de datos no permite códigos repetidos; si otra persona tomó el mismo correlativo un instante antes, el sistema reintenta con el siguiente libre. Aun así, la regla de oro se mantiene: **un ambiente = un inventariador**.

> **La codificación requiere conexión** (para garantizar códigos únicos). Sin señal, use la app móvil.

## 7.5 Stickers

**Stickers** → filtre por edificio/ambiente (después de codificar ya aparecen marcados los recién creados), indique la **posición inicial** en la hoja y **Generar PDF**. Confirme **«Sí, marcar»** para registrar que se imprimieron. Cada sticker lleva entidad, código, QR, edificio, ambiente, auxiliar, logo y sigla. Imprima a **escala 100 %** en hojas A4 autoadhesivas.

## 7.6 Fichas, fotografías y fichas técnicas

![Ficha técnica de vehículo con 4 fotos](figuras/w07_ficha_vehiculo.png)

**Fichas** → filtros (edificio, ambiente, *pendientes*, *sin sticker*, *anulados*, búsqueda) → toque un activo:

* Complete descripción, **estado** (obligatorio), material, color, marca, serie, dimensiones, costo, responsable (lista desplegable) y observación.
* **Fotografías:** pulse el recuadro y elija **cámara** o **galería**. Se reducen automáticamente (máx. 1200 px) y se suben al depósito privado.
* **Vehículos** (pesados/livianos) e **inmuebles**: aparecen campos técnicos para **revalúo / avalúo técnico** y **4 fotos** (frente, posterior, lateral derecho, lateral izquierdo; o fachada, lateral/interior, cubierta, detalle).
* **📄 PDF**: ficha individual del activo (general, vehículo o inmueble) con las fotos.
* **⧉ Duplicar**: crea copias idénticas (p. ej. 30 pupitres).
* **Guardar.**

## 7.7 Eliminar y anular códigos

* **Antes de imprimir el sticker:** marque los activos en la lista de *Fichas* y pulse **🗑 Eliminar seleccionados**. Los correlativos restantes se **renumeran** sin dejar huecos.
* **Después de imprimir:** no se elimina; en la ficha use **🚫 Anular código** (motivo + opción de crear un **reemplazo**). El correlativo queda reservado.
* **Reportes → Códigos anulados** (PDF o Excel), agrupado por **edificio y ambiente**.

## 7.8 Reportes

![Reportes](figuras/w08_reportes.png)

* **Reporte de Asignación** (por ambiente, auxiliar y estado; la columna PENDIENTE es el control de cierre).
* **Códigos anulados** (PDF/Excel).
* **Acta de visita** (elija el edificio; fecha y firmantes opcionales).

![Ejemplos de PDF: stickers, reporte de asignación y reporte de anulados](figuras/pdf_a.png)

![Ejemplos de PDF: ficha técnica de vehículo (2 páginas) y acta de conformidad](figuras/pdf_b.png)

## 7.9 Unidad de Activos Fijos (almacén)

Activo solo si el administrador lo habilitó. Flujo: **Acta de conformidad (proveedor) → Ingreso a almacén → Salida de almacén → Acta de entrega a la unidad solicitante.**

![Acta de conformidad del proveedor](figuras/w09_acta.png)

1. **1 · Recepción → + Nueva acta de conformidad:** proveedor, NIT, documento de respaldo, comisión de recepción y los activos recibidos (tipo, descripción, marca, modelo, cantidad, costo). **Guardar acta y generar PDF** (`ACP-0001/año`).
2. **Registrar ingreso:** elija el edificio y ambiente de almacén. Los activos se **codifican** y quedan **EN ALMACÉN** (formulario `IAF-0001/año`). Imprima sus stickers.
3. **2 · En almacén:** marque los activos que salen → **Entregar:** unidad solicitante, quien recibe y **destino**. Se generan el **Formulario de Salida** (`SAF-…`) y el **Acta de Conformidad de Entrega** (`ACE-…`). Si el destino es otro ambiente, el activo se **recodifica** (reimprima el sticker; el código anterior queda registrado).
4. **3 · Documentos:** reimpresión de cualquier PDF.

![En almacén y entrega](figuras/w10_almacen.png)

![Ejemplos de PDF: ingreso a almacén, salida y acta de visita](figuras/pdf_c.png)

> Los modelos de documento son adaptaciones basadas en normativa y manuales públicos (ver el *Manual de la Unidad de Activos Fijos*); su entidad puede tener formularios propios.

## 7.10 Intercambio con la app móvil y respaldos

![Intercambio](figuras/w12_intercambio.png)

* **Importar ZIP / Excel:** paquetes de resultados de la app móvil. No duplica; informa conflictos (mismo código en otro activo) y errores.
* **Paquete de trabajo para la app móvil:** edificio + ambientes elegidos + catálogo + configuración, **sin activos**.
* **Paquete de resultados del edificio**, **Excel completo** y **ZIP con Excel + fotos** (respaldo y entrega).
* **Plantilla del catálogo.**

## 7.11 Novedades de la versión 1.1

**Eliminar cuentas y auxiliares.** En *Catálogo* marque casillas (o **Seleccionar todo**) y pulse **Eliminar seleccionados**. Se eliminan las que no tienen activos; las que sí tienen quedan bloqueadas y se informa.

**Configuración sin pérdidas.** Lo que escriba en *Entidad* y los logos que elija **ya no desaparecen** cuando la pantalla se refresca sola (cada 45 s en línea) ni al cambiar de pestaña; se conserva el borrador hasta pulsar **Guardar**. Los logos muestran vista previa inmediata.

**Sticker con el nombre completo de la entidad.** El texto se reduce y usa hasta 3 líneas; los encabezados de todos los PDF también ajustan nombres largos.

**🗓 Planificación (coordinador).** Cree una tarea por inventariador móvil: usuario, código `INVn`, fechas, instrucciones y ambientes. Desde la fila descargue la **📁 Carpeta de trabajo** (ZIP con `inventario.xlsx`, logos en `config/`, `LEEME_INVENTARIADOR.txt`, `ORDEN_DE_TRABAJO_INVn.pdf` y `plan.json`) y la **📄 Orden** en PDF. La tabla muestra avance, cruces de asignación y ambientes sin asignar. Estados: PLANIFICADA, CARPETA ENTREGADA, EN CAMPO, ENTREGADA, CONSOLIDADA. El plan se guarda en la tabla `config` (clave `plan`): **no requiere cambios de SQL**. El inventariador ve su asignación en *Inicio*.

**Importación de entregas móviles.** Reconoce el ZIP por `plan_id` o por el código de inventariador, aunque el ZIP esté dentro de una carpeta; sube fotos de 4 en 4; avisa de descripciones de catálogo diferentes y cuentas inexistentes; marca la tarea *ENTREGADA*. Los códigos repetidos se muestran como **conflictos**, sin sobrescribir, y el botón **Resolver** asigna el siguiente correlativo libre y deja el sticker como pendiente de reimpresión.

Flujo completo: *Manual de coordinación e inventariadores móviles*.

## 7.12 Novedades de la versión 1.2

**Código sin punto.** La cuenta y el auxiliar contable se unen en un solo bloque: `EDIF-AMB-CTAAUX-CORR` (`025-02-35021-01`). Por defecto el auxiliar tiene 3 dígitos. Si su proyecto ya tenía activos con otro formato, sus códigos no cambian (solo se muestran sin punto).

**Paridad con la app móvil.** En *Fichas de activos* hay ahora **＋ Nuevo activo** (equivale al botón «Activo» del móvil: elige edificio, ambiente, auxiliar y cantidad de copias y abre la ficha) y **⧉ Copiar** en cada fila y en la ficha (copias idénticas con la misma ficha y fotos, correlativos consecutivos; disponible aunque el sticker ya esté impreso). Codificar, fichas con fotos, fichas técnicas de vehículo e inmueble, stickers, anulación, planificación y carpetas de trabajo funcionan igual que en el móvil.

**Unidad de Activos Fijos: recepción de activos codificados y Kardex.**
1. Al *Codificar* (o en la ficha, o en **＋ Nuevo activo**) marque **«Nueva adquisición (por ingresar a almacén)»**.
2. Complete la ficha y al menos una foto.
3. *📦 Unidad AF → 1 · Recepción → Por recepcionar*: seleccione los activos *listos para conformidad* (los incompletos muestran qué les falta) → **Recepcionar** → proveedor y comisión → se generan el **Acta de Conformidad** y el **Formulario de Ingreso a Almacenes** con el código ya asignado; los activos quedan EN ALMACÉN.
4. *2 · En almacén → Entregar* genera el **Formulario de Salida** y el **Acta de Conformidad de la unidad solicitante**.
5. *3 · Kardex*: por auxiliar contable, entradas, salidas y saldo en cantidad y en Bs, con el botón **Kardex (PDF)**. La salida descuenta del Kardex automáticamente.

![Recepción en la web](figuras/v32/a02_recepcion.png)

![Kardex en la web](figuras/v32/a03_kardex.png)

**Continuidad tras la consultoría.** *Intercambio → Exportar todo → ZIP con Excel + fotos (base completa)* produce el archivo que se carga en la app móvil (*7 · Paquetes → Cargar base de la web*) para quienes seguirán solo con el celular; la numeración de los nuevos códigos continúa sin repetirse.

# 8. Flujo recomendado de un proyecto combinando ambas herramientas

1. **Coordinador (Web):** configura entidad y codificación, importa el catálogo, crea edificios y ambientes, crea los usuarios.
2. **Zona con internet:** cada inventariador ingresa a la Web desde su celular, codifica **su** ambiente, imprime stickers, llena fichas y fotos. El coordinador ve el avance en *Inicio*.
3. **Zona sin internet:** el coordinador crea en **Intercambio** el **paquete de trabajo** del edificio y los ambientes del inventariador; este lo instala en la **app móvil**, trabaja sin conexión y al volver **entrega el paquete de resultados**.
4. **Coordinador (Web):** **Intercambio → Importar ZIP**. Revisa conflictos (si los hay, siga el procedimiento del *Manual de usuario y metodología*, sección 10).
5. **Cierre:** *Reportes* (asignación, anulados, actas) y **ZIP con Excel + fotos** para la base institucional.

> **Importante:** un mismo ambiente no debe codificarse a la vez en la web y en la app móvil por personas distintas; asigne ambientes distintos a cada persona.

# 9. Trabajo con señal intermitente

* La aplicación instalada **abre sin conexión** (aparece una insignia «Sin conexión»).
* Sin señal puede **editar fichas y subir fotos**: se guardan en una **cola** («N por enviar») y se envían solas al volver la conexión, o con **Configuración → Conexión → Sincronizar ahora**.
* Sin señal **no** se puede: codificar, importar paquetes, crear documentos de almacén ni iniciar sesión por primera vez. Para eso use la app móvil o espere la señal.
* Los datos de otros usuarios se actualizan solos cada ~45 segundos en las pantallas de lista, o con *Sincronizar ahora*.
* Los PDF se generan **en el propio equipo** (no necesitan internet).

![Conexión y cuenta](figuras/w15_conexion.png)

# 10. Seguridad y respaldos

* **Contraseñas**: las gestiona Supabase Auth (cifradas); la aplicación nunca las guarda en texto.
* **Reglas por rol** en la base de datos (verificadas): usuarios sin rol no ven nada; solo el administrador cambia roles y configuración; los códigos son únicos.
* **Fotografías** en un depósito **privado**; se muestran con enlaces temporales.
* La clave **anon** es pública; **jamás** publique ni use la clave `service_role`.
* **Respaldo propio:** cada semana (y al cerrar cada edificio) use **Intercambio → ZIP con Excel + fotos** y guárdelo fuera de la nube. Supabase también ofrece copias automáticas en planes de pago.
* **Desactive** a quien deje el proyecto (Configuración → Usuarios).
* Al usar un equipo compartido, pulse **Salir** al terminar.
* Esta aplicación **no incluye el sistema de licencia/activación por equipo** de la app móvil: el control de acceso lo dan los usuarios y roles de su propio servidor.

# 11. Guion de pruebas (con resultados esperados)

| N.º | Prueba | Resultado esperado | ✔ |
|---|---|---|---|
| 1 | Abrir la dirección en el celular y en la PC | Aparece la pantalla de ingreso; el modo indica **EN LÍNEA** (o DEMO si no configuró Supabase) | |
| 2 | Registrar el primer usuario `admin` | Ingresa como ADMIN | |
| 3 | Instalar la PWA (§5) | Ícono JB-Activos; abre sin barra del navegador | |
| 4 | Configuración → Probar conexión | Todas las líneas con ✓ (tablas y almacenamiento «fotos») | |
| 5 | Configuración → Entidad: guardar nombre y logo | «Configuración guardada»; el logo sale en los PDF | |
| 6 | Longitudes 3-2-2-2-5 | Mensaje rojo «18 caracteres… máximo 15»; no deja guardar | |
| 7 | Importar la plantilla del catálogo | «4 cuentas y 6 auxiliares importados»; al reimportar no se duplican | |
| 8 | Crear edificio `001`, ambientes `01` y `02`; responsable con «Registrar otro nombre…» | El nombre queda disponible en la lista de los demás ambientes | |
| 9 | Crear usuario `inv1` (INVENTARIADOR) y `alm1` (ALMACEN) | Cada uno ve solo su menú; `alm1` no ve Codificar ni Configuración | |
| 10 | `inv1` en otro dispositivo: codificar 3 sillas en el ambiente 01 | Códigos `001-01-01.02-01…03` | |
| 11 | **Dos usuarios a la vez** codifican en el MISMO ambiente y auxiliar | Los códigos **no se repiten** (continúan el correlativo) | |
| 12 | `admin` abre *Inicio* | Ve el avance de `inv1` (codificados / pendientes) | |
| 13 | `inv1`: ficha con estado y 1 foto → Guardar | «Ficha guardada»; `admin` ve la foto desde otro equipo | |
| 14 | Auxiliar de tipo vehículo: placa, categoría y 4 fotos → 📄 PDF | PDF «FICHA TÉCNICA DE VEHÍCULO PARA REVALÚO TÉCNICO» con las 4 fotos | |
| 15 | Stickers → Generar PDF → «Sí, marcar» | PDF con QR; los activos pasan a «impreso» | |
| 16 | Eliminar un activo **sin** sticker | Se renumeran los correlativos | |
| 17 | Anular un activo **con** sticker (con reemplazo) | Queda ANULADO; el reemplazo toma el siguiente correlativo | |
| 18 | Reportes: asignación, anulados, acta de visita | Tres PDF correctos; el anulado aparece con motivo | |
| 19 | `alm1`: acta del proveedor → ingreso → salida | Documentos `ACP`, `IAF`, `SAF`, `ACE` numerados; activos recodificados al nuevo ambiente | |
| 20 | Intercambio → ZIP completo; luego **Importar** ese mismo ZIP | «Activos nuevos: 0 · Sin cambios: N» (no duplica) | |
| 21 | Paquete de trabajo → instalar en la app móvil → trabajar → paquete de resultados → importar en la Web | Los activos aparecen en la Web con sus fotos; conflictos informados si los hay | |
| 22 | Apagar el internet del celular, editar una ficha y subir una foto; volver a encender | Insignia «N por enviar» y luego se sincroniza | |
| 23 | Desactivar a `inv1` y probar su ingreso | No puede ingresar | |

**Criterio de aceptación:** 100 % OK en 2, 4, 7, 10, 11, 13, 17, 19, 20 y 22.

# 12. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| Dice **DEMO** aunque configuré Supabase | `config.js` sin guardar, con comillas dobles raras, o el navegador tiene la versión vieja | Revise `config.js`; en el navegador recargue con Ctrl+F5; en la PWA instalada, ciérrela y ábrala dos veces |
| «No hay conexión con el servidor» al ingresar | Sin internet o URL mal copiada | Verifique la URL (`https://…supabase.co`) y su conexión |
| «email rate limit exceeded» o «Supabase está intentando enviar un correo de confirmación» al registrar | «Confirm email» sigue activado en Supabase | Authentication → Sign In / Providers → Email → desactive «Confirm email» y guarde; borre el usuario en Authentication → Users si aparece; espere 1 minuto y reintente |
| «Email address … is invalid» al registrar | `EMAIL_DOMINIO` vacío o con un dominio inexistente | Use `EMAIL_DOMINIO: 'gmail.com'` en `config.js` |
| «Usuario o contraseña incorrectos» con un usuario nuevo | «Confirm email» sigue activo (Paso 3) | Desactívelo en Authentication → Providers → Email y cree de nuevo el usuario |
| Ingreso y veo «Acceso pendiente» | Aún sin rol | El administrador debe asignarle rol en Configuración → Usuarios |
| *Probar conexión* muestra ✗ en tablas | No se ejecutó `schema.sql` | Repita el Paso 2 |
| Error al subir fotos | Falta el depósito `fotos` | Ejecute de nuevo `schema.sql` (lo crea) |
| «relation … does not exist» | Idem | Idem |
| Los códigos importados dan error «no coincide con la codificación» | La web y la app tienen longitudes distintas | Use las mismas longitudes (Configuración → Codificación) en ambas |
| Las fotos no se ven | Enlace temporal vencido o sin permiso | Recargue; verifique que su rol esté activo |
| El proyecto Supabase «se pausó» | El plan gratuito pausa proyectos sin uso | Entre al panel de Supabase y pulse *Restore* |
| No puedo instalar la PWA | Se abrió con `http://` o desde un visor interno de WhatsApp | Abra la dirección `https://` en Chrome/Safari |

# 13. Estado de verificación (transparencia)

Se probó de forma automática y repetida, en un navegador real (Chromium), el **flujo completo en modo DEMO**: ingreso, configuración, importación del catálogo (incluido un Excel creado por la app móvil), edificios/ambientes con responsable, codificación, fichas con fotos, ficha técnica de vehículo, stickers, eliminación con renumeración, anulación con reemplazo, reportes y actas, módulo completo de la Unidad AF, exportación e importación sin duplicados, y la vista en teléfono. También se verificó que **la app móvil importa el Excel generado por la web** y que el **esquema SQL y las reglas de seguridad** funcionan en un PostgreSQL real.

Además se probó el **modo en línea contra un servidor Supabase simulado** (registro, primer usuario administrador, ingreso, usuarios creados por el administrador sin cerrar su sesión, catálogo, edificios, codificación con conflicto de código resuelto, fotos, recarga con sesión, cola sin conexión y «Probar conexión»).

**Lo que no pudo verificarse en el entorno de desarrollo:** la conexión contra **un proyecto Supabase real** (no hay acceso a su cuenta); la primera prueba real la hizo el usuario y destapó dos detalles (dominio de correo interno y «Confirm email»), ya corregidos y documentados. El código usa las funciones estándar de Supabase y la pantalla **Configuración → Probar conexión** le indica en 10 segundos si todo está bien conectado. Si algo falla en su primera prueba (Paso 5 y guion §11), envíe la captura del mensaje para corregirlo.

# 14. Anexos

## 14.1 Estructura de la base de datos (resumen)

`perfiles` (usuarios y roles) · `config` (entidad y codificación) · `edificios` · `ambientes` · `cuentas` · `aux_cta` · `activos` (un registro por activo; `codigo_num` único) · `docs_almacen` (actas y formularios, con sus ítems) · depósito de fotos `fotos`.

## 14.2 Archivos del proyecto

Desde 1.1 se añade `js/vistas4.js` (Planificación).


| Ruta | Contenido |
|---|---|
| `jb-activos-web/index.html`, `js/`, `estilos.css` | La aplicación |
| `jb-activos-web/config.js` | **Único archivo que usted edita** (URL y clave anon) |
| `jb-activos-web/supabase/schema.sql` | Tablas y reglas para pegar en Supabase |
| `jb-activos-web/vendor/` | Bibliotecas incluidas (funcionan sin conexión): Supabase, JSZip, SheetJS, jsPDF, QR |
| `.github/workflows/jb-activos-web.yml` | Revisión y publicación en GitHub Pages |
| `releases/JB-Activos-Web_sitio.zip` | Sitio listo para arrastrar a Netlify |

## 14.3 Glosario

**PWA:** página web que se instala y se comporta como aplicación. **Supabase:** servicio que aloja la base de datos, los usuarios y las fotos. **RLS:** reglas de seguridad por fila de la base. **Cola:** cambios guardados en el equipo esperando señal. **Paquete:** ZIP con `inventario.xlsx` y `fotos/`.
