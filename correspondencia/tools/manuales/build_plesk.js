const L = require('./lib.js'); const { h1, h2, p, ul, ol, note, img, table, check } = L;
h1('1. Antes de empezar');
p('Esta guía es para instalar el **Sistema de Correspondencia** en su servicio de hosting con panel **Plesk**, en el dominio **gamlaja.com**. No necesita saber de informática: cada paso dice **qué verá**, **qué hacer** y **cómo saber que salió bien**. Si algo no coincide con lo que ve en su pantalla, deténgase y lea el capítulo 4 (“Si algo falla”).');
note('warn', 'Las pantallas de **Plesk** de esta guía son **ilustraciones** hechas a partir de la captura de su panel; su panel puede mostrar los botones en otra posición o con otro nombre parecido. Las pantallas del **sistema de correspondencia** (instalación e importación) son **reales**. El sistema se probó con PHP 8.3; su servidor ofrece PHP 8.4, que aún **no se probó**: si hay problemas, el Paso 2 explica cómo cambiar a 8.3.');
note('info', '**Seguridad:** nunca escriba en el chat las contraseñas de su panel ni de la base de datos. Anótelas en papel (Anexo A). Si necesita ayuda, envíe capturas de pantalla **sin contraseñas**.');
h2('1.1 Qué necesita tener');
check(['El archivo **sistema_correspondencia_hosting.zip** (se lo envié por el chat).', 'El archivo **Excel de oficinas y cargos** (el de ejemplo u otro de su entidad).', 'El usuario y la contraseña de su panel Plesk (los que le dio el proveedor).', 'Papel y lapicero para anotar los datos del Anexo A.', 'Tiempo: de 1 a 3 horas la primera vez.']);
h2('1.2 Datos que va a decidir');
table(['Dato', 'Ejemplo', 'Su elección'], [['Nombre de la base de datos', 'correspondencia', ''], ['Usuario de la base de datos', 'corr_user', ''], ['Contraseña de la base de datos', '(mínimo 12 caracteres, la genera Plesk)', ''], ['Nombre oficial de la entidad', 'Gobierno Autónomo Municipal de …', ''], ['Sigla (máx. 12 letras)', 'GAMX', ''], ['Usuario administrador', 'admin', ''], ['Contraseña del administrador', '(mínimo 8, use una fuerte)', '']], [3200, 3500, 2660]);
note('warn', 'La **sigla** y el nombre de la entidad quedan en todos los números de trámite (NUR) y de documento (CITE). Elíjalos bien **antes** de instalar.');

h1('2. Instalación paso a paso');
h2('Paso 1. Entrar a Plesk y ubicar su dominio');
ol(['Abra su navegador y escriba la dirección del panel (la que le dio el proveedor, por ejemplo https://host.codigoveloz.com).', 'Escriba su usuario y contraseña de Plesk.', 'En el menú izquierdo pulse **Sitios web y dominios**. Verá su dominio **gamlaja.com** con estado **Activo**.']);
img('q-01-dominio.jpg', 'Su dominio en Plesk (ilustración).', 540);
note('ok', 'Ve el dominio gamlaja.com y, debajo, los íconos Archivos, Bases de datos, PHP, Tareas programadas y Certificados SSL/TLS.');
h2('Paso 2. Revisar PHP (la versión y los límites)');
ol(['En el panel de **gamlaja.com** pulse el ícono **PHP** (muestra la versión, por ejemplo 8.4.28).', 'Verá una lista de configuraciones. Cambie estos valores: **memory_limit = 256M**, **post_max_size = 25M**, **upload_max_filesize = 20M**, **max_execution_time = 60**.', 'Pulse **Aceptar** (o Aplicar).']);
img('q-02-php.jpg', 'Configuración de PHP (ilustración).', 540);
note('tip', 'Si más adelante el sistema muestra errores de PHP, vuelva a este paso y cambie la **versión de PHP a 8.3** (si aparece la opción) y pulse Aplicar. Plesk instala por defecto las extensiones necesarias (pdo_mysql, mbstring, fileinfo, dom, zip).');
h2('Paso 3. Crear la base de datos');
ol(['Menú izquierdo o ícono del dominio: **Bases de datos**.', 'Pulse **Añadir base de datos**.', 'Escriba el **nombre** de la base (por ejemplo correspondencia). Anótelo.', 'Deje el servidor de base de datos que ofrece Plesk (normalmente **localhost**).', 'En **Nombre de usuario** escriba un usuario (por ejemplo corr_user) y en **Contraseña** use **Generar** (o escriba una fuerte). **Anote usuario y contraseña en papel.**', 'Pulse **Aceptar**.']);
note('warn', 'En **Control de acceso** elija **“Solo permitir conexiones locales”**. No deje “Permitir conexiones remotas desde cualquier host”: dejaría su base de datos expuesta a todo internet y el sistema no lo necesita (está en el mismo servidor).');
img('q-03-base-datos.jpg', 'Crear la base de datos y su usuario (ilustración).', 560);
note('ok', 'La base de datos aparece en la lista. Tiene anotados: servidor (localhost), nombre de la base, usuario y contraseña.');
h2('Paso 4. Subir el sistema');
ol(['Menú izquierdo: **Archivos** (o ícono Archivos del dominio). Entre a la carpeta **httpdocs**.', 'Pulse **Cargar** y elija el archivo **sistema_correspondencia_hosting.zip** de su computadora.', 'Cuando termine de subir, marque el ZIP y pulse **Extraer archivos**; confirme con Aceptar.', 'Debe aparecer una carpeta nueva llamada **correspondencia**. Entre a ella y verifique que ve: **app, bin, config, database, public, storage**.']);
img('q-04-archivos.jpg', 'Subir y extraer el ZIP en httpdocs (ilustración).', 560);
note('tip', 'Para ver archivos que empiezan con punto (como .htaccess), active “Mostrar archivos ocultos” en el Administrador de archivos.');
h2('Paso 5. Hacer que el dominio abra la carpeta correcta');
p('Este paso es **muy importante** para la seguridad: el público debe ver solo la carpeta **public**.');
ol(['Vuelva a **Sitios web y dominios** y, en gamlaja.com, pulse **Hosting y DNS** → **Configuración de hosting**.', 'Busque **Directorio raíz de documentos** y cámbielo a: **httpdocs/correspondencia/public**', 'Pulse **Aceptar**.']);
img('q-05-raiz.jpg', 'Directorio raíz de documentos (ilustración).', 560);
note('ok', 'Si abre https://gamlaja.com en el navegador, ya no verá la página de bienvenida de Plesk sino la pantalla de instalación del sistema o un aviso del sistema.');
note('info', 'Si Plesk no le deja cambiar el directorio raíz, deje la raíz original (httpdocs) y mueva todo el contenido de la carpeta **correspondencia** (incluido el archivo .htaccess) a **httpdocs**. El .htaccess protege las carpetas privadas; compruebe las direcciones del Paso 11.');
h2('Paso 6. Activar el candado de seguridad (HTTPS)');
ol(['Menú del dominio: **Certificados SSL/TLS**.', 'Elija **Let’s Encrypt** (es gratis). Marque “Incluir un subdominio www”, escriba su correo y pulse **Obtener gratis**.', 'Espere unos minutos hasta que aparezca el certificado.', 'Vuelva a **Hosting y DNS → Configuración de hosting** y active **Redirección permanente de HTTP a HTTPS**. Pulse Aceptar.']);
img('q-06-ssl.jpg', 'Certificado gratuito Let’s Encrypt (ilustración).', 560);
note('ok', 'Al abrir https://gamlaja.com el navegador muestra un candado.');
h2('Paso 7. Permisos de escritura');
p('El sistema debe poder guardar archivos en **config** y **storage**.');
ol(['En **Archivos**, entre a httpdocs/correspondencia.', 'Junto a la carpeta **storage** pulse el menú de la fila (tres puntos) → **Cambiar permisos**. Verifique que el usuario del sistema (el que Plesk muestra, parecido a jrbv_dioz81) tenga **lectura y escritura**. Marque “aplicar a subcarpetas”.', 'Haga lo mismo con **config**.']);
note('tip', 'En la mayoría de los servidores Plesk esto ya viene correcto porque los archivos extraídos pertenecen a su usuario del sistema. Solo cámbielo si el instalador dice que no puede escribir.');
h2('Paso 8. Instalar el sistema');
ol(['Abra en el navegador: **https://gamlaja.com/install.php**', 'Llene el formulario con los datos de la tabla 1.2 y del Paso 3.', 'Pulse el botón al final del formulario.']);
note('warn', '**NO deje “root”.** El formulario propone **root** y contraseña vacía porque así se instala en una computadora con XAMPP. En su hosting debe escribir el **usuario y la contraseña de la base de datos que creó en el Paso 3**. Si deja root verá: “Access denied for user root”.');
img('h-01-install-form.jpg', 'Formulario de instalación (captura real). 1 servidor, 2 base, 3 usuario, 4 contraseña de la base, 5 entidad, 6 sigla, 7 usuario admin, 8 contraseña admin, 9 botón.', 580);
note('tip', 'Ejemplo con nombres de Plesk: base **correspondenciaLaja**, usuario **userLaja**. Respete **mayúsculas y minúsculas** tal como aparecen en Plesk (Bases de datos).');
table(['Campo', 'Qué escribir'], [['Servidor', 'localhost'], ['Nombre de la base', 'La que creó en el Paso 3'], ['Usuario', 'El usuario de la base del Paso 3'], ['Contraseña', 'La contraseña de la base del Paso 3'], ['Nombre de la entidad / Sigla', 'Los datos de su entidad'], ['Administrador: nombre, usuario, contraseña', 'Los que eligió (la contraseña, mínimo 8 caracteres)']], [3300, 6060]);
img('h-02-install-ok.jpg', 'Al terminar aparece la pantalla de ingreso (captura real).', 520);
note('ok', 'Aparece la pantalla “Sistema de Correspondencia Digital” con su entidad y los campos de usuario y contraseña.');
h2('Paso 9. Borrar el instalador (obligatorio)');
ol(['En **Archivos**, entre a httpdocs/correspondencia/**public**.', 'Marque el archivo **install.php** y pulse **Eliminar**.', 'Compruebe: abrir https://gamlaja.com/install.php debe mostrar **error 404**.']);
h2('Paso 10. Ingresar e importar las oficinas y cargos');
ol(['Abra https://gamlaja.com e ingrese con el usuario y contraseña de **administrador**.', 'Menú **Administración → Importar**. Pulse **Elegir archivo**, seleccione su Excel de oficinas y cargos y pulse **Subir y revisar**.', 'Revise el resumen. Si es correcto, pulse **Confirmar e importar**.', 'Se muestra **una sola vez** la lista de claves temporales: **imprímala o descárguela**. Entregue cada clave en sobre cerrado.', 'En **Administración → Nombres** escriba los nombres reales de las personas.']);
img('h-03-primer-ingreso-admin.jpg', 'Primer ingreso del administrador (captura real).', 520);
img('h-04-importar.jpg', 'Subir el Excel (captura real).', 480);
img('h-05-importar-revision.jpg', 'Revisar y confirmar (captura real).', 480);
img('h-06-importado.jpg', 'Importación terminada con la lista de claves (captura real).', 480);
h2('Paso 11. Comprobar que quedó seguro y funciona');
table(['Abra esta dirección', 'Debe ver'], [['https://gamlaja.com/', 'Pantalla de ingreso con candado'], ['https://gamlaja.com/config/config.php', 'Error 403 o 404 (NO debe mostrar contenido)'], ['https://gamlaja.com/storage/installed.lock', 'Error 403 o 404'], ['https://gamlaja.com/install.php', 'Error 404'], ['https://gamlaja.com/index.php?r=consulta/index', 'La Consulta de trámite (NUR y código de control)']], [5200, 4160]);
check(['Ingresé como administrador.', 'Creé un documento de prueba, lo derivé y adjunté un PDF.', 'Imprimí (PDF) una hoja de ruta y se ve el código de control.', 'Probé la consulta pública con NUR y código de control.']);
note('warn', 'Si alguna dirección privada **muestra contenido**, **no use el sistema**: vuelva al Paso 5 y escriba al soporte de su proveedor.');
h2('Paso 12. Respaldos');
ol(['**Respaldo del sistema:** menú del dominio → **Tareas programadas** → **Añadir tarea**. Tipo: **Ejecutar un script PHP**. Ruta: `/var/www/vhosts/gamlaja.com/httpdocs/correspondencia/bin/backup.php`. Ejecutar: **Diariamente**, hora 2, minuto 0. Aceptar.', '**Respaldo de Plesk:** menú del dominio → **Backup y restauración** → programe una copia completa diaria o semanal.', '**Copia en su computadora:** cada semana descargue una copia (Archivos → carpeta correspondencia/storage/backups, y en Backup y restauración).']);
img('q-07-tareas.jpg', 'Tarea programada para el respaldo diario (ilustración).', 540);
note('info', 'Si el respaldo del sistema no se crea al día siguiente (algunos servidores bloquean esa función), use el respaldo de Plesk y exporte la base de datos desde **Bases de datos → phpMyAdmin → Exportar**.');
note('warn', 'Una copia guardada solo en el mismo servidor no sirve si el servidor falla. Descargue copias a su computadora o a una memoria USB.');

h1('3. Después de instalar');
table(['Qué', 'Cuándo / cómo'], [['Respaldos', 'Diario automático; descarga semanal'], ['Contraseñas', 'No las comparta; cambie la del administrador'], ['Renovar el servicio y el dominio', 'Anote la fecha de vencimiento (Anexo A)'], ['Actualizar el sistema', 'Haga respaldo; suba el ZIP nuevo; reemplace las carpetas app, public, database y bin (no config ni storage); abra el sistema'], ['Cambio de año', 'La numeración reinicia sola en 1; no hay que hacer nada']], [3000, 6360]);
note('info', 'Para capacitar al personal use el **Manual de Capacitación** y los **18 videos** del repositorio.');

h1('4. Si algo falla');
table(['Síntoma', 'Qué hacer'], [
 ['Sigo viendo la página de bienvenida de Plesk', 'Revise el Paso 5 (raíz del documento) y pulse Aplicar; pruebe con Ctrl + F5.'],
 ['Error 500 o página en blanco', 'Cambie PHP a 8.3 (Paso 2). Pida al proveedor el registro de errores (en Plesk: dominio → Registros).'],
 ['“No se pudo conectar a la base de datos”', 'Revise servidor (localhost), nombre de base, usuario y contraseña del Paso 3, letra por letra.'],
 ['“No se pudo escribir config/config.php”', 'Paso 7: permisos de la carpeta config.'],
 ['“Access denied for user …” al instalar', 'El usuario o la contraseña de la base de datos están mal (o dejó root). Use exactamente los del Paso 3; en Plesk, Bases de datos → su base → usuarios, confirme que el usuario existe y está asociado a esa base; si duda de la contraseña, cámbiela ahí y escríbala de nuevo en el formulario.'],
 ['Error 403', 'Revise que la raíz sea httpdocs/correspondencia/public y que existan los archivos.'],
 ['Pantalla sin colores (solo texto)', 'La raíz no es /public o falta el .htaccess (muestre archivos ocultos).'],
 ['No deja subir un archivo grande', 'Paso 2: upload_max_filesize y post_max_size; el sistema permite 10 MB por archivo por defecto.'],
 ['No aparece el candado', 'Repita el Paso 6 y espere unos minutos.']], [3600, 5760]);
h2('4.1 Mensaje para el soporte de su proveedor');
p('**“Estamos instalando una aplicación PHP. Necesitamos PHP 8.3 u 8.4 con las extensiones pdo_mysql, mbstring, fileinfo, dom y zip; permitir archivos .htaccess; que el directorio raíz del dominio gamlaja.com sea httpdocs/correspondencia/public; y el registro de errores de los últimos minutos. Gracias.”**');

h1('Anexo A. Hoja de datos (llenar a mano y guardar en sobre cerrado)');
note('warn', 'Contiene contraseñas. Guárdela en un lugar seguro; no la fotografíe ni la envíe por chat.');
table(['Dato', 'Valor'], [['Dirección del panel Plesk', ''], ['Usuario del panel', ''], ['Contraseña del panel', ''], ['Dominio', 'gamlaja.com'], ['Nombre de la base de datos', ''], ['Usuario de la base de datos', ''], ['Contraseña de la base de datos', ''], ['Servidor de la base de datos', 'localhost'], ['Usuario administrador del sistema', ''], ['Contraseña del administrador', ''], ['Vencimiento del hosting y dominio', ''], ['Soporte del proveedor (teléfono / WhatsApp)', '']], [4300, 5060]);
L.generar({ entidad: 'Gobierno Autónomo Municipal', titulo: 'Guía de Instalación en Plesk', subtitulo: 'Sistema de Correspondencia en gamlaja.com — paso a paso', version: '1.2', fecha: 'diciembre de 2026', portada: 'q-05-raiz.jpg', lema: 'Escrita para quien no sabe de informática. Pantallas de Plesk: ilustraciones. Pantallas del sistema: reales.' }, process.argv[2]);
