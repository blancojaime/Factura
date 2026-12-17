const L = require('./lib.js'); const { h1, h2, h3, p, ul, ol, note, img, table } = L;
h1('Capítulo 1. Para qué sirve este manual');
p('Hasta ahora el sistema de correspondencia se probó en **una sola computadora**. Para que **todas las oficinas** lo usen a la vez, desde sus propias computadoras, el sistema debe vivir en un **servidor web**: una computadora especial que está siempre encendida y conectada a internet. Este manual le enseña, **sin necesidad de saber de informática ni de redes**:');
ol(['Qué es un servidor web y qué opciones existen (Capítulo 2).', 'Qué **tipo de proveedor** y qué **tipo de servicio** contratar (Capítulos 3 y 4).', 'Qué **características técnicas** debe tener el servicio (Capítulo 5).', 'Qué **enviar al proveedor para que cotice** (Capítulo 6 y Anexos A y B).', 'Cómo **instalar el sistema paso a paso** una vez contratado el servicio (Capítulos 8 y 9).', 'Qué hacer **después**: seguridad, respaldos, actualizaciones (Capítulo 11).']);
img('p-10-flujo-contratar.jpg', 'Las siete etapas, de la necesidad a la capacitación.', 560);
note('info', 'Este manual verifica el procedimiento de instalación en un servidor Apache + PHP + MariaDB real de pruebas. Lo que **no** se pudo verificar son los paneles de cada proveedor (cPanel, etc.): las pantallas de panel son **ilustraciones de ejemplo** y cada proveedor puede mostrarlas con otro aspecto. Los precios son **rangos orientativos** que usted debe confirmar con cotizaciones reales.');
h2('1.1 Quién debe hacer cada parte');
table(['Parte', 'Quién', 'Capítulos'], [['Decidir y contratar', 'Máxima autoridad, administración y compras', '2 a 7'], ['Instalar el sistema', 'La persona responsable del sistema (o el técnico del proveedor)', '8 a 10'], ['Operar y respaldar', 'Responsable del sistema', '11 y 12']], [2600, 4800, 1960]);

h1('Capítulo 2. Qué es un servidor web (explicado fácil)');
p('Piense en un **local comercial**. Para que los clientes lleguen necesita: una **dirección** (para que lo encuentren), un **local** (donde está la mercadería) y una **puerta con candado** (para que sea seguro). En internet es igual:');
table(['En la vida real', 'En internet', 'Qué es'], [['Dirección de la calle', '**Dominio**', 'El nombre que se escribe en el navegador. Ej.: correspondencia.minombre.gob.bo'], ['El local alquilado', '**Hosting / servidor**', 'La computadora de la empresa proveedora, siempre encendida, donde vive el sistema.'], ['La mercadería', '**Sistema + base de datos**', 'Los programas y la información (documentos, usuarios, trámites).'], ['El candado de la puerta', '**Certificado HTTPS (SSL)**', 'Protege lo que se escribe: se ve un candado en el navegador y la dirección empieza con https://'], ['El alquiler mensual o anual', '**Plan de hosting**', 'Lo que se paga al proveedor por mantener el servidor funcionando.']], [2400, 2400, 4560]);
img('p-01-que-es-servidor.jpg', 'Cómo llega usted al sistema: usuario → dominio → servidor.', 560);
note('tip', 'Ventaja de un servidor web: cualquier funcionario con internet puede trabajar desde su oficina, y la información queda en un lugar seguro con copias de respaldo, no en una computadora que puede dañarse.');
h2('2.1 Palabras que oirá del proveedor');
table(['Palabra', 'Significado sencillo'], [['cPanel', 'Un “panel de control” con botones para manejar su hosting sin escribir comandos. Muy común y fácil.'], ['PHP', 'El lenguaje en que está hecho el sistema. Se necesita la versión 8.1 o mayor.'], ['MySQL / MariaDB', 'El “archivador digital” donde se guarda la información. Son equivalentes para este sistema.'], ['FTP / SFTP', 'Un modo de enviar archivos desde su computadora al servidor.'], ['SSH', 'Acceso de texto para técnicos. No es necesario en hosting compartido.'], ['VPS', 'Un servidor “virtual” solo para usted, dentro de uno grande. Más control, pero necesita un técnico.'], ['SSL / HTTPS', 'El candado de seguridad.'], ['Cron', 'Un “despertador” que ejecuta una tarea todos los días, por ejemplo el respaldo.'], ['Backup', 'Copia de seguridad.'], ['SLA', 'Compromiso escrito del proveedor: disponibilidad, tiempos de respuesta.'], ['Uptime', 'Porcentaje del tiempo en que el servicio funciona. 99,5 % significa unas 3,6 horas de caída al mes como máximo.']], [2400, 6960]);

h1('Capítulo 3. Qué opción elegir');
p('Existen tres caminos. **Para empezar, le recomendamos el A: hosting compartido con cPanel y PHP 8**, porque es el más económico, el más fácil y el proveedor se encarga del mantenimiento.');
img('p-02-tipos-servicio.jpg', 'Las tres opciones.', 560);
table(['', 'A. Hosting compartido (cPanel)', 'B. VPS administrado', 'C. Servidor propio'], [
 ['Dificultad', 'Baja: botones y formularios', 'Media/alta: necesita técnico', 'Alta'],
 ['Quién mantiene el servidor', 'El proveedor', 'El proveedor (administrado) o usted', 'Usted'],
 ['Costo aproximado*', 'Bajo (desde decenas de dólares al año)', 'Medio (decenas de dólares al mes en el extremo alto)', 'Alto: equipo, energía, internet fijo, personal'],
 ['Ideal para', 'Municipios pequeños y medianos, hasta ~100 usuarios', 'Muchos usuarios o necesidades especiales', 'Entidades con área de sistemas propia'],
 ['Riesgo principal', 'Recursos compartidos (puede ir lento si el proveedor aloja demasiados clientes)', 'Si nadie lo administra, queda desactualizado e inseguro', 'Cortes de luz e internet, falta de respaldo']], [1800, 2700, 2700, 2160]);
p('*Los costos son **solo referenciales** y cambian según proveedor, país y año. Solicite cotizaciones reales.');
note('warn', 'No se recomienda alojar el sistema en una computadora común de una oficina: se apaga, se infecta con virus, y un corte de luz deja sin servicio a toda la entidad.');
h2('3.1 Cuál elegir según su caso');
ul(['**Hasta unos 100 usuarios y no tiene técnico propio → A. Hosting compartido** (o un “hosting administrado”).', '**Más de 100 usuarios, o necesita mayor control, o ya tiene un técnico → B. VPS.**', '**La entidad superior o una agencia de gobierno electrónico ofrece alojamiento institucional → consúltelo primero:** puede ser gratuito o muy económico y cumple la normativa de la entidad.']);
note('info', 'El sistema es liviano. Con un plan de hosting básico moderno funciona bien para decenas de usuarios conectados a la vez.');

h1('Capítulo 4. Qué tipo de proveedor buscar');
h2('4.1 Nacional, regional o internacional');
table(['Tipo', 'A favor', 'En contra'], [['Nacional (empresa en Bolivia)', 'Soporte en su horario y en español, factura nacional, pago en Bolivianos, trato directo, contrato con jurisdicción local', 'A veces menos planes, mayor precio, infraestructura más pequeña'], ['Regional (Latinoamérica)', 'Buen balance de precio y soporte en español; servidores cercanos (menor demora)', 'Pago en dólares; factura del exterior'], ['Internacional', 'Muchos planes, precios bajos, infraestructura robusta', 'Soporte en otro horario/idioma, pago con tarjeta internacional, trámites de contratación pública más difíciles']], [2400, 3700, 3260]);
note('tip', 'Pida cotización a **al menos tres** proveedores: uno nacional, uno regional y, si lo desea, uno internacional. Compare con el cuadro del Anexo C.');
h2('4.2 Cómo reconocer a un buen proveedor (lista de selección)');
check = L.check;
check(['Atiende en **español** y en horario de su oficina (idealmente también por WhatsApp o teléfono).', 'Ofrece **cPanel** o un panel equivalente y **PHP 8.1 o superior** a elección.', 'Incluye **certificado SSL gratuito** con renovación automática.', 'Hace **copias de seguridad diarias** y puede restaurarlas.', 'Entrega **contrato o términos escritos**, con precio, plazo y condiciones de salida.', 'Emite **factura** válida para su entidad.', 'Tiene **referencias**: otras entidades o empresas que lo usan.', 'Indica la **ubicación del centro de datos** y su porcentaje de disponibilidad.', 'Permite **retirar sus datos** si decide cambiar de proveedor.', 'No exige firmar por varios años de entrada.']);
h2('4.3 Preguntas que debe hacer al proveedor (por teléfono o correo)');
ul(['¿Qué versión de PHP tengo disponible y puedo elegirla yo?', '¿Qué extensiones de PHP están activas? (pdo_mysql, mbstring, fileinfo, dom, zip).', '¿Puedo ejecutar tareas programadas (cron) y está permitida la función exec() de PHP?', '¿Cada cuánto hacen respaldos, cuántos días los guardan y cómo los restauro?', '¿Cuál es el límite de subida de archivos? ¿Puede ser de 20 MB?', '¿Qué pasa si el servicio se cae? ¿En cuánto tiempo responden?', '¿Qué pasa con mis datos si dejo de pagar o cambio de proveedor?', '¿El precio incluye dominio, SSL y soporte?']);
h2('4.4 Aspectos administrativos de una entidad pública');
ul(['Verifique con su **área jurídica y de compras** la modalidad de contratación (por ejemplo, contratación menor por monto) y los documentos que se exigen.', 'Use los **términos de referencia** del Anexo A como base: describen la necesidad de forma clara y comparable.', 'Aclare por escrito que **los datos y el sistema son de la entidad** y que el proveedor debe devolverlos al terminar.', 'Si el proveedor es del exterior, consulte si la normativa permite alojar información institucional fuera del país.', 'Guarde el contrato, las cotizaciones y la hoja de accesos en el archivo de la entidad.']);

h1('Capítulo 5. Qué características debe tener el servicio web');
p('Esta es la lista que usted debe **exigir**. Es la misma del Anexo B, que se envía al proveedor.');
table(['Característica', 'Mínimo exigido', 'Para qué sirve'], [
 ['Sistema y servidor', 'Linux con Apache 2.4 (o compatible con .htaccess), mod_rewrite y mod_headers', 'El sistema usa reglas de seguridad en archivos .htaccess.'],
 ['PHP', '8.1 o superior', 'El sistema está hecho en PHP 8.'],
 ['Extensiones PHP', 'pdo_mysql, mbstring, fileinfo, dom, zip', 'Conectar a la base, tildes y eñes, subir archivos, importar Excel y respaldar.'],
 ['Configuración PHP', 'upload_max_filesize 20 M, post_max_size 25 M, memory_limit 256 M, max_execution_time 60 s', 'Subir escaneos y procesar importaciones.'],
 ['Base de datos', 'MariaDB 10.4+ o MySQL 5.7+ (utf8mb4)', 'Guardar documentos, usuarios y trámites.'],
 ['Almacenamiento', '10 GB SSD (el primer año suele bastar)', 'Documentos escaneados y adjuntos.'],
 ['Memoria / procesador', '1 GB RAM, 1 CPU o plan equivalente', 'Atender a varios usuarios a la vez.'],
 ['Certificado SSL', 'Gratuito o incluido, renovación automática', 'Conexión segura (candado).'],
 ['Acceso', 'Panel (cPanel) + FTP/SFTP', 'Subir e instalar el sistema.'],
 ['Cron', 'Disponible', 'Respaldo automático diario.'],
 ['Respaldos del proveedor', 'Diarios, retención 7 días o más', 'Recuperarse de un desastre.'],
 ['Disponibilidad', '99,5 % o más', 'Que el sistema esté disponible en horario de oficina.'],
 ['Soporte', 'En español, días hábiles, respuesta en 24 h', 'Resolver problemas rápido.'],
 ['Dominio', 'Incluido o gestionado por el proveedor', 'La dirección del sistema.']], [2100, 3700, 3560]);
note('warn', 'Si el proveedor no puede darle **PHP 8.1 o superior**, o no permite archivos **.htaccess**, el sistema **no funcionará bien**: busque otro proveedor.');
h2('5.1 Cuánto necesito (dimensionamiento)');
table(['Usuarios registrados', 'Conectados a la vez', 'Plan sugerido'], [['Hasta 50', 'Hasta 15', 'Hosting compartido básico (1 GB RAM, 10 GB)'], ['50 a 150', 'Hasta 40', 'Hosting compartido intermedio o VPS pequeño (2 GB RAM, 20 GB)'], ['Más de 150', 'Más de 40', 'VPS (4 GB RAM, 40 GB o más) con un técnico']], [2800, 2800, 3760]);
p('**Espacio en disco:** estime 5 a 10 GB para el primer año si escanea documentos. Si adjunta muchos PDF pesados, pida más.');

h1('Capítulo 6. Qué mandar al proveedor para cotizar');
p('Se envían **dos documentos**, que están listos para copiar en los anexos:');
ol(['**Solicitud de cotización** (Anexo A): una carta o correo que explica qué necesita.', '**Hoja de requisitos técnicos** (Anexo B): la tabla de lo que debe cumplir.']);
p('Opcionalmente adjunte este manual (capítulo 5) para que el proveedor entienda mejor.');
h2('6.1 Paso a paso para pedir cotizaciones');
ol(['Elija **tres proveedores** (Capítulo 4).', 'Copie el Anexo A en un correo (o imprímalo y fírmelo), complete lo que está entre [corchetes].', 'Adjunte el Anexo B.', 'Pida la respuesta **por escrito** y con **fecha límite** (por ejemplo, 7 días).', 'Cuando lleguen las respuestas, llene el **cuadro comparativo** (Anexo C).', 'Elija al de mayor puntaje que cumpla todos los requisitos mínimos.', 'Pida la **orden de servicio o contrato** y la **factura**.']);
note('info', 'El archivo **Anexos_Contratacion_Hosting.docx** contiene los anexos A, B, C y D listos para llenar en Word.');

h1('Capítulo 7. Qué datos debe recibir del proveedor');
p('Cuando el servicio esté listo, el proveedor debe entregarle por escrito (correo) los datos del Anexo D. **Sin estos datos no se puede instalar.** Anótelos y guarde la hoja en un sobre cerrado.');
table(['Dato', 'Para qué se usa'], [['Dirección del panel y usuario/contraseña', 'Entrar al panel de control (cPanel).'], ['Dominio', 'La dirección del sistema.'], ['Datos FTP/SFTP (opcional)', 'Subir archivos si no usa el administrador de archivos.'], ['Versión de PHP disponible', 'Confirmar que sea 8.1 o superior.']], [4300, 5060]);
note('tip', 'Si el proveedor ofrece **“instalación asistida”**, pídale expresamente que le deje listos: PHP 8.2, la extensiones indicadas, el certificado SSL y una base de datos vacía. Usted solo tendrá que subir el sistema.');

h1('Capítulo 8. Preparar el sistema para subirlo');
h2('8.1 Qué archivo subir');
p('El sistema se entrega como una carpeta llamada **correspondencia**. Para subirla se usa un archivo comprimido **liviano** (unos 150 KB) que **no incluye** videos, manuales ni instaladores de Windows. Lo genera el responsable técnico con el comando `tools/empaquetar_hosting.sh` y se llama **sistema_correspondencia_hosting.zip**.');
note('warn', 'No suba el ZIP completo del repositorio (más de 100 MB, con videos y manuales). Suba solo el archivo liviano: es más rápido y más seguro.');
h2('8.2 Qué necesita tener a mano');
check(['El archivo **sistema_correspondencia_hosting.zip**.', 'La hoja de accesos (Anexo D) con los datos del proveedor.', 'El archivo Excel de oficinas y cargos de su entidad (Cargos_y_Oficinas.xlsx).', 'Un nombre de entidad y una **sigla** (por ejemplo GAME).', 'Un usuario y una **contraseña fuerte** para el administrador (anótela en el Anexo D).']);
h2('8.3 Cómo elegir una contraseña fuerte');
ul(['Al menos 12 caracteres.', 'Mezcle mayúsculas, minúsculas, números y un símbolo.', 'No use su nombre, fecha de nacimiento ni “12345678”.', 'Ejemplo de estructura (no use esta): Mi#Munic1pio-2027!']);

h1('Capítulo 9. Instalación paso a paso en hosting compartido (cPanel)');
note('info', 'Los pasos de este capítulo se **probaron realmente** en un servidor Apache con PHP 8.3 y MariaDB (la instalación del sistema, la importación del Excel, el cierre de acceso a carpetas privadas y el respaldo). Las pantallas de panel son ilustraciones de ejemplo; en el suyo los botones pueden tener otro nombre u otra ubicación, pero el procedimiento es el mismo.');
h2('Paso 1. Entrar al panel de control');
ol(['Abra el navegador y escriba la dirección del panel que le dio el proveedor (por ejemplo https://su-dominio:2083).', 'Escriba el usuario y la contraseña del panel.', 'Verá una pantalla con muchos íconos.']);
img('p-03-panel-inicio.jpg', 'Pantalla de inicio de un panel tipo cPanel (ilustración).', 540);
h2('Paso 2. Elegir PHP 8.1 o superior y activar las extensiones');
ol(['Busque el ícono **“Seleccionar versión de PHP”** (o “MultiPHP Manager”, o “PHP Selector”).', 'Elija la versión **8.2** (o la más alta disponible, mínimo 8.1).', 'En la lista de extensiones **marque**: pdo_mysql, mbstring, fileinfo, dom (a veces “xml”), zip.', 'Busque las **opciones de PHP** y ponga: upload_max_filesize = 20M, post_max_size = 25M, memory_limit = 256M, max_execution_time = 60.', 'Pulse **Guardar**.']);
img('p-04-version-php.jpg', 'Versión de PHP y extensiones que debe marcar (ilustración).', 540);
note('tip', 'Si no encuentra algún ajuste, envíe un mensaje al soporte del proveedor: “Por favor active PHP 8.2 con las extensiones pdo_mysql, mbstring, fileinfo, dom y zip, y suba el límite de archivos a 20 MB”.');
h2('Paso 3. Crear la base de datos');
ol(['Busque el ícono **“Bases de datos MySQL”** (o “MySQL Databases”).', 'En **“Crear nueva base de datos”** escriba un nombre, por ejemplo **correspondencia**, y pulse Crear. El panel le agregará un prefijo (por ejemplo cuenta_correspondencia). **Anote el nombre completo.**', 'Más abajo, en **“Agregar nuevo usuario”**, escriba un usuario (por ejemplo corruser) y una contraseña fuerte (use el generador del panel). **Anote usuario completo y contraseña.**', 'En **“Agregar usuario a la base de datos”** elija el usuario y la base, y marque **“TODOS LOS PRIVILEGIOS”**. Pulse Continuar.']);
img('p-05-base-datos.jpg', 'Crear la base de datos y su usuario (ilustración).', 560);
note('warn', 'Si el panel ofrece “MySQL remoto” o “Control de acceso”, deje **solo conexiones locales**; no agregue el comodín % ni “cualquier host”.');
note('warn', 'Anote los cuatro datos exactos en el Anexo D: **servidor (casi siempre localhost), nombre de la base, usuario y contraseña**. Los necesitará en el Paso 7.');
h2('Paso 4. Subir y extraer el sistema');
ol(['Abra el **Administrador de archivos**.', 'Entre a la carpeta principal de su cuenta (normalmente /home/su_cuenta). **No** entre a public_html todavía.', 'Pulse **Cargar** (Upload) y elija **sistema_correspondencia_hosting.zip**.', 'Cuando termine, seleccione el ZIP y pulse **Extraer** (Extract).', 'Compruebe que existe la carpeta **correspondencia** con estas subcarpetas: app, bin, config, database, public, storage.']);
img('p-06-archivos.jpg', 'La carpeta correspondencia dentro de su cuenta (ilustración).', 540);
note('tip', 'En el Administrador de archivos active **“Mostrar archivos ocultos”** (Settings): así verá los archivos que empiezan con punto, como .htaccess. Son importantes.');
h2('Paso 5. Hacer que el dominio apunte a la carpeta correcta');
p('Este es el paso más importante para la seguridad: el público solo debe ver la carpeta **public**; el resto (app, config, storage) debe quedar privado.');
img('p-07-document-root.jpg', 'Las dos formas de publicar el sistema.', 560);
h3('Opción 1 (recomendada): el dominio apunta a la carpeta public');
ol(['En el panel busque **“Dominios”** o **“Subdominios”**.', 'Cree un subdominio, por ejemplo **correspondencia.su-dominio.gob.bo**.', 'En **“Raíz del documento”** (Document Root) escriba: **correspondencia/public**.', 'Pulse Crear.']);
h3('Opción 2: usar el dominio principal sin cambiar la raíz');
p('Si el proveedor no le deja cambiar la raíz, mueva el **contenido** de la carpeta correspondencia a public_html (todas las carpetas: app, bin, config, database, public, storage y el archivo .htaccess). El archivo **.htaccess** de la raíz redirige automáticamente a public y **bloquea** el acceso a app, config, database, storage y bin.');
note('warn', 'En la Opción 2 verifique siempre las **pruebas del Paso 12** (los archivos privados deben dar error 403 o 404). Se comprobó que con este sistema el .htaccess bloquea correctamente el acceso a config, storage, app, database y bin.');
h2('Paso 6. Permisos de escritura');
p('El sistema necesita **escribir** en dos lugares: la carpeta **config** (para guardar su configuración al instalar) y **storage** (documentos subidos, respaldos y registros).');
ol(['En el Administrador de archivos, haga clic derecho en la carpeta **storage** → **Permisos** (Change Permissions) → **755** y marque “Aplicar a subcarpetas”.', 'Haga lo mismo con la carpeta **config**: **755**.', 'Si más adelante el instalador dice “No se pudo escribir config/config.php”, cambie esos permisos a **775** y vuelva a intentar. Después de instalar puede volver a dejar **config** en **755**.']);
h2('Paso 7. Activar el certificado HTTPS (candado)');
ol(['En el panel busque **“SSL/TLS”** (o “Let’s Encrypt”, o “AutoSSL”).', 'Pulse **“Ejecutar AutoSSL”** o **“Instalar certificado gratuito”** para su dominio o subdominio.', 'Espere unos minutos y active **“Forzar HTTPS”**.', 'Abra https://su-dominio/ y confirme que aparece el **candado**.']);
img('p-08-ssl.jpg', 'Certificado SSL activo (ilustración).', 520);
h2('Paso 8. Instalar el sistema (formulario de instalación)');
ol(['Abra en el navegador: **https://su-dominio/install.php**', 'Complete el formulario con los datos del Anexo D.', 'Pulse el botón de instalar.']);
img('h-01-install-form.jpg', 'Formulario de instalación (captura real). 1 servidor, 2 base de datos, 3 usuario de la base, 4 contraseña de la base, 5 nombre de la entidad, 6 sigla, 7 usuario administrador, 8 contraseña del administrador, 9 botón Instalar.', 580);
note('warn', '**NO deje “root”.** El formulario propone root y contraseña vacía (valores de XAMPP). En un hosting escriba el usuario y la contraseña de la base de datos que creó en el Paso 3.');
table(['Campo', 'Qué escribir', 'Ejemplo'], [['Servidor', 'Casi siempre **localhost** (si el proveedor no dice otra cosa)', 'localhost'], ['Nombre de la base', 'El nombre **completo** con prefijo del Paso 3', 'cuenta_correspondencia'], ['Usuario', 'El usuario **completo** del Paso 3', 'cuenta_corruser'], ['Contraseña', 'La de la base de datos (Paso 3)', '••••••••'], ['Nombre de la entidad', 'Nombre oficial', 'Gobierno Autónomo Municipal de …'], ['Sigla', 'Hasta 12 letras, sin espacios (sale en todos los números)', 'GAME'], ['Administrador: nombre', 'Nombre de la persona responsable', 'Administrador del Sistema'], ['Administrador: usuario', 'Un nombre sencillo', 'admin'], ['Administrador: contraseña', 'Mínimo 8 caracteres; use una fuerte', '(la que eligió)']], [2400, 4300, 2660]);
p('Si todo sale bien, el sistema lo lleva a la pantalla de ingreso. Se crearon la configuración (config/config.php), las tablas de la base de datos y el usuario administrador.');
img('h-02-install-ok.jpg', 'Al terminar, se muestra la pantalla de ingreso (captura real).', 520);
note('warn', 'La **sigla** y el nombre de la entidad forman parte de todos los números de trámite (NUR) y de los CITE. Decídalos bien **antes** de instalar: después no se cambian los números ya emitidos.');
h2('Paso 9. Borrar el instalador (obligatorio)');
ol(['En el Administrador de archivos entre a **correspondencia/public** (o public_html/public).', 'Seleccione el archivo **install.php** y pulse **Eliminar**.', 'Compruebe: si abre https://su-dominio/install.php debe aparecer un error 404.']);
note('warn', 'Mientras install.php exista, el sistema muestra “El sistema ya está instalado. Elimine public/install.php por seguridad.” Aunque no se pueda reinstalar, **debe borrarlo** siempre.');
h2('Paso 10. Ingresar como administrador');
ol(['Abra https://su-dominio/ e ingrese con el usuario y la contraseña de administrador.', 'Pulse **Salir** si va a continuar más tarde.']);
img('h-03-primer-ingreso-admin.jpg', 'Primer ingreso del administrador (captura real).', 540);
h2('Paso 11. Importar las oficinas y cargos');
ol(['Menú **Administración → Importar**.', 'Pulse **Elegir archivo** y seleccione su Excel de oficinas y cargos. Pulse **Subir y revisar**.', 'Revise el resumen. Si es correcto, pulse **Confirmar e importar**.', 'El sistema crea las oficinas y los usuarios y muestra la **lista de claves temporales una sola vez**: imprímala o descárguela.', 'Entregue cada clave en sobre cerrado a su dueño. Luego asigne los nombres reales en **Administración → Nombres**.']);
img('h-04-importar.jpg', 'Subir el Excel (captura real).', 500);
img('h-05-importar-revision.jpg', 'Revisión antes de confirmar (captura real).', 500);
img('h-06-importado.jpg', 'Importación terminada, con claves temporales (captura real).', 500);
note('info', 'En la prueba de este manual, el Excel de ejemplo creó **46 usuarios** y sus oficinas. La lista de claves aparece **una sola vez**: no cierre la pantalla sin imprimirla.');
h2('Paso 12. Pruebas de humo (¿quedó bien instalado?)');
p('Haga las pruebas del **Anexo F**. Las más importantes: (1) la pantalla de ingreso muestra el candado; (2) abrir /config/config.php, /storage/installed.lock o /app/Installer.php da **error 403 o 404**; (3) /install.php da 404; (4) crear un documento de prueba, derivarlo y adjuntar un PDF; (5) imprimir una hoja de ruta; (6) la consulta pública con NUR y código de control.');
table(['Dirección que debe probar', 'Resultado correcto'], [['https://su-dominio/', 'Pantalla de ingreso con candado'], ['https://su-dominio/config/config.php', '403 Prohibido o 404 No encontrado'], ['https://su-dominio/storage/installed.lock', '403 o 404'], ['https://su-dominio/app/Installer.php', '403 o 404'], ['https://su-dominio/install.php', '404 (ya borrado)']], [5200, 4160]);
note('warn', 'Si en alguna de las direcciones privadas **se muestra contenido**, la instalación **no es segura**: vuelva al Paso 5 y consulte con el soporte del proveedor antes de usar el sistema.');
h2('Paso 13. Programar el respaldo diario');
p('El sistema incluye el programa **bin/backup.php**, que crea una copia de la base de datos y de los archivos adjuntos en la carpeta storage/backups.');
ol(['En el panel busque **“Tareas Cron”** (Cron Jobs).', 'En **frecuencia** elija **una vez al día** (por ejemplo a las 02:00).', 'En **comando** escriba (cambie su_cuenta por su cuenta real): `/usr/bin/php /home/su_cuenta/correspondencia/bin/backup.php`', 'Pulse **Agregar**.', 'Al día siguiente revise en el Administrador de archivos que existan archivos nuevos en **correspondencia/storage/backups**.']);
img('p-09-cron.jpg', 'Tarea cron para el respaldo diario (ilustración).', 520);
note('warn', 'Algunos proveedores **desactivan** la función que permite hacer este respaldo. Si el archivo no se crea, use el **respaldo del propio proveedor** (sección “Copias de seguridad” del panel) y además descargue manualmente una copia de la base de datos desde **phpMyAdmin → Exportar** una vez por semana.');
note('info', 'Una copia guardada en el **mismo servidor** no sirve si el servidor falla. Cada semana **descargue** una copia a su computadora o memoria USB.');

h1('Capítulo 10. Si algo falla (solución de problemas)');
table(['Síntoma', 'Causa probable', 'Qué hacer'], [
 ['Error 500 (Internal Server Error)', 'Versión de PHP incorrecta o falta alguna extensión; archivo .htaccess incompatible', 'Verifique PHP 8.1+ y extensiones (Paso 2). Pida al proveedor el “registro de errores” (error_log).'],
 ['Página en blanco', 'Error de PHP oculto', 'Pida al proveedor el error_log y envíelo al responsable técnico.'],
 ['“No se pudo conectar a la base de datos”', 'Nombre, usuario o contraseña incorrectos (falta el prefijo)', 'Revise los 4 datos del Paso 3. Use nombre y usuario **completos con prefijo**.'],
 ['“Access denied for user …” al instalar', 'Usuario o contraseña de la base de datos incorrectos (o dejó root)', 'Use los datos exactos del Paso 3 y confirme en el panel que el usuario está asociado a la base.'],
 ['“No se pudo escribir config/config.php”', 'Permisos', 'Permisos de config en 775 (Paso 6).'],
 ['Error 403 al abrir el sistema', 'La raíz del dominio no apunta a la carpeta correcta; faltan permisos', 'Revise el Paso 5. Permisos de carpetas 755 y archivos 644.'],
 ['Se ven los archivos privados', 'Raíz del dominio mal configurada', 'Paso 5, Opción 1 (apuntar a public).'],
 ['Los estilos no cargan (pantalla sin colores)', 'La raíz no es public y no está el .htaccess', 'Suba el archivo .htaccess (muestre archivos ocultos).'],
 ['No deja subir archivos grandes', 'Límites de PHP', 'Paso 2, ajuste upload_max_filesize y post_max_size. El sistema permite hasta 10 MB por archivo por defecto.'],
 ['La hora aparece mal', 'Zona horaria del servidor', 'El sistema usa America/La_Paz. Si aparece distinta, contacte al responsable técnico.'],
 ['No se crea el respaldo', 'exec() deshabilitado o ruta incorrecta', 'Use el respaldo del proveedor y phpMyAdmin (Paso 13).'],
 ['Con el candado aparece “no seguro”', 'El certificado no se instaló o hay contenido mixto', 'Repita el Paso 7 y espere unos minutos.']], [2300, 3000, 4060]);
h2('10.1 Cómo pedir ayuda al soporte del proveedor');
p('Copie este mensaje: **“Estamos instalando una aplicación PHP 8. Necesitamos: PHP 8.2 con las extensiones pdo_mysql, mbstring, fileinfo, dom y zip; que el dominio apunte a la carpeta correspondencia/public; archivos .htaccess habilitados con mod_rewrite y mod_headers; y el registro de errores (error_log) de los últimos minutos. Gracias.”**');

h1('Capítulo 11. Después de instalar: seguridad, respaldos y actualizaciones');
h2('11.1 Seguridad: lo mínimo indispensable');
check(['Cambiar la contraseña del administrador y no compartirla.', 'Cada persona usa **su propia cuenta**.', 'Mantener **HTTPS** activo (el candado siempre).', 'No compartir ni abrir el archivo **config/config.php** (contiene la clave de la base).', 'Mantener borrado el archivo install.php.', 'Cambiar la clave del panel del hosting si la compartió con un técnico.', 'Desactivar las cuentas de personal que ya no trabaja en la entidad (Administración → Usuarios).']);
h2('11.2 Respaldos (la regla 3-2-1)');
table(['Copia', 'Dónde', 'Cuándo'], [['1. Automática del sistema', 'En el servidor (storage/backups)', 'Todos los días'], ['2. Del proveedor', 'En la infraestructura del proveedor', 'Todos los días'], ['3. Descargada por usted', 'Computadora de la entidad y memoria USB guardada fuera de la oficina', 'Cada semana']], [3000, 4000, 2360]);
p('**Pruebe la restauración** al menos una vez al año: un respaldo que nunca se probó puede no servir cuando se lo necesita.');
h2('11.3 Cómo actualizar el sistema a una versión nueva');
ol(['Haga un respaldo (copia de la base de datos y de la carpeta storage).', 'Reciba el nuevo **sistema_correspondencia_hosting.zip**.', 'Suba el ZIP a una carpeta temporal y extráigalo.', 'Copie sobre la carpeta correspondencia las carpetas **app, public, database y bin**. **No sobrescriba** config ni storage.', 'Borre el install.php si apareció de nuevo en public.', 'Abra el sistema: los cambios de base de datos se aplican **solos**. Pruebe ingresar y crear un documento.']);
note('info', 'La numeración de trámites y documentos **reinicia sola en 1 cada gestión** (año nuevo). No hay que hacer nada el 1 de enero.');
h2('11.4 Calendario de cuidado');
table(['Cuándo', 'Qué hacer'], [['Todos los días', 'Verificar que el sistema abre (la primera persona de la mañana).'], ['Cada semana', 'Descargar una copia de respaldo.'], ['Cada mes', 'Revisar el espacio usado y las cuentas de usuarios.'], ['2 meses antes del vencimiento', 'Renovar el hosting y el dominio (anote la fecha en el Anexo D).'], ['Cada año', 'Probar la restauración y revisar con el proveedor la versión de PHP.']], [3000, 6360]);
h2('11.5 Cambiar de proveedor');
ol(['Haga un respaldo completo (base de datos y storage).', 'Contrate y prepare el nuevo servicio (Capítulos 5 a 9, hasta el Paso 6).', 'Importe la base de datos en el nuevo servidor (phpMyAdmin → Importar) y copie la carpeta storage.', 'Copie su archivo config/config.php y corrija los datos de la base de datos.', 'Cambie el dominio para que apunte al nuevo servidor y pruebe.', 'Solo cuando todo funcione, cierre el servicio anterior.']);

h1('Capítulo 12. Variante para un técnico: servidor VPS con Ubuntu');
note('info', 'Este capítulo es para **un técnico**. Los comandos corresponden a Ubuntu 24.04 con Apache. Se comprobó la instalación de Apache 2.4, PHP 8.3 y MariaDB y el funcionamiento del sistema con este mismo esquema; los comandos de firewall y certificado dependen del entorno del proveedor y no se pudieron probar aquí.');
h2('12.1 Instalar los programas');
p('`sudo apt update && sudo apt install -y apache2 libapache2-mod-php php php-mysql php-mbstring php-xml php-zip mariadb-server unzip certbot python3-certbot-apache`');
p('`sudo a2enmod rewrite headers && sudo systemctl restart apache2`');
h2('12.2 Crear la base de datos');
p('`sudo mariadb`');
p('`CREATE DATABASE correspondencia CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`');
p('`CREATE USER \'corruser\'@\'localhost\' IDENTIFIED BY \'CLAVE_FUERTE\';`');
p('`GRANT ALL ON correspondencia.* TO \'corruser\'@\'localhost\'; FLUSH PRIVILEGES; EXIT;`');
h2('12.3 Subir y desplegar');
p('`sudo mkdir -p /var/www/correspondencia && cd /var/www/correspondencia && sudo unzip ~/sistema_correspondencia_hosting.zip && sudo cp -a correspondencia/. . && sudo rm -r correspondencia`');
p('`sudo chown -R www-data:www-data /var/www/correspondencia && sudo chmod -R 755 /var/www/correspondencia`');
h2('12.4 Sitio de Apache (el dominio apunta a public)');
p('Archivo /etc/apache2/sites-available/correspondencia.conf:');
p('`<VirtualHost *:80>` · `ServerName correspondencia.su-dominio.gob.bo` · `DocumentRoot /var/www/correspondencia/public` · `<Directory /var/www/correspondencia/public>` · `AllowOverride All` · `Require all granted` · `</Directory>` · `</VirtualHost>`');
p('`sudo a2ensite correspondencia && sudo systemctl reload apache2`');
h2('12.5 HTTPS, instalación y respaldo');
ol(['`sudo certbot --apache -d correspondencia.su-dominio.gob.bo` (activa HTTPS y redirección).', 'Abra https://su-dominio/install.php, complete el formulario (servidor localhost, base correspondencia, usuario corruser) y luego **`sudo rm /var/www/correspondencia/public/install.php`**.', 'Importe el Excel (Paso 11) y haga las pruebas de humo (Anexo F).', 'Respaldo diario: `sudo crontab -u www-data -e` y agregue `0 2 * * * /usr/bin/php /var/www/correspondencia/bin/backup.php`. Copie los respaldos fuera del servidor (rsync/SFTP).', 'Firewall: `sudo ufw allow OpenSSH && sudo ufw allow \'Apache Full\' && sudo ufw enable`.', 'Actualizaciones del sistema operativo: `sudo apt update && sudo apt upgrade` una vez al mes, y active las actualizaciones de seguridad automáticas (unattended-upgrades).']);
note('warn', 'En un VPS **sin técnico** el servidor queda sin actualizar y es vulnerable. Si no tiene un técnico, contrate un hosting administrado (opción A) o un VPS “totalmente administrado”.');

h1('Capítulo 13. Preguntas frecuentes');
table(['Pregunta', 'Respuesta'], [['¿Cuántos usuarios soporta?', 'Con un plan básico moderno, decenas de usuarios simultáneos sin problema. Revise el dimensionamiento del Capítulo 5.'], ['¿Puedo usar el mismo hosting de la página web de la entidad?', 'Sí, si cumple los requisitos (PHP 8.1+, base de datos, .htaccess). Es mejor un subdominio distinto, por ejemplo correspondencia.su-dominio.gob.bo.'], ['¿Se necesita IP fija o abrir puertos?', 'No. Eso solo es necesario si el servidor estuviera dentro de su oficina (opción C). En hosting el proveedor se encarga de todo.'], ['¿Qué pasa si se cae el internet de la oficina?', 'Nadie podrá ingresar hasta que vuelva el internet. Los datos no se pierden: están en el servidor.'], ['¿Quién es dueño de los datos?', 'La entidad. Debe quedar escrito en el contrato (Capítulo 4.4).'], ['¿Cuánto tarda instalar?', 'Con los accesos listos, entre 1 y 3 horas para una persona que sigue este manual por primera vez.'], ['¿Debo pagar licencia del sistema?', 'No: solo paga el servicio de hosting y el dominio.'], ['¿Y si no entiendo un paso?', 'Pida apoyo al soporte del proveedor con el mensaje del Capítulo 10.1 o al responsable técnico del sistema.']], [3200, 6160]);
require('./anexos_hosting.js')(L);
h1('Anexo G. Glosario');
table(['Término', 'Definición'], [['Dominio', 'Nombre de la dirección web.'], ['Hosting', 'Servicio de alquiler de espacio en un servidor.'], ['Document root', 'Carpeta que el servidor muestra al público.'], ['.htaccess', 'Archivo con reglas de seguridad y redirección para Apache.'], ['Cron', 'Tarea programada.'], ['Respaldo', 'Copia de seguridad.'], ['SSL/HTTPS', 'Cifrado y candado de seguridad.'], ['phpMyAdmin', 'Herramienta web para ver y copiar la base de datos.'], ['SFTP', 'Envío seguro de archivos al servidor.'], ['VPS', 'Servidor virtual dedicado a usted.']], [2400, 6960]);
L.generar({ entidad: 'Gobierno Autónomo Municipal', titulo: 'Manual de Contratación e Instalación en Servidor Web', subtitulo: 'Cómo contratar un hosting y poner en línea el Sistema de Correspondencia', version: '1.2', fecha: 'diciembre de 2026', portada: 'p-10-flujo-contratar.jpg', lema: 'Escrito para quien no sabe de informática ni de redes. Los pasos de instalación se probaron en un servidor Apache + PHP + MariaDB.' }, process.argv[2]);
