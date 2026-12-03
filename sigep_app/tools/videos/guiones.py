"""Guiones de los videos de capacitación: (id de escena, título en pantalla, narración)."""
GUIONES = {
"01_Instalacion_y_Activacion": [
("intro", "Capacitación JB Reportes SIGEP · 1. Instalación y activación",
 "Bienvenido a la capacitación de JB Reportes Sigep. En esta serie de cinco videos breves aprenderá a instalar la aplicación, configurarla, procesar los reportes del Sigep y generar los informes ejecutivos. "
 "La aplicación funciona sin conexión a internet: toda su información permanece en su computadora. En este primer video veremos la instalación y la activación de la licencia."),
("instalar", "Instalación en Windows",
 "Para instalar, descargue desde la página de GitHub del proyecto el archivo JB Reportes Sigep Instalador, punto exe, y haga doble clic sobre él. "
 "Si Windows muestra el aviso de protección, pulse Más información y luego Ejecutar de todas formas, porque el programa no tiene firma digital. "
 "El instalador descarga los componentes, los instala y crea un único icono verde en el escritorio y en el menú de inicio. "
 "Si la aplicación estaba abierta, el instalador la cierra automáticamente. Para desinstalarla, use Configuración de Windows, Aplicaciones, y busque JB Reportes Sigep."),
("prueba", "Primera ejecución: ventana de activación",
 "Al abrir la aplicación por primera vez aparece la ventana de activación. Arriba se muestra el estado de la licencia: usted dispone de quince días de prueba con todas las funciones. "
 "Observe el identificador de equipo, formado por cuatro grupos de cuatro caracteres. Es único para cada computadora. Pulse el botón Copiar y envíelo a la persona que emite las licencias."),
("invalida", "Llave incorrecta o incompleta",
 "Cuando reciba su llave de licencia, péguela en el recuadro y pulse Activar. Si la llave está incompleta, fue modificada, o corresponde a otro equipo, la aplicación muestra un mensaje de error y no se activa. "
 "Verifique que copió la llave completa, desde las letras J B uno hasta el final."),
("valida", "Activación correcta",
 "Con una llave correcta, la aplicación confirma la activación e indica el nombre del cliente, la fecha de vencimiento y el equipo. "
 "También puede cargar directamente el archivo con extensión jota be key que le envíe el administrador, usando el botón Cargar archivo. La licencia queda guardada y no tendrá que repetir este paso."),
("barra", "Estado de la licencia en la ventana principal",
 "Ya en la ventana principal, arriba a la derecha verá el estado de su licencia. Con el botón Licencia puede consultar en cualquier momento el estado, la fecha de vencimiento y el identificador del equipo. "
 "Recuerde que la licencia está ligada a este equipo: si cambia de computadora, solicite una nueva indicando el nuevo identificador."),
("cierre", "Siguiente video: configuración inicial",
 "Con esto concluye la instalación y activación. En el siguiente video configuraremos los datos de la institución y los catálogos. Gracias."),
],
"02_Configuracion_Inicial": [
("intro", "Capacitación JB Reportes SIGEP · 2. Configuración inicial",
 "En este segundo video configuraremos la aplicación antes de procesar los reportes. Son dos pasos: registrar los datos de la institución, y cargar los catálogos de libretas bancarias, programas, fuentes y organismos financiadores. "
 "Esta configuración se hace una sola vez y se conserva para todos los procesos."),
("institucion", "Pestaña 1 · Institución",
 "En la pestaña uno, Institución, escriba el nombre de la entidad, su código Sigep y la gestión. Complete también los datos de la máxima autoridad ejecutiva, con su cargo, y de los responsables de presupuesto y de tesorería, y la ciudad. "
 "Estos datos aparecen en la carátula y en las firmas de los informes ejecutivos."),
("logo", "Logotipo y guardado",
 "Puede agregar el logotipo de la institución con el botón Elegir logo; se incluirá en la carátula de los informes en Word y en PDF. "
 "Cuando termine, pulse Guardar. Los datos quedan almacenados en la base local de la aplicación."),
("libretas", "Pestaña 2 · Libretas bancarias",
 "En la pestaña dos, Configuración, hay cuatro catálogos. El primero son las libretas bancarias: número de libreta y denominación. "
 "Puede crearlas una por una, o importarlas desde un archivo Excel con dos columnas. Pulse Importar desde Excel, seleccione el archivo, y la aplicación informa cuántos registros se importaron o actualizaron. "
 "Estas denominaciones complementan las tablas y los informes, mostrando el nombre de la libreta junto a su número."),
("programas", "Programas presupuestarios",
 "El segundo catálogo son los programas presupuestarios. Cada programa tiene un código de tres dígitos y su denominación. "
 "Se importan de la misma manera, desde un Excel con dos columnas. Estos nombres sirven para descomponer la categoría programática en programa, proyecto y actividad, y para presentar la ejecución por programa con su denominación completa."),
("fuentes", "Fuentes y organismos financiadores",
 "El tercer y cuarto catálogo son las fuentes de financiamiento y los organismos financiadores. Puede importar cada uno por separado, o ambos desde un solo Excel de cuatro columnas: código y denominación de la fuente, y código y denominación del organismo. "
 "Si un código ya existe, se actualiza su denominación; no se duplica."),
("respaldo", "Pestaña 6 · Historial y respaldos",
 "Una recomendación final: en la pestaña seis, Historial y respaldos, puede crear una copia de seguridad de toda su información, y restaurarla en caso necesario. "
 "Haga un respaldo periódico y guárdelo fuera de la computadora."),
("cierre", "Siguiente video: carga y procesamiento",
 "La configuración está lista. En el siguiente video cargaremos los reportes del Sigep y los procesaremos. Gracias."),
],
"03_Carga_y_Procesamiento": [
("intro", "Capacitación JB Reportes SIGEP · 3. Carga y procesamiento",
 "En este tercer video procesaremos los reportes del Sigep. La aplicación limpia los archivos, los relaciona mediante la clave del comprobante C treinta y uno, y consolida todo en tablas planas. "
 "Necesita cuatro reportes obligatorios, y uno opcional de control."),
("reportes", "Los reportes que se utilizan",
 "El Reporte uno es la ejecución presupuestaria de gastos, en Excel. El Reporte siete es la estructura programática, en Excel. "
 "El Reporte nueve es la ejecución con preventivo, compromiso, devengado y pagado, también en Excel. "
 "El Reporte diez es el detalle de pagos a beneficiarios, y se obtiene en PDF. Opcionalmente, puede agregar el PDF de devengado por categoría programática, que la aplicación usa para comprobar sus resultados."),
("corte", "Pestaña 3 · Fecha de corte y gestión",
 "En la pestaña tres, Carga y procesamiento, indique primero la fecha de corte, con el formato día, mes, año, y la gestión. "
 "Si deja marcada la casilla de excluir movimientos posteriores al corte, el Reporte nueve y el Reporte diez se limitan hasta esa fecha, de modo que todos los reportes coincidan en el mismo periodo."),
("archivos", "Cargar los archivos",
 "Ahora cargue los archivos. Puede arrastrar todos juntos sobre la ventana y la aplicación los clasifica sola, o usar el botón Examinar de cada recuadro. "
 "Cada recuadro se marca con una señal verde cuando recibe un archivo con el formato correcto. Los tres reportes obligatorios habilitan los botones de validación y de procesamiento."),
("validar", "Paso 1 · Validar columnas",
 "El primer paso es validar columnas. A veces el Sigep cambia el nombre de una cabecera. La aplicación compara cada cabecera con las esperadas, y propone la equivalencia más parecida, indicando el porcentaje de coincidencia. "
 "Usted revisa la propuesta, la corrige si es necesario y confirma. La decisión se guarda, de modo que la próxima vez la columna se reconozca automáticamente."),
("procesar", "Paso 2 · Procesar y consolidar",
 "El segundo paso es Procesar y consolidar. La barra de progreso muestra cada etapa: lectura de los reportes, eliminación de filas basura, descomposición de la categoría programática en programa, proyecto y actividad, "
 "recuperación del código y la denominación completos de cada proyecto, y el cruce de los devengados con los pagos mediante la clave del comprobante C treinta y uno. "
 "La consola va registrando cada acción para que pueda auditarlas."),
("tarjetas", "Interpretar los resultados",
 "Al terminar, las tarjetas resumen el proceso. Registros leídos, filas basura eliminadas y columnas renombradas. La conciliación entre el Reporte nueve y el Reporte diez indica qué porcentaje de los pagos pudo relacionarse. "
 "Los C treinta y uno pendientes de pago muestran los devengados que aún no tienen pago, con su monto. Y los pagos sin cruce son los del Reporte diez que no se encontraron, por ejemplo los de la Secuencia S I P. "
 "Revise estas cifras antes de generar los informes."),
("cierre", "Siguiente video: tablas planas e informes",
 "Con el proceso terminado, en el siguiente video exportaremos las tablas planas y generaremos los informes ejecutivos. Gracias."),
],
"04_Tablas_Planas_e_Informes": [
("intro", "Capacitación JB Reportes SIGEP · 4. Tablas planas e informes",
 "En este cuarto video usaremos los resultados del proceso: exportaremos las tablas planas y generaremos los informes ejecutivos de ejecución presupuestaria."),
("planas", "Pestaña 4 · Tablas planas",
 "En la pestaña cuatro, Tablas planas, elija la carpeta de salida y pulse el botón para exportar. Se generan archivos Excel limpios: con los encabezados en la primera fila, sin celdas combinadas, con filtros activos, "
 "los códigos como texto, las fechas como fecha y los importes como números. Están listos para tablas dinámicas y para análisis posteriores."),
("integral", "La tabla integral Reporte 9 más Reporte 10",
 "La tabla más importante es la integral, que une el Reporte nueve con el Reporte diez. Cada fila trae el programa, el proyecto completo con su denominación, la actividad, el comprobante C treinta y uno, la fecha, la partida, la fuente, el organismo, "
 "la glosa, el beneficiario, la libreta, el cheque o la transferencia y el monto pagado. Observe que los importes se muestran con el formato boliviano: punto para los miles y coma para los decimales."),
("informes", "Pestaña 5 · Informes",
 "En la pestaña cinco, Informes, marque los formatos que necesita: informe ejecutivo en Word, en PDF, y los cuadros anexos en Excel con fórmulas, que además incluyen una auditoría contra el PDF de control. "
 "La opción de incluir todas las filas detalladas genera cientos de páginas; por defecto se muestran las de mayor importe y el total completo queda en el Excel. Pulse Generar informes."),
("estructura", "Estructura del informe: de lo general a lo específico",
 "El informe va de lo general a lo específico. Primero, la ejecución presupuestaria por programa. Segundo, por categoría programática. Tercero, por categoría programática, fuente y organismo financiador. Cuarto, por partidas de gasto. "
 "Y finalmente, la ejecución detallada: programa, categoría programática, comprobante C treinta y uno con su preventivo, compromiso, devengado, pagado y secuencia S I P, fecha, partida, fuente, organismo, glosa, beneficiario, cheque o transferencia, y monto pagado."),
("analisis", "Interpretación, conclusión y recomendaciones",
 "Cada tabla incluye su interpretación de los datos, una conclusión y recomendaciones de la mejor estrategia para la ejecución. El texto se redacta automáticamente con las cifras reales: "
 "compara el porcentaje ejecutado con el ritmo esperado a la fecha de corte, señala los programas rezagados y los saldos por ejecutar, y sugiere acciones. Revíselo siempre antes de presentarlo: es un apoyo, y la responsabilidad del informe es suya."),
("cierre", "Siguiente video: emisión de licencias",
 "Con esto sabe procesar los reportes y generar los informes. El último video es para el administrador, y explica cómo emitir licencias. Gracias."),
],
"05_Emision_de_Licencias": [
("intro", "Capacitación JB Reportes SIGEP · 5. Emisión de licencias (administrador)",
 "Este último video es para el administrador de la aplicación: explica cómo emitir licencias a los clientes. Se hace con un programa pequeño, el Emisor de licencias, y con su llave privada."),
("llave", "Cuide su llave privada",
 "La llave privada es un archivo llamado J B clave privada. Con ella se firman las licencias, y es lo único que las hace válidas. Guárdela solamente en su equipo, haga una copia de respaldo, y no la envíe a nadie ni la suba a internet. "
 "Si la pierde, no podrá emitir más licencias; y si alguien la obtiene, podrá emitirlas sin su permiso."),
("datos", "Paso 1 y 2: llave, cliente y equipo",
 "Abra el programa Emisor Licencias J B, punto exe. No necesita instalación. Si su archivo de llave está en la misma carpeta o en Descargas, el programa lo encuentra solo; si no, pulse Buscar y selecciónelo. "
 "Luego escriba el nombre del cliente o entidad, y pegue el identificador de equipo que el cliente le envió desde su ventana de activación."),
("vence", "Paso 3: vencimiento",
 "Indique la fecha de vencimiento con el formato año, mes, día; por defecto es de un año. Si la licencia no debe vencer, marque Licencia perpetua."),
("emitir", "Paso 4: emitir la licencia",
 "Pulse Emitir licencia. El programa primero comprueba que su llave corresponde a la aplicación, y si no corresponde se lo advierte. Si todo está bien, muestra la llave de licencia y guarda un archivo con extensión jota be key, junto a su llave privada. "
 "Además registra la emisión en el archivo licencias emitidas, punto c s v, con la fecha, el cliente, el equipo y el vencimiento, como control."),
("enviar", "Paso 5: enviar al cliente",
 "Envíe al cliente el archivo jota be key, o pulse Copiar llave y péguela en un correo o mensaje. El cliente la carga en la ventana de activación y listo. "
 "Cada licencia sirve únicamente para el equipo indicado. Si el cliente cambia de computadora, repita el procedimiento con el nuevo identificador."),
("registro", "Registro de las licencias emitidas",
 "Cada emisión queda registrada en el archivo licencias emitidas, punto c s v, que puede abrir con Excel. Allí encontrará la fecha de emisión, el cliente, la entidad, el identificador del equipo, el vencimiento y el nombre del archivo generado. "
 "Es su control para saber a quién entregó cada licencia y cuándo vence, y para renovarlas a tiempo."),
("consejos", "Buenas prácticas",
 "Algunas recomendaciones. Verifique siempre el identificador de equipo antes de emitir: debe tener dieciséis caracteres, en cuatro grupos. Para una renovación, emita una nueva licencia con el mismo identificador y una nueva fecha de vencimiento. "
 "Y si un cliente reporta que su llave no funciona, compruebe que el identificador corresponde a su equipo actual, y que la llave se copió completa."),
("cierre", "Fin de la capacitación",
 "Esto concluye la serie de capacitación de JB Reportes Sigep. Para más detalle consulte los manuales de implementación, de activación y de emisión de licencias. Gracias por su atención."),
],
}
