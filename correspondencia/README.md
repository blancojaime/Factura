# Sistema de Correspondencia Digital (municipio rural)

Sistema web de correspondencia interna y externa inspirado en el **CODICE** (Ministerio de Desarrollo Productivo y Economía Plural, Bolivia), diseñado para funcionar con recursos mínimos:

* **PHP 8.1+ puro** (sin frameworks, sin Composer) y **MariaDB / MySQL** — corre en un hosting compartido económico o un VPS pequeño.
* Sin proceso de compilación. Gráficos (Chart.js) y editor (Quill) se cargan desde CDN; si no hay CDN el sistema sigue funcionando (el editor cae a un cuadro de texto).

## Funciones (equivalentes al CODICE y más)

| Manual CODICE | Aquí |
|---|---|
| Login, cambiar contraseña / datos, información de usuario | `auth`, `usuario` |
| Inicio: bandeja, documentos, estadísticas, usuarios dependientes | `dashboard` |
| Bandeja: Entrada (recepción simple y múltiple), Pendientes (semáforo por días), Enviados (cancelar derivación, cuaderno de 6 posiciones), Archivados (carpetas, desarchivar), Agrupados (carátula) | `bandeja` |
| Documentos con NUR y CITE automáticos, asignar NUR existente, adjuntos, imprimir | `documento` |
| Generar respuesta con el mismo NUR | Pendientes → *Generar respuesta* |
| Hojas de ruta, derivación oficial (una vez) + copias, urgente, proveído obligatorio, imprimir | `hoja` |
| Seguimiento por NUR (línea de tiempo, quién la tiene ahora) | `seguimiento` |
| Reportes: pendientes por oficina, recibida, enviada, personalizado | `reporte` (+ exportar CSV) |
| Búsqueda simple y avanzada (restringida a su oficina) | `busqueda` |
| **Nuevo:** ventanilla de correspondencia externa con cargo de recepción | `ventanilla` |
| **Nuevo:** consulta pública del trámite con NUR + código (sin login) | `consulta` |
| **Nuevo:** administración de oficinas, usuarios, roles, tipos de documento; auditoría; respaldo | `admin`, `bin/backup.php` |

Roles: `admin`, `jefe` (reportes de su oficina), `usuario`, `ventanilla`.

## Instalación (hosting compartido)

1. Cree una base de datos MySQL/MariaDB vacía (utf8mb4) y su usuario.
2. Suba la carpeta `correspondencia/` al hosting. Idealmente el *document root* debe apuntar a `correspondencia/public`. Si no se puede, el `.htaccess` de la raíz redirige a `public/` y bloquea `app/`, `config/`, `storage/`, etc.
3. Abra `https://su-dominio/install.php`, complete base de datos, entidad y administrador.
4. **Elimine `public/install.php`** al terminar. Se creó `config/config.php` (no lo comparta) y `storage/installed.lock`.
5. Ingrese como administrador y cree **oficinas** y **usuarios**. Asigne el *jefe inmediato* para ver "usuarios dependientes".

Instalación por consola: `php bin/install.php host base usuario clave "Entidad" SIGLA admin clave_admin`.
Datos de ejemplo (capacitación): `php bin/demo.php` (usuarios `alcalde`, `finanzas`, `obras`, `ventanilla`… clave `Demo12345`).

**Instalación más simple (Windows, una sola máquina):** extraiga el ZIP, doble clic en `INSTALAR.bat` (ver `LEEME-PRIMERO.txt`). Manual completo con capturas: `docs/Manual_Implementacion_Correspondencia_v1.4.docx (y .pdf)`.

Guía para quien no sabe de informática (instalación en Windows con XAMPP y pruebas): ver `GUIA-PRUEBAS.md`.

**Instalar en un servidor web (hosting/VPS):** manual completo para quien no sabe de informática —qué proveedor y servicio contratar, qué enviar para cotizar y la instalación paso a paso—: `docs/Manual_Instalacion_Servidor_Web_v1.2.docx` (y `.pdf`), con anexos editables en `docs/Anexos_Contratacion_Hosting.docx`. Paquete liviano para subir: `tools/empaquetar_hosting.sh`.

Requisitos PHP: `pdo_mysql`, `mbstring`, `fileinfo`, `dom` (y `zip` para el respaldo). Se recomienda HTTPS.

## Novedades v1.6
- **Sello QR y cargo de recepción** en **una sola hoja** (sin hoja extra con la línea de fecha/hora/título del navegador; verificado en Carta, Oficio y A4).
- **CITE con siglas** (ej. `SMAF-INF-01/2026`): formato configurable en Administración → Entidad (fichas `{OFICINA} {TIPO} {N} {AÑO} {ENTIDAD}`, dígitos del número) y «Siglas del CITE» por oficina (Administración → Oficinas).
- **Buscador de destinatarios con colores por oficina** al derivar, crear documentos y en ventanilla.
- **Hoja de ruta**: nuevas instrucciones (PARA SU ATENCIÓN, ATENCIÓN URGENTE, SE AUTORIZA, PARA SU CONOCIMIENTO, ELABORAR INFORME, PREPARE RESPUESTA, EFECTÚE SEGUIMIENTO, ARCHÍVESE, ACUDIR EN REPRESENTACIÓN, CITAR REUNIÓN).
- **Ventanilla**: campo de **enlaces web** (Drive, etc.) para escaneos muy pesados; se mantiene adjuntar archivos. Migración 006.

## Novedades v1.5
- **Reverso con QR** estable: el QR ya no ocupa toda la pantalla aunque el navegador tenga guardada una hoja de estilos vieja (los archivos CSS/JS llevan ahora la versión: `app.css?v=…`).
- **Administración → Usuarios:** casillas para **Eliminar seleccionados** (solo los que no tienen trámites) o **Desactivar seleccionados**, y botón Eliminar por fila.
- **Importar:** muestra la **estructura del Excel** y descarga una **plantilla .xlsx**; acepta la columna **NOMBRE COMPLETO** y un Excel de solo **CARGO + NOMBRE** para asignar nombres a cargos existentes.
- **Logo de la institución** en la pantalla de ingreso y en la consulta pública.
- **Impresión de reportes** a ancho completo y sin una primera hoja con una sola línea.

## Novedades v1.4
- **QR de recepción** con NUR y código de control de 6 caracteres.
- **QR de seguimiento** para el reverso de la hoja de ruta (`?r=hoja/reverso&id=…`, o casilla «Incluir reverso» al imprimir): al escanearlo se abre la consulta pública directamente. Configure la «Dirección pública del sistema» en Administración → Entidad.
- **Seguimiento** con proveído, días por paso y **conclusión en negrillas**; la consulta pública muestra la conclusión (sin proveído ni nombres).
- **Papel Carta por defecto** y configurable (Carta, Oficio, A4, Legal) con selector en cada impresión.
- **Estabilidad:** sesiones en `storage/sessions` (4 h) con latido, avisos claros ante 419 y errores, anti doble clic, reintento ante bloqueos; pantalla **Administración → Diagnóstico del servidor**.
- **Importación:** historial y botón **Eliminar registros** (migración `005`, automática).
- Pruebas: `tests/e2e_auditoria.js` (322 comprobaciones con navegador). Actualización de un servidor: `tools/empaquetar_actualizacion.sh` + `docs/Manual_Actualizacion_Servidor_Plesk`.

## Novedades v1.3
- **Adjuntar archivos digitales al derivar** (PDF, Word, Excel, imágenes, ZIP; hasta 10 MB c/u): los ve y descarga quien recibe la derivación; si un archivo falla, no se deriva nada; aviso claro si se supera el límite del servidor. Migración `004` automática.
- Versión visible al pie de las pantallas (archivo `VERSION`).
- **Actualizar un sistema ya instalado en servidor:** `docs/Manual_Actualizacion_Servidor_Plesk.docx/.pdf` y paquete `tools/empaquetar_actualizacion.sh` (solo programas; no toca `config/` ni `storage/`).
- **Presentación de capacitación** con dos casos prácticos (derivaciones del Alcalde; solicitud de pago de un proveedor en Ventanilla): `docs/Presentacion_Capacitacion_Correspondencia.pptx/.pdf` (se regenera con `tools/presentacion/`).

## Novedades v1.2
- **Documentos por colores:** cada tipo (Informe, Carta, Circular…) tiene su color formal en el menú, formulario y listas.
- **Nombre y cargo** del usuario arriba a la derecha en todas las pantallas.
- **Ventanilla** con secciones de colores y **Sello QR con escudo** (`?r=ventanilla/sello`): casillas para elegir posición (superior/media/inferior, derecha o izquierda), tamaño y ajuste fino; se imprime solo el sello sobre la copia de la nota.
- **Consulta pública con código de control** (NUR + código de la hoja de ruta): estado, ubicación actual y trazabilidad completa, solo oficinas y cargos (sin nombres ni contenido). El código se imprime en la hoja de ruta y va en su QR.
- Sin cambios de base de datos.
- **Manuales (Word y PDF) en `docs/`:** Implementación, Capacitación y Pruebas, con capturas reales. Se regeneran con `tools/manuales/` (`reset.sh`, `capturas*.js`, `build_*.js`).

## Hoja de ruta con QR, hojas en blanco y recepción (v1.1)

* **Hoja de ruta** (`Hojas de Ruta → Imprimir / en blanco / anexas`): tamaño **Carta vertical**, cabecera con logo, entidad, **QR con los datos de origen** y número de trámite; bloques de derivación (3 en la primera hoja, 4 por anexa). Se puede imprimir **en blanco** (para llenar a mano) o con las derivaciones ya registradas, y elegir **cuántas hojas anexas** (0 a 20); cada anexa lleva arriba el CITE y el NUR.
* **Ventanilla**: al registrar correspondencia externa se capturan tipo de entrada, fojas, anexos y celular; se imprime una Carta con el **cargo de recepción (con QR)** y **etiquetas** (logo, código NUR, QR, fecha/hora) para pegar en el documento. El QR sigue el formato `CODIGO DE CONTROL / TIPO DE ENTRADA / FECHA/HORA DE REGISTRO / REFERENCIA / FOJAS / ANEXOS / CELULAR CONTACTO`.
* **Logo y nombre oficial**: `Administración → Datos de la entidad (logo)`.
* Los QR se dibujan en el navegador (biblioteca `qrcode-generator`, MIT, incluida en `public/assets/vendor/`), sin internet.
* **Actualizar una instalación existente:** con `INSTALAR.bat` use `ACTUALIZAR.bat` (copia de seguridad, copia de archivos y migración). Con XAMPP/hosting basta copiar `app`, `public`, `database` y `bin`: la base de datos se actualiza sola en la primera visita (`bin/migrar.php` también lo hace por consola).

## Operación

* **NUR**: `SIGLA/AÑO-00001`, correlativo anual por entidad. **CITE**: `INF/SIGLA/OFICINA Nº 0001/AÑO`, correlativo por tipo, oficina y año. Se asignan dentro de transacciones (sin duplicados).
* **Respaldo diario** (cron): `0 2 * * * php /ruta/correspondencia/bin/backup.php` — guarda los últimos 14 en `storage/backups/` (descárguelos periódicamente a otro equipo).
* Los archivos adjuntos se guardan fuera del acceso web (`storage/uploads`) y se sirven solo a usuarios con acceso a la hoja de ruta.
* Configuración opcional en `config/config.php`: `max_upload_mb`, `dias_alerta_amarillo`, `dias_alerta_rojo`, `debug`.

## Seguridad

Contraseñas con `password_hash`; sesión HttpOnly/SameSite; token CSRF en todo POST; consultas preparadas; salida escapada; HTML del editor saneado por lista blanca; validación de tipo/tamaño de archivos con nombre aleatorio; bloqueo temporal tras intentos fallidos; auditoría de acciones; cabeceras de seguridad (CSP, X-Frame-Options).

## Pruebas

```
DB_USER=... DB_PASS=... php tests/flujo.php        # reglas de negocio (recrea la BD corr_test)
BASE=http://127.0.0.1:8080 node tests/e2e.js        # navegador (Playwright) contra un servidor en marcha
```

Servidor local de desarrollo: `php -S 127.0.0.1:8080 -t public`.

## Limitaciones conocidas / siguientes pasos

* Las certificaciones POA/Presupuestarias del manual (pasajes y viáticos) son específicas del Ministerio y no se incluyen.
* PDF vía impresión del navegador ("Guardar como PDF"); se puede integrar Dompdf si se requiere generación en servidor.
* Notificaciones por correo y firma digital: no incluidas en esta versión.
