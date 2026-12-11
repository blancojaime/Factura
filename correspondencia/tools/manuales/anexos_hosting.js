// Anexos reutilizables del manual de hosting (también se generan como documento aparte para llenarlos)
module.exports = function (L, { numerar = true } = {}) { const { h1, h2, p, ul, ol, note, table, check } = L; const A = (s) => numerar ? s : s.replace(/^Anexo [A-Z]\. /, '');
h1('Anexo A. Modelo de solicitud de cotización (copiar y pegar)');
p('Copie este texto en un correo o carta, cambie lo que está entre [corchetes] y envíelo a **al menos tres proveedores**. Adjunte también el Anexo B.');
p('**Asunto:** Solicitud de cotización de servicio de alojamiento web (hosting) — [Nombre de la entidad]');
p('Señores [nombre del proveedor]:');
p('La [nombre de la entidad], con NIT [número], solicita su cotización para un servicio de alojamiento web destinado a un **sistema de correspondencia institucional** desarrollado en lenguaje PHP con base de datos MySQL/MariaDB. Solicitamos que su oferta incluya lo siguiente:');
ol(['**Servicio:** hosting compartido con panel cPanel (o equivalente) o servidor VPS administrado, por un periodo de 12 meses renovables.', '**Dominio:** registro y renovación de un dominio [ejemplo: correspondencia.minombre.gob.bo] o indicar cómo se apunta un dominio que ya tenemos.', '**Requisitos técnicos:** los detallados en el documento adjunto “Hoja de requisitos técnicos”.', '**Usuarios:** aproximadamente [50] funcionarios, con [15] conectados al mismo tiempo en horario de oficina.', '**Respaldos:** copias automáticas diarias con retención mínima de 7 días y posibilidad de restaurar a pedido.', '**Soporte:** atención en español en días hábiles y horario de oficina, con tiempo máximo de respuesta indicado.', '**Disponibilidad:** compromiso de disponibilidad mensual no menor a 99,5 %.', '**Seguridad:** certificado SSL/HTTPS incluido, protección contra ataques básicos y acceso por SFTP/SSH si es posible.', '**Condiciones comerciales:** precio total anual en [Bs/USD] con impuestos, forma y plazo de pago, factura, y condiciones de renovación y de salida (devolución de los datos al terminar).', '**Plazo de entrega:** tiempo para dejar el servicio listo y entregar los accesos.']);
p('Solicitamos que su respuesta se envíe hasta el [fecha], a [correo] o al teléfono [número]. Cualquier consulta técnica será atendida por [nombre y cargo del responsable].');
p('Atentamente,\n[Nombre, cargo, firma y sello]');
h1('Anexo B. Hoja de requisitos técnicos (adjuntar a la solicitud)');
table(['Requisito', 'Mínimo exigido', 'Deseable', '¿Cumple? (proveedor)'], [
 ['Sistema operativo y servidor web', 'Linux con Apache (o LiteSpeed compatible con .htaccess)', 'Apache 2.4 con mod_rewrite y mod_headers', ''],
 ['PHP', 'Versión 8.1 o superior seleccionable', '8.2 o 8.3', ''],
 ['Extensiones de PHP', 'pdo_mysql, mbstring, fileinfo, dom (xml), zip', 'gd, intl', ''],
 ['Configuración de PHP', 'upload_max_filesize 20 M, post_max_size 25 M, memory_limit 256 M, max_execution_time 60 s', 'exec() habilitado', ''],
 ['Base de datos', 'MariaDB 10.4+ o MySQL 5.7+, juego de caracteres utf8mb4', 'phpMyAdmin incluido', ''],
 ['Almacenamiento', '10 GB SSD', '20 GB o ampliable', ''],
 ['Memoria / procesador', '1 GB RAM / 1 vCPU (VPS) o plan equivalente', '2 GB RAM / 2 vCPU', ''],
 ['Certificado HTTPS', 'SSL gratuito o incluido, renovación automática', 'Forzar HTTPS', ''],
 ['Acceso', 'cPanel o panel equivalente + FTP/SFTP', 'SSH', ''],
 ['Tareas programadas', 'Cron jobs (respaldos diarios)', '—', ''],
 ['Copias de seguridad', 'Diarias, retención 7 días, restauración a pedido', 'Copia fuera del servidor', ''],
 ['Disponibilidad', '99,5 % mensual', '99,9 %', ''],
 ['Soporte', 'Español, días hábiles, respuesta en 24 h', '24/7 por teléfono o WhatsApp', ''],
 ['Ubicación del centro de datos', 'Indicar país/ciudad', 'En la región (menor demora)', ''],
 ['Condiciones de salida', 'Entrega de los datos al terminar el contrato', '—', '']], [2100, 3100, 2300, 1860]);
h1('Anexo C. Cuadro comparativo de cotizaciones (para llenar)');
table(['Criterio (puntos)', 'Proveedor 1', 'Proveedor 2', 'Proveedor 3'], [
 ['Nombre del proveedor', '', '', ''], ['Tipo de servicio (compartido / VPS)', '', '', ''], ['Precio anual total con impuestos', '', '', ''], ['Cumple TODOS los requisitos mínimos (sí/no)', '', '', ''],
 ['Precio (0–30 puntos)', '', '', ''], ['Cumplimiento técnico (0–30)', '', '', ''], ['Soporte y respuesta (0–15)', '', '', ''], ['Respaldos y restauración (0–10)', '', '', ''], ['Experiencia / referencias (0–10)', '', '', ''], ['Condiciones de salida y contrato (0–5)', '', '', ''], ['**TOTAL (máx. 100)**', '', '', ''], ['Observaciones', '', '', '']], [3300, 2020, 2020, 2020]);
p('**Regla simple:** descarte a quien no cumpla un requisito mínimo. Entre los que cumplen, elija el de mayor puntaje; si hay empate, el que ofrezca mejor soporte.');
h1('Anexo D. Hoja de datos de acceso (llenar y guardar en sobre cerrado)');
note('warn', 'Esta hoja contiene claves. Guárdela en un sobre cerrado, en un lugar seguro, y nunca la envíe por chat. Entregue una copia sellada a la máxima autoridad.');
table(['Dato', 'Valor'], [['Proveedor y teléfono de soporte', ''], ['Dirección del panel de control (URL)', ''], ['Usuario del panel', ''], ['Contraseña del panel', ''], ['Dominio del sistema', ''], ['Servidor FTP/SFTP, usuario y contraseña', ''], ['Versión de PHP elegida', ''], ['Nombre de la base de datos', ''], ['Usuario de la base de datos', ''], ['Contraseña de la base de datos', ''], ['Servidor de la base de datos (normalmente localhost)', ''], ['Usuario administrador del sistema y su clave', ''], ['Fecha de vencimiento del hosting / dominio', ''], ['Responsable del sistema (nombre y celular)', '']], [4300, 5060]);
h1('Anexo E. Lista de verificación de la instalación');
check(['Contraté el servicio y recibí los accesos (Anexo D llena).', 'Elegí PHP 8.1 o superior y activé las extensiones.', 'Creé la base de datos y su usuario con todos los privilegios.', 'Subí y extraje el ZIP del sistema.', 'El dominio apunta a la carpeta public (o uso el .htaccess de la raíz).', 'Activé el certificado SSL y la dirección empieza con https:// con candado.', 'Abrí /install.php y completé el formulario.', 'Borré el archivo public/install.php.', 'Ingresé como administrador y cambié mi clave.', 'Importé las oficinas y cargos y entregué las claves.', 'Programé el respaldo diario (o confirmé el del proveedor).', 'Hice las pruebas de humo del Anexo F.']);
h1('Anexo F. Pruebas de humo después de instalar');
table(['N.º', 'Prueba', 'Resultado esperado', 'OK'], [
 ['1', 'Abrir https://su-dominio/', 'Pantalla de ingreso con candado', '☐'], ['2', 'Abrir https://su-dominio/config/config.php', 'Error 403 o 404 (nunca ver el contenido)', '☐'], ['3', 'Abrir https://su-dominio/install.php', 'Error 404 (ya se borró)', '☐'], ['4', 'Ingresar como admin', 'Pantalla de inicio con su nombre arriba a la derecha', '☐'], ['5', 'Crear un documento de prueba y derivarlo', 'Se genera NUR y CITE', '☐'], ['6', 'Adjuntar un PDF de 5 MB', 'Se sube y se descarga', '☐'], ['7', 'Imprimir una hoja de ruta (PDF)', 'Sale con escudo, QR y código de control', '☐'], ['8', 'Consulta pública con NUR y código', 'Muestra trazabilidad', '☐'], ['9', 'Revisar la hora del documento', 'Coincide con la hora de Bolivia', '☐'], ['10', 'Ejecutar un respaldo', 'Se crea el archivo de respaldo', '☐']], [600, 3300, 4560, 900]);
}
