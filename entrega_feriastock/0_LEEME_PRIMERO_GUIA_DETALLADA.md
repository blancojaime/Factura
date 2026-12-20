# FeriaStock · Guía detallada (para quien nunca lo hizo)

Todo con planes **gratuitos**. Tiempo: ~1 hora la primera vez.

## 0. Qué es cada archivo que descargaste

| Archivo | Para qué sirve | Dónde se usa |
|---|---|---|
| `1_SUPABASE_script_unico.sql` | Crea TODA la base de datos: tablas, seguridad, bucket de fotos | Se **pega en Supabase** (Paso 2) |
| `1_SUPABASE_opcional_pruebas_NO_EJECUTAR_EN_PRODUCCION.sql` | Pruebas del programador | **No lo uses** (puedes ignorarlo) |
| `5_ARREGLO_permisos_si_sale_permission_denied.sql` | Solo si ya ejecutaste una versión anterior del script y sale *permission denied for table usuarios* | Se pega en Supabase igual que el script único (Paso 2) |
| `2_env.local.EJEMPLO` | Plantilla con tus 2 claves de Supabase | Se renombra a `.env.local` (Paso 4) |
| `3_despliegue/vercel.json` y `_redirects` | Configuración para Vercel / Cloudflare | Ya vienen **dentro** del ZIP; solo por si los necesitas sueltos |
| `4_FeriaStock_proyecto_completo.zip` | La aplicación completa (código) | Se descomprime en tu computadora (Paso 3) |

**Qué NO debes hacer nunca:** compartir la clave `service_role` / `secret` de Supabase. La app solo usa la clave **anon/publishable**, que es pública por diseño (la seguridad la da la base de datos).

---
## 1. Crear tu proyecto en Supabase (la base de datos)

1. Abre <https://supabase.com> → **Start your project** → crea cuenta (con GitHub o correo).
2. Pulsa **New project**.
   - **Name:** `feriastock`
   - **Database Password:** inventa una clave larga y **guárdala** (anótala en papel).
   - **Region:** `South America (São Paulo)` (la más cercana a Bolivia).
   - **Pricing plan:** Free.
3. Pulsa **Create new project** y espera 1–2 minutos hasta que desaparezca "Setting up project".

## 2. Crear las tablas y la seguridad (pegar el SQL)

1. En el menú de la izquierda pulsa **SQL Editor** (ícono `>_`).
2. Pulsa **New query** (o "+").
3. Abre el archivo **`1_SUPABASE_script_unico.sql`** en el Bloc de notas (clic derecho → Abrir con → Bloc de notas).
4. **Ctrl + A** (seleccionar todo) → **Ctrl + C** (copiar).
5. Vuelve a Supabase, haz clic en el cuadro grande de texto, **Ctrl + V** (pegar).
6. Pulsa el botón verde **Run** (abajo a la derecha). Si pregunta algo sobre "RLS / destructive", acepta (es normal: crea tablas).
7. Debe aparecer abajo: **"Success. No rows returned"**.
8. **Comprueba:**
   - Menú **Table Editor**: ves tablas `negocios`, `usuarios`, `productos`, `ventas`, `fiados`, etc.
   - Menú **Storage**: ves un bucket llamado **`fotos`** (privado).

> ⚠️ Ejecútalo **una sola vez**. Si lo corres dos veces verás errores "already exists". Si te pasa, lo más fácil es crear otro proyecto nuevo (el plan gratis permite 2) y repetir.

### 2.1 Permitir entrar con celular + PIN
1. Menú **Authentication** → **Sign In / Providers** (o *Providers*) → **Email**.
2. Deja **Enable Email provider** activado y **desactiva "Confirm email"**. **Save**.
   (La app usa `71234567@feriastock.app` como correo interno; no se envía ningún correo real.)

### 2.2 Copiar tus 2 claves
1. Menú **Project Settings** (engranaje) → **API Keys** (en algunos paneles: *API*).
2. Copia y guarda en un bloc de notas:
   - **Project URL** → algo como `https://abcdefgh.supabase.co`
   - **anon public** (o *publishable*) key → una cadena larga que empieza con `eyJ...` o `sb_publishable_...`

---
## 3. Preparar la aplicación en tu computadora (Windows)

### 3.1 Instalar Node.js (una vez)
1. Entra a <https://nodejs.org> y descarga la versión **LTS** (botón verde). Instálala con "Siguiente" en todo.
2. Para comprobar: presiona la tecla **Windows**, escribe `cmd`, Enter. Escribe `node -v` y Enter. Debe mostrar `v20...` o mayor.

### 3.2 Descomprimir el proyecto
1. Clic derecho en **`4_FeriaStock_proyecto_completo.zip`** → **Extraer todo…** → elige `C:\` (queda `C:\feriastock`).
2. Entra a la carpeta: debe verse `package.json`, `src`, `public`, `supabase`…
   *(Si queda una carpeta dentro de otra, entra hasta ver `package.json`.)*

### 3.3 Poner tus claves (archivo `.env.local`)
1. Copia **`2_env.local.EJEMPLO`** dentro de la carpeta del proyecto (donde está `package.json`).
2. Ábrelo con el Bloc de notas y reemplaza:
   ```
   VITE_SUPABASE_URL=https://abcdefgh.supabase.co
   VITE_SUPABASE_ANON_KEY=eyJ...tu clave...
   ```
   (sin comillas ni espacios).
3. **Guardar como:** nombre `.env.local` (con el punto al inicio), tipo **"Todos los archivos"**. (Si Windows le agrega `.txt`, renómbralo quitando `.txt`; activa "Extensiones de nombre de archivo" en el menú Ver del Explorador.)

### 3.4 Encenderla
1. En el Explorador, dentro de la carpeta del proyecto, haz clic en la barra de dirección, escribe `cmd` y Enter.
2. Ejecuta, uno por uno:
   ```
   npm install
   npm run dev
   ```
3. Abre en Chrome **`http://localhost:5173`**. Verás la pantalla verde de FeriaStock.
   Para detenerla: en la ventana negra, **Ctrl + C**.

---
## 4. Usarla por primera vez (en este orden)

1. **Crear mi negocio** → nombre del negocio, tu nombre, celular (8 números) y un **PIN de 6 números**.
2. **Más → Puestos y vendedores**
   - Crea un puesto (ej. `Puesto 3`).
   - **Agregar vendedor:** nombre, celular, PIN de 6 números, puesto. (Anota el celular y PIN para dárselos.)
3. **Más → Mi clave de autorización**: elige 6 números. Con ella tú autorizas a un vendedor a vender por debajo del precio mínimo.
4. **Mercadería → Nuevo**
   - *Calzado:* foto (cámara o galería), nombre, tipo, tu costo, precio de venta, precio mínimo, y cuántos **pares por talla**.
   - *Telas:* tipo "Telas", costo y precio **por metro**, y cada **rollo con sus metros**.
   - Todo entra al **Depósito**.
5. **Más → Traspasos al puesto → Nuevo**: elige el puesto, toca los productos, escribe cantidades → **Confirmar**. Sale la **Nota de traspaso** → botón **Descargar / Enviar PDF**.
6. El vendedor entra con su celular + PIN. Verá **solo** lo que le enviaste (y nunca los costos).

**Venta (vendedor):** toca la foto → elige talla (o escribe metros, ej. `2,5`) → ajusta el precio si regateó → **Siguiente** → **Efectivo / QR / Fiado**.
**Fin del día (vendedor):** pestaña **Cierre** → escribe el efectivo que entrega (rojo = falta, verde = cuadra) → **Enviar cierre** → **Descargar / Enviar PDF**.
**Dueño:** **Más → Cierres del día** para ver y aprobar; **Pedidos de anulación**; **Historial de cambios**.

---
## 5. Publicarla en Internet (para usarla en los celulares)

### Opción A — usando el repositorio de GitHub que ya existe (recomendada)
La app ya está en `blancojaime/Factura`, rama `claude/quirky-curie-x3zsye`, carpeta `feriastock`.
1. Crea cuenta en <https://vercel.com> con **Continue with GitHub** y autoriza.
2. **Add New… → Project** → busca `Factura` → **Import**.
3. En **Root Directory** pulsa *Edit* y elige **`feriastock`**.
4. Framework Preset: **Vite** (se detecta solo).
5. Abre **Environment Variables** y agrega (las mismas del paso 2.2):
   - `VITE_SUPABASE_URL` = tu URL
   - `VITE_SUPABASE_ANON_KEY` = tu clave anon
6. **Deploy**. En ~1 minuto te da una dirección tipo `https://factura-xxxx.vercel.app`.
7. **La rama:** Vercel publica la rama principal. Si tu app está en la rama `claude/quirky-curie-x3zsye`: en el proyecto → **Settings → Git → Production Branch** escribe `claude/quirky-curie-x3zsye` y **Save**, luego **Deployments → Redeploy**. (O fusiona esa rama a `main` en GitHub.)
8. En Supabase → **Authentication → URL Configuration** → **Site URL**: pega tu dirección de Vercel → Save.

### Opción B — subir el ZIP a un GitHub nuevo
1. En <https://github.com> → **New repository** → nombre `feriastock` → Create.
2. Pulsa **uploading an existing file**, arrastra **el contenido** de la carpeta descomprimida (que se vea `package.json` al subir; **no** subas `.env.local` ni `node_modules`) → **Commit changes**.
3. Sigue la Opción A, pero deja **Root Directory vacío** (aquí `package.json` está en la raíz).

### Opción C — Cloudflare Pages
**Workers & Pages → Create → Pages → Connect to Git** → repositorio → *Root directory* `feriastock` (o vacío en la opción B) → *Build command* `npm run build` → *Output* `dist` → agrega las 2 variables → Deploy. (`_redirects` ya está incluido.)

> La dirección debe ser **https** (Vercel y Cloudflare ya lo son). Sin https no funcionan la cámara, la instalación ni la clave sin internet.

---
## 6. Instalar en los celulares de los vendedores

**Android (Chrome):** abre tu dirección → menú **⋮** → **Instalar aplicación** → Instalar.
**iPhone (Safari, no Chrome):** abre tu dirección → botón **Compartir** (cuadro con flecha) → **Agregar a pantalla de inicio** → Agregar.

Entra **una vez con internet** (inicia sesión y espera 10 segundos) para que baje el catálogo y las fotos. Después funciona sin señal.

## 7. Prueba en modo avión (hazla antes de salir a la feria)
1. Con la app instalada y la sesión iniciada, activa **modo avión**. Arriba debe ponerse **naranja**.
2. Haz 2 ventas (una efectivo, una fiado) y un gasto con foto.
3. Cierra la app del todo y ábrela: debe abrir y mostrar tus ventas.
4. Quita el modo avión: arriba pasa a **azul** y luego **verde**. En el celular del dueño aparecen las ventas.
5. **Cierre → Descargar / Enviar PDF**: en el celular se abre el menú de compartir (elige WhatsApp).

---
## 8. Si algo falla

| Lo que ves | Qué hacer |
|---|---|
| "Falta configurar Supabase" | No existe `.env.local` o tiene errores. Revisa el paso 3.3 y reinicia `npm run dev`. En Vercel: revisa las variables y **Redeploy**. |
| "permission denied for table usuarios" (aviso rojo) | Falta dar permisos a las tablas. En Supabase → SQL Editor → New query, pega **`5_ARREGLO_permisos_si_sale_permission_denied.sql`** → Run. Es seguro ejecutarlo varias veces. (El script único nuevo ya lo incluye.) |
| "Celular o clave incorrectos" | El PIN debe ser de 6 números. Si lo creó el dueño, confirma celular y PIN con él. |
| "No se pudo iniciar sesión… Confirm email" | Falta el paso 2.1 (desactivar *Confirm email*). |
| "Ese celular ya tiene una cuenta" | Ese celular ya se registró. Usa otro o entra con su PIN. |
| El SQL dice "already exists" | Ya lo ejecutaste antes. Crea un proyecto nuevo y pégalo una sola vez. |
| "new row violates row-level security" (en el aviso rojo de problemas) | El usuario no tiene permiso para eso (es la seguridad funcionando). Avisa al dueño. |
| El vendedor no ve productos | El dueño aún no le hizo un **traspaso** a su puesto, o el vendedor no tiene puesto asignado. |
| No salen las fotos de los productos | Entra con internet y espera; se descargan al sincronizar. |
| En computadora, "Enviar PDF" solo descarga | Es normal: el menú de WhatsApp aparece en celulares. En PC se descarga el archivo. |
| iPhone no instala | Debe abrirse con **Safari** y ser una dirección **https**. |
| La app dejó de cargar datos tras días | El plan gratis de Supabase se **pausa tras 7 días sin uso**: entra a supabase.com y pulsa *Restore project*. |

## 9. Cuidados
- Guarda la contraseña de la base de datos y tus claves en papel.
- Una vez por mes: Supabase → **Table Editor** → exporta `ventas`, `fiados` y `gastos` (botón *Export → CSV*) como respaldo.
- Al cambiar de celular o si un vendedor se va: **Más → Puestos y vendedores → Desactivar acceso**.
- Límites gratis de Supabase: 500 MB de base de datos y 1 GB de fotos (≈ 10.000 fotos de 100 KB).
