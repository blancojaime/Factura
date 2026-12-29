const L = require('./lib.js'); const { h1, h2, p, ul, ol, note, img, table, check } = L;
h1('1. Qué es una actualización y por qué conviene hacerla con cuidado');
p('Una **actualización** cambia los programas del sistema (por ejemplo, para corregir un error o agregar una función) **sin borrar sus datos**: los documentos, trámites, usuarios y archivos adjuntos se quedan donde están. Esta guía le enseña, paso a paso, a actualizar el Sistema de Correspondencia que ya está funcionando en su servidor Plesk (gamlaja.com).');
h2('1.1 Qué trae esta actualización (versión 1.6)');
ul(['**Sello QR y cargo de recepción en una sola hoja** (se corrigió la hoja extra con la línea de fecha, hora y NUR).', '**CITE con siglas**, por ejemplo **SMAF-INF-01/2026**, con formato configurable (Administración → Entidad) y «Siglas del CITE» por oficina (Administración → Oficinas).', '**Buscador de destinatarios con colores por oficina** al derivar, crear documentos y en ventanilla.', '**Hoja de ruta** con las nuevas instrucciones: PARA SU ATENCIÓN, ATENCIÓN URGENTE, SE AUTORIZA, PARA SU CONOCIMIENTO, ELABORAR INFORME, PREPARE RESPUESTA, EFECTÚE SEGUIMIENTO, ARCHÍVESE, ACUDIR EN REPRESENTACIÓN y CITAR REUNIÓN.', '**Ventanilla: campo de enlaces web** (Drive, OneDrive…) para escaneos muy pesados; adjuntar archivos se mantiene.', 'Incluye todo lo de las versiones 1.3 a 1.5 (archivos al derivar, QR de seguimiento, eliminar usuarios, plantilla de Excel, logo en el ingreso).']);
img('90-derivar-archivos.jpg', 'Derivar con archivos digitales (novedad de la v1.3, incluida en esta actualización).', 540);
h2('1.2 Qué se toca y qué NO se toca');
table(['Se reemplaza (programas)', 'NO se toca (sus datos)'], [['Carpetas **app**, **public**, **database**, **bin**; archivos **.htaccess** y **VERSION**', 'Carpeta **config** (la conexión a su base de datos)'], ['', 'Carpeta **storage** (archivos adjuntos y respaldos)'], ['', 'La **base de datos** (se ajusta sola si hace falta)']], [4700, 4660]);
note('info', 'El paquete de actualización (**sistema_actualizacion_v1.6.zip**) ya viene preparado: **no contiene** las carpetas config ni storage ni el archivo install.php, así que es imposible que borre sus datos al extraerlo.');
h2('1.3 Cuánto tarda');
p('Entre 30 y 60 minutos la primera vez. Elija un momento en que **pocas personas estén usando el sistema** (por ejemplo, temprano en la mañana o después del horario de oficina) y avise al personal.');

h1('2. Antes de empezar: lista de verificación');
check(['Recibí el archivo **sistema_actualizacion_v1.6.zip** (por el chat) y lo guardé en mi computadora.', 'Tengo el usuario y la contraseña de **Plesk**.', 'Avisé al personal que el sistema estará fuera de servicio unos minutos.', 'Tengo papel y lapicero para anotar la fecha y hora de cada paso.', 'Voy a hacer **los respaldos del capítulo 3 antes de cambiar cualquier cosa**.']);
note('warn', '**No se salte los respaldos.** Si algo saliera mal, el respaldo permite volver exactamente a como estaba. Sin respaldo no hay marcha atrás.');

h1('3. Paso A: hacer los respaldos (obligatorio)');
h2('A1. Respaldo completo con Plesk');
ol(['Entre a Plesk con su usuario y contraseña.', 'En el menú izquierdo pulse **Sitios web y dominios** y, en gamlaja.com, abra **Backup y restauración**.', 'Pulse **Hacer copia de seguridad ahora**. Marque copia **completa** e incluya las bases de datos.', 'Escriba un nombre claro, por ejemplo **Antes de actualizar v1.6**, y pulse Aceptar.', 'Espere a que termine y compruebe que la copia aparece en la lista “Copias existentes”.']);
img('q-08-backup.jpg', 'Copia de seguridad en Plesk (ilustración).', 540);
h2('A2. Respaldo de la base de datos en su computadora');
ol(['En Plesk, menú **Bases de datos**, abra su base (por ejemplo **correspondenciaLaja**) y pulse **phpMyAdmin**.', 'En phpMyAdmin pulse la pestaña **Exportar**, método **Rápido**, formato **SQL**, y pulse **Exportar**.', 'Se descarga un archivo .sql. Cámbiele el nombre agregando la fecha, por ejemplo **respaldo_2026-12-22.sql**, y guárdelo en su computadora y en una memoria USB.']);
img('q-09-exportar-bd.jpg', 'Exportar la base de datos desde phpMyAdmin (ilustración).', 520);
h2('A3. Copia de su configuración y de los archivos adjuntos');
ol(['En Plesk, menú **Archivos**, entre a **httpdocs/correspondencia/config**.', 'Descargue el archivo **config.php** (menú de la fila → Descargar) y guárdelo con los otros respaldos. **No lo comparta con nadie**: contiene la clave de su base de datos.', 'Si el servicio tiene muchos adjuntos, descargue también la carpeta **storage** (puede comprimirla primero: marque la carpeta → **Comprimir** → descargue el ZIP).']);
note('ok', 'Tiene tres respaldos: la copia de Plesk, el archivo .sql y el config.php (más los adjuntos). Recién ahora puede continuar.');

h1('4. Paso B: subir y aplicar la actualización');
h2('B1. Subir el archivo de actualización');
ol(['En Plesk, menú **Archivos**, entre a la carpeta **httpdocs**. Allí debe ver la carpeta **correspondencia** (la del sistema).', 'Pulse **Cargar** y elija **sistema_actualizacion_v1.6.zip** de su computadora. Espere a que termine de subir.']);
img('q-04-archivos.jpg', 'Subir el ZIP y extraerlo dentro de httpdocs (ilustración).', 540);
note('warn', 'Suba el ZIP en **httpdocs** (la carpeta que contiene a correspondencia), **no** dentro de correspondencia. El ZIP trae adentro una carpeta llamada correspondencia, y al extraerlo en httpdocs reemplaza exactamente los archivos del sistema.');
h2('B2. Extraer reemplazando');
ol(['En **httpdocs** marque el ZIP y pulse **Extraer archivos**.', 'Si Plesk pregunta qué hacer con archivos que ya existen, elija **Reemplazar** / **Sobrescribir** y pulse Aceptar.', 'Cuando termine, **elimine el ZIP** (marque → Eliminar).']);
note('tip', 'Resumen para no equivocarse: **el ZIP se sube y se extrae en httpdocs**. Al final, **config** y **storage** siguen intactos.');
h2('B3. Comprobar que quedó bien');
ol(['Entre a **httpdocs/correspondencia** y compruebe que existe un archivo llamado **VERSION** (con “1.6” adentro).', 'Entre a **config** y compruebe que **config.php** sigue ahí.', 'Entre a **public** y compruebe que **NO** existe **install.php**. Si por alguna razón apareció, **elimínelo**.']);
h2('B4. Abrir el sistema');
ol(['Abra https://gamlaja.com en el navegador y presione **Ctrl + F5** (recarga sin usar la memoria del navegador).', 'Ingrese con su usuario. Al abrir por primera vez, el sistema aplica **solo** los ajustes de la base de datos (puede tardar un par de segundos).', 'Baje hasta el final de la pantalla: debe decir **“Sistema de Correspondencia v1.6”**.']);
note('ok', 'Si ve “v1.6” al final de la pantalla, la actualización se aplicó. Sus documentos, usuarios y archivos siguen como estaban.');
note('info', 'Si ve la versión anterior, espere un minuto y vuelva a presionar Ctrl + F5: el servidor guarda temporalmente una copia de los programas.');

h1('5. Paso C: probar la nueva función y lo importante');
table(['N.º', 'Prueba', 'Resultado esperado', 'OK'], [
 ['1', 'Ingresar con su usuario', 'Entra normalmente y ve sus bandejas', '☐'],
 ['2', 'Abrir un trámite en Hojas de Ruta → Derivar', 'Aparece el campo “Archivos digitales (opcional)”', '☐'],
 ['3', 'Derivar a un compañero adjuntando un PDF pequeño', 'Mensaje “Derivación oficial registrada. Se adjuntaron 1 archivo(s).”', '☐'],
 ['4', 'Pedir al compañero que abra su Entrada', 'Ve el archivo y puede descargarlo', '☐'],
 ['5', 'Abrir Seguimiento del trámite', 'Se ve el archivo en el paso de esa derivación', '☐'],
 ['6', 'Imprimir la hoja de ruta (PDF)', 'En “Adjunto” figura el nombre del archivo', '☐'],
 ['7', 'Probar un archivo no permitido (por ejemplo .exe)', 'El sistema lo rechaza y NO deriva', '☐'],
 ['8', 'Abrir https://gamlaja.com/config/config.php', 'Error 403 o 404 (nunca ver contenido)', '☐'],
 ['9', 'Consulta pública con NUR y código de control', 'Funciona y termina con la CONCLUSIÓN en negrillas', '☐'],
 ['10', 'Hojas de Ruta → Imprimir solo el reverso (QR)', 'Aparece el QR en la media derecha; al escanearlo con el celular se abre el seguimiento', '☐'],
 ['11', 'Administración → Entidad: Dirección pública = https://gamlaja.com', 'El QR del reverso usa esa dirección', '☐'],
 ['12', 'Administración → Diagnóstico del servidor', 'Versión v1.6 y sin errores', '☐']], [600, 3300, 4560, 900]);
img('91-derivado-con-archivo.jpg', 'Derivación con archivo registrada. 1 mensaje, 2 archivo adjunto.', 560);
img('92-entrada-con-archivo.jpg', 'El destinatario ve el archivo en su Entrada. 1 archivo, 2 botón Recepcionar.', 560);
note('info', 'Hay un **límite de tamaño**: el sistema acepta hasta 10 MB por archivo, y además el servidor tiene su propio límite en PHP (upload_max_filesize y post_max_size; la guía de instalación indicó 20M y 25M). Para archivos más grandes, comprímalos o divídalos.');

h1('6. Si algo sale mal: cómo volver atrás');
table(['Problema', 'Qué hacer'], [
 ['Pantalla en blanco o error 500 tras actualizar', 'Presione Ctrl + F5. Si persiste, revise que extrajo el ZIP en la carpeta correcta (B2) y que existen app, public, database y bin dentro de httpdocs/correspondencia. Si no logra resolverlo, vuelva atrás (abajo).'],
 ['Dice “El sistema ya está instalado… elimine install.php”', 'Elimine public/install.php (B3).'],
 ['Pide instalar de nuevo el sistema', 'Falta config/config.php (se borró por error). Súbalo desde el respaldo A3 a httpdocs/correspondencia/config.'],
 ['Sigue apareciendo la versión anterior', 'Espere 1 minuto y presione Ctrl + F5; confirme que el archivo VERSION dice 1.6.'],
 ['No se pueden subir archivos grandes', 'Revise en Plesk → PHP los valores upload_max_filesize y post_max_size.'],
 ['Se perdieron datos o el sistema no abre', 'Vuelva atrás con el respaldo (abajo) y escriba al soporte.']], [3300, 6060]);
h2('6.1 Volver atrás (restaurar el respaldo)');
ol(['En Plesk, **Backup y restauración**, elija la copia **“Antes de actualizar v1.6”** y pulse **Restaurar**.', 'Marque restaurar **archivos del sitio** y **bases de datos** y confirme.', 'Espere a que termine, presione Ctrl + F5 y verifique que el sistema abre como antes.', 'Si solo se dañó la base de datos, también puede importarla desde phpMyAdmin (pestaña **Importar**) con su archivo .sql.']);
note('warn', 'Restaurar vuelve **todo** al momento del respaldo: lo que se haya registrado en el sistema después de ese momento se perdería. Por eso conviene actualizar cuando casi no hay actividad.');

h1('7. Después de actualizar');
ul(['Avise al personal que ya puede usar el sistema y explíqueles la nueva opción de adjuntar archivos al derivar.', 'Guarde los respaldos por lo menos un mes.', 'Anote en el cuadro de control de versiones la fecha de la actualización.']);
h2('7.1 Control de versiones');
table(['Versión', 'Fecha de actualización', 'Responsable', 'Respaldo guardado en', 'Observaciones'], [['1.2', 'Instalación inicial', '', '', ''], ['1.3', '', '', '', 'Adjuntar archivos al derivar'], ['1.4', '', '', '', 'QR de seguimiento, papel Carta, estabilidad'], ['1.5', '', '', '', 'Eliminar usuarios, plantilla Excel, logo'], ['1.6', '', '', '', 'Sello en una hoja, CITE con siglas, buscador, enlaces web'], ['', '', '', '', '']], [1000, 2000, 1900, 2200, 2260]);
h2('7.2 Cómo se hacen las próximas actualizaciones');
p('Siempre es igual: (1) usted recibe un nuevo ZIP “sistema_actualizacion_vX.zip”; (2) hace los **respaldos** del capítulo 3; (3) sube y extrae el ZIP como en el capítulo 4; (4) comprueba la versión y hace las pruebas del capítulo 5. No es necesario volver a instalar ni a importar el Excel.');
note('info', 'Si usted instaló el sistema con un hosting distinto de Plesk (por ejemplo cPanel), el procedimiento es el mismo: respaldos, subir el ZIP a la carpeta del sistema, extraer reemplazando, verificar.');

h1('Anexo A. Mensaje para el soporte del proveedor');
p('**“Estamos actualizando una aplicación PHP en gamlaja.com. Necesitamos que la restauración de copias de seguridad esté habilitada, PHP con upload_max_filesize de 20M y post_max_size de 25M, y que nos indiquen dónde ver el registro de errores del dominio. Gracias.”**');
h1('Anexo B. Registro de la actualización');
table(['Dato', 'Valor'], [['Fecha y hora de inicio', ''], ['Persona que actualiza', ''], ['Respaldo Plesk “Antes de actualizar v1.6” (✔)', ''], ['Archivo .sql guardado en', ''], ['config.php guardado en', ''], ['Versión mostrada al final (debe ser v1.3)', ''], ['Pruebas del capítulo 5 (n.º aprobadas de 9)', ''], ['Problemas encontrados', '']], [4700, 4660]);
L.generar({ entidad: 'Gobierno Autónomo Municipal', titulo: 'Manual de Actualización del Sistema', subtitulo: 'Cómo actualizar la aplicación ya instalada en su servidor (Plesk) — versión 1.6', version: '1.6', fecha: 'diciembre de 2026', portada: '90-derivar-archivos.jpg', lema: 'Escrito para quien no es informático. Pantallas del sistema: reales; pantallas de Plesk: ilustraciones.' }, process.argv[2]);
