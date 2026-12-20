# FeriaStock · Guía paso a paso (base de datos, despliegue e instalación)

Tiempo total: unos 40 minutos. Todo se hace con planes **gratuitos**. Los pasos marcados 🧑 los haces tú; el código ya está listo.

---
## PARTE A · Base de datos en Supabase

### A1 · Crear la cuenta y el proyecto 🧑
1. Entra a <https://supabase.com> → **Start your project** → ingresa con GitHub o correo.
2. **New project**. Nombre: `feriastock`. Región: **South America (São Paulo)**.
3. Inventa una **Database Password** y guárdala en un lugar seguro (no la usarás en la app).
4. Espera 1–2 minutos a que diga que el proyecto está listo.

### A2 · Crear las tablas y la seguridad 🧑
1. Menú izquierdo → **SQL Editor** → **New query**.
2. Abre en tu computadora el archivo `feriastock/supabase/01_esquema_y_seguridad.sql`, copia **todo** y pégalo → **Run**. Debe decir *Success. No rows returned*.
3. Otra vez **New query** → pega **todo** `feriastock/supabase/03_complementos.sql` → **Run**. (Siempre en este orden: primero 01, luego 03.)
4. Otra vez **New query** → pega **todo** `04_permisos_tablas.sql` → **Run** (da permisos de lectura a las tablas; sin esto sale *permission denied*).
5. **No ejecutes** `02_pruebas_seguridad.sql` (es solo para pruebas del programador).
6. Comprueba: menú **Table Editor** debe mostrar `negocios`, `usuarios`, `productos`, `ventas`… y **Storage** debe mostrar el bucket `fotos` (privado).

### A3 · Permitir entrar con celular y PIN 🧑
1. **Authentication → Providers → Email**: deja **Enable Email provider** activado y **desactiva "Confirm email"** → **Save**.
   (La app usa `celular@feriastock.app` como correo interno; no se envía ningún correo.)
2. **Authentication → Sign In / Providers → Password**: verifica que el largo mínimo sea **6**.

### A4 · Copiar las claves 🧑
1. **Project Settings (engranaje) → API Keys** (o *API*).
2. Copia la **Project URL** (`https://xxxx.supabase.co`) y la clave **anon / publishable**.
   ⚠️ Nunca uses ni compartas la clave `service_role` / `secret`.

---
## PARTE B · Probar en tu computadora 🧑
```bash
git fetch origin claude/quirky-curie-x3zsye
git checkout claude/quirky-curie-x3zsye
cd feriastock
cp .env.example .env.local
```
Abre `.env.local` y pega tus dos datos:
```
VITE_SUPABASE_URL=https://TU-PROYECTO.supabase.co
VITE_SUPABASE_ANON_KEY=tu-clave-anon
```
```bash
npm install
npm run dev
```
Abre `http://localhost:5173` → **Crear mi negocio**.

### Primer uso (orden recomendado)
1. **Crear mi negocio** (nombre, tu nombre, celular, PIN de 6 números).
2. **Más → Puestos y vendedores**: crea un puesto (ej. "Puesto 3") y luego un vendedor (celular + PIN de 6 números + puesto).
3. **Más → Mi clave de autorización**: define tu clave de 6 números (para autorizar ventas bajo el mínimo).
4. **Mercadería → Nuevo**: foto, nombre, costo, precio, mínimo y cuántos pares por talla (o rollos y metros). Queda en el Depósito.
5. **Más → Traspasos → Nuevo**: envía mercadería al puesto → aparece la **Nota de traspaso** con el botón *Descargar / Enviar PDF*.
6. Entra desde otro celular (o ventana privada) como vendedor y vende.

> Las pruebas de seguridad que ya pasaron (36) comprueban que el vendedor **no** ve costos, no borra ventas y no ve otros negocios.

---
## PARTE C · Publicar en Internet (Vercel) 🧑
1. Crea cuenta en <https://vercel.com> con tu GitHub.
2. **Add New → Project** → elige el repositorio `Factura`.
3. **Root Directory: `feriastock`** (importante, porque el repositorio tiene otros proyectos).
4. Framework: **Vite** (lo detecta solo). Build command `npm run build`, output `dist`.
5. **Environment Variables**: agrega `VITE_SUPABASE_URL` y `VITE_SUPABASE_ANON_KEY` (los mismos valores).
6. **Deploy**. Te dará una dirección como `https://feriastock.vercel.app`.
7. En Supabase → **Authentication → URL Configuration**: pon esa dirección en **Site URL**.
8. Por defecto Vercel publica la rama principal. Si tu trabajo está en la rama `claude/quirky-curie-x3zsye`, en Vercel → Settings → Git cambia **Production Branch**, o fusiona esa rama a `main`.

### Alternativa: Cloudflare Pages
**Workers & Pages → Create → Pages → Connect to Git** → repositorio `Factura` → *Root directory* `feriastock`, *Build command* `npm run build`, *Output* `dist`, y las 2 variables de entorno. (`public/_redirects` ya está incluido.)

⚠️ Debe ser **https** (la cámara, la instalación y la clave offline lo exigen).

---
## PARTE D · Instalar en los celulares de los vendedores 🧑
**Android (Chrome):** abrir la dirección → menú ⋮ → **Instalar aplicación** (o *Agregar a la pantalla principal*) → Instalar.
**iPhone (Safari, no Chrome):** abrir la dirección → botón Compartir ⬆️ → **Agregar a pantalla de inicio** → Agregar.
Entra **una vez con internet** para que baje el catálogo y las fotos. Después ya funciona sin señal.

---
## PARTE E · Prueba en modo avión (lista de chequeo) 🧑
Con la app instalada y ya con sesión iniciada:
1. Activa **modo avión**. Arriba debe ponerse **naranja**: *Sin señal · Guardando en el celular*.
2. Haz 2 ventas (una en efectivo, una fiado) y anota un gasto con foto.
3. Cierra la app por completo y ábrela de nuevo (sigue sin señal): debe abrir con el catálogo y tus ventas.
4. Desactiva el modo avión: arriba pasa a **azul** *Sincronizando…* y luego a **verde** *En línea*.
5. En el celular del dueño aparecen las ventas, el stock bajó y la foto del recibo está en Storage → `fotos`.
6. Mira en **Cierre**: *Descargar / Enviar PDF* → en el celular se abre el menú de compartir (WhatsApp).

## Cosas que conviene saber
- **Necesitan internet** (no se pueden offline): crear vendedores, aprobar cierres, resolver anulaciones, ver el historial de cambios y cambiar la clave del dueño.
- **Primer ingreso de un vendedor**: debe hacerse con internet.
- **Venta bajo el mínimo**: la app pide la clave del dueño (se valida sin internet). Si alguien manipulara la app, el servidor igual marca la venta y el dueño la ve en el **Historial de cambios** (en naranja).
- **Foto en iPhone**: si el iPhone no genera WebP, la app usa JPEG (también < 100 KB).
- **Plan gratuito de Supabase**: pausa el proyecto si pasa **7 días sin uso** (se reactiva con un clic en su panel) y da 1 GB de fotos (≈ 10.000 fotos de 100 KB).
- Haz copias: Supabase → **Database → Backups** (en plan gratuito, exporta con *pg_dump* de vez en cuando).
