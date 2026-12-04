"""Genera los manuales de activación:  python tools/generar_manual_activacion.py
  · docs/Manual_Activacion_JB_Reportes_SIGEP.(docx|pdf)  -> para el USUARIO (se instala con el programa)
  · docs/Manual_Emision_Licencias_JB.(docx|pdf)          -> para el PROVEEDOR (no se instala; contiene el procedimiento de emisión)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docx_utils import Manual  # noqa: E402

VERSION = "1.5.0"

# ======================================================================================= usuario
m = Manual("JB Reportes SIGEP · Manual de activación")
m.portada("Manual de activación", "Licencia de uso de JB Reportes SIGEP", VERSION)
m.H("Contenido")
for t in ["1. ¿Qué es la licencia?", "2. Estados de la aplicación", "3. Activar la aplicación paso a paso", "4. Verificar que la activación fue correcta", "5. Renovación, cambio de equipo y reinstalación",
          "6. Mensajes y soluciones", "7. Dónde se guarda la licencia", "8. Preguntas frecuentes", "9. Lista de verificación de la activación"]:
    m.P(t, justify=False)
m.pagebreak()

m.H("1. ¿Qué es la licencia?")
m.P("JB Reportes SIGEP se activa con una llave externa: un texto que comienza con «JB1-» (o un archivo con extensión .jbkey) emitido por el proveedor. "
    "La llave está firmada digitalmente, de modo que no puede fabricarse ni modificarse; además queda atada al equipo donde se instala (identificado por un ID de equipo) y, cuando corresponde, a una fecha de vencimiento.")
m.T(["Concepto", "Qué significa"], [
    ["ID de equipo", "Código del formato XXXX-XXXX-XXXX-XXXX que identifica su computadora. Lo muestra la propia aplicación; el proveedor lo necesita para emitir su llave."],
    ["Llave de licencia", "Texto «JB1-…» o archivo .jbkey. Se pega o se carga en la ventana de activación."],
    ["Vencimiento", "Fecha hasta la cual la llave es válida. Puede ser perpetua (sin vencimiento)."],
    ["Modo de prueba", "15 días de uso completo desde el primer arranque, sin llave, para evaluar la aplicación."]], [3.5, 12.5])
m.BOX("Funciona sin internet:", "la activación se verifica en su equipo. La aplicación no envía datos a ningún servidor.", "E8F6E8")

m.H("2. Estados de la aplicación")
m.T(["Estado", "Cómo se ve", "Qué puede hacer"], [
    ["Modo de prueba", "Arriba a la derecha: «Modo de prueba: N días restantes».", "Usar toda la aplicación hasta agotar los días; activar cuando reciba su llave."],
    ["Licenciada", "«Licenciada a [entidad] · vence el [fecha]» (o «perpetua»).", "Uso normal. Se muestran los días que faltan para el vencimiento."],
    ["Vencida", "Al abrir, la ventana de activación indica «La licencia venció el …».", "Sus datos están intactos; solicite la renovación y active la nueva llave."],
    ["Prueba terminada", "«El período de prueba de 15 días terminó. Active una licencia.»", "Active con su llave para continuar."]], [3, 6.5, 6.5])

m.H("3. Activar la aplicación paso a paso")
m.H("3.1 Obtener el ID de equipo", 2)
m.N(["Abra JB Reportes SIGEP. Si es la primera vez (o no hay licencia activa) aparece la ventana «Activación de JB Reportes SIGEP». "
     "En otro momento puede abrirla con el botón «Licencia…» (arriba a la derecha de la ventana principal).",
     "En el punto 1 se muestra su ID de equipo. Pulse «Copiar» para copiarlo al portapapeles.",
     "Envíe ese ID al proveedor (correo, mensajería) junto con el nombre de la entidad que será licenciada."])
m.IMG("a01_prueba.png", "Figura 1. Ventana de activación: ID de equipo, campo para la llave y opción de continuar en modo de prueba.", 10.5)
m.H("3.2 Ingresar la llave", 2)
m.N(["Cuando el proveedor le entregue la llave, abra de nuevo la ventana de activación.",
     "Opción A: pegue el texto «JB1-…» completo en el recuadro del punto 2 (cuidado de no cortar el final del texto).",
     "Opción B: pulse «Cargar archivo .jbkey…» y seleccione el archivo recibido.",
     "Pulse «Activar»."])
m.IMG("a03_activada.png", "Figura 2. Activación correcta: mensaje en verde con la entidad y el vencimiento.", 10.5)
m.P("Si la llave es válida, la ventana muestra «✔ Licenciada a … · vence el …» y se cierra sola. Mientras no tenga llave puede pulsar «Continuar en modo de prueba» y usar la aplicación durante los días indicados.")

m.H("4. Verificar que la activación fue correcta")
m.P("En la parte superior derecha de la ventana principal debe leerse «Licenciada a [su entidad] · vence el [fecha]». También puede pulsar «Licencia…» para ver el estado.")
m.IMG("a04_barra_licenciada.png", "Figura 3. Ventana principal con la licencia activa (texto en la franja superior).", 13)

m.H("5. Renovación, cambio de equipo y reinstalación")
m.T(["Situación", "Qué hacer"], [
    ["Renovar antes del vencimiento", "Solicite una llave nueva con el mismo ID de equipo y actívela (botón «Licencia…»). No hace falta reinstalar."],
    ["Licencia vencida", "Igual que la renovación: sus datos no se pierden. Active la nueva llave."],
    ["Cambió de computadora", "La llave está atada al equipo: envíe al proveedor el ID del equipo nuevo y active la llave que reciba."],
    ["Reinstaló Windows", "El ID de equipo puede cambiar. Abra la aplicación, copie el ID mostrado y, si es distinto, solicite una llave nueva."],
    ["Actualizó la aplicación", "La licencia se conserva; no hay que activar de nuevo."],
    ["Varios equipos", "Se necesita una llave por cada equipo (cada uno con su propio ID)."]], [4.5, 11.5])

m.H("6. Mensajes y soluciones")
m.T(["Mensaje", "Causa", "Solución"], [
    ["Formato de llave no reconocido (debe iniciar con JB1-)", "Se pegó texto distinto de la llave (por ejemplo, el cuerpo del correo).", "Copie únicamente la llave que empieza con JB1-, o use el archivo .jbkey."],
    ["La llave no es auténtica (firma inválida o texto incompleto)", "La llave está cortada, alterada o con caracteres de más.", "Pegue de nuevo la llave completa o cargue el archivo .jbkey."],
    ["Esta llave fue emitida para otro equipo", "La llave se generó con el ID de otra computadora.", "Envíe al proveedor el ID que muestra ESTE equipo."],
    ["La licencia venció el …", "Terminó la vigencia.", "Solicite la renovación con el mismo ID de equipo."],
    ["El período de prueba terminó", "Pasaron los 15 días sin activar.", "Active su llave."],
    ["Se detectó que la fecha del equipo fue retrocedida", "Se atrasó el reloj de Windows.", "Corrija la fecha y hora del sistema y vuelva a abrir."]], [5, 5, 6], 8.5)
m.IMG("a02_invalida.png", "Figura 4. Ejemplo de mensaje de error con una llave incompleta.", 10.5)

m.H("7. Dónde se guarda la licencia")
m.B(["La llave activada se guarda en %APPDATA%\\JBReportesSIGEP\\licencia.jbkey (junto con la base de datos y los respaldos).",
     "Desinstalar el programa NO borra la licencia; al reinstalar sigue activa. Para desactivar un equipo, elimine ese archivo.",
     "Conserve el archivo .jbkey que le entregó el proveedor como copia de seguridad."])

m.H("8. Preguntas frecuentes")
m.T(["Pregunta", "Respuesta"], [
    ["¿Necesito internet para activar?", "No. Solo necesita comunicar su ID de equipo y recibir la llave por el medio que prefiera."],
    ["¿Puedo usar la misma llave en otra computadora?", "No. Cada llave sirve solo para el equipo cuyo ID se indicó al solicitarla."],
    ["¿Qué pasa con mis datos si la licencia vence?", "Nada: los datos y respaldos permanecen. Solo se pide activar una llave vigente."],
    ["¿Se puede extender la prueba?", "No desde la aplicación; solicite una licencia al proveedor."],
    ["Cambié el nombre del equipo, ¿cambia el ID?", "No. El ID depende de la instalación de Windows, no del nombre del equipo."]], [6, 10])

m.H("9. Lista de verificación de la activación")
m.T(["#", "Paso", "Resultado esperado", "OK"], [
    ["1", "Abrir la aplicación por primera vez", "Aparece la ventana de activación con su ID de equipo", "☐"], ["2", "Copiar el ID y enviarlo al proveedor", "Mensaje «ID copiado al portapapeles»", "☐"],
    ["3", "Recibir la llave y pegarla (o cargar el .jbkey)", "El texto aparece completo en el recuadro", "☐"], ["4", "Pulsar «Activar»", "«✔ Licenciada a … · vence el …»", "☐"],
    ["5", "Revisar la franja superior de la ventana principal", "Muestra la licencia y el vencimiento", "☐"], ["6", "Cerrar y volver a abrir la aplicación", "Entra directamente, sin pedir activación", "☐"]], [0.8, 6.2, 7.2, 1.2])
m.guardar("Manual_Activacion_JB_Reportes_SIGEP")

# ======================================================================================= proveedor
v = Manual("JB Reportes SIGEP · Manual de emisión de licencias (uso del proveedor)")
v.portada("Manual de emisión de licencias", "Procedimiento del proveedor · JB Reportes SIGEP", VERSION)
v.H("Contenido")
for t in ["1. Cómo funciona el licenciamiento", "2. Requisitos y preparación", "3. La llave privada: custodia", "4. Emitir una licencia (herramienta gráfica)", "5. Emitir una licencia (línea de comandos)",
          "6. Registro de licencias emitidas", "7. Verificar una llave", "8. Renovaciones, cambios de equipo y casos especiales", "9. Si la llave privada se compromete", "10. Procedimiento de entrega al cliente", "11. Alcance y límites"]:
    v.P(t, justify=False)
v.pagebreak()
v.H("1. Cómo funciona el licenciamiento")
v.P("Cada licencia es un texto «JB1-<datos>.<firma>». Los datos (cliente, entidad, fecha de emisión, vencimiento e ID de equipo) se firman con la llave PRIVADA del proveedor (Ed25519). "
    "La aplicación solo contiene la llave PÚBLICA, que sirve para verificar firmas pero no para crearlas. Así, nadie puede fabricar ni alterar una licencia sin la llave privada.")
v.T(["Elemento", "Dónde está", "Quién lo tiene"], [
    ["Llave pública (PUBLIC_KEY_B64)", "En el código: app/licencia.py", "Todos (va dentro de la aplicación)"],
    ["Llave privada (JB_clave_privada.key)", "Solo en el equipo del proveedor, fuera de GitHub", "Únicamente el proveedor"],
    ["Licencia (.jbkey / texto JB1-…)", "Se entrega al cliente", "El cliente"],
    ["Registro de licencias emitidas (licencias_emitidas.csv)", "Junto a la llave privada", "El proveedor"]], [5.5, 6, 4.5])
v.H("2. Requisitos y preparación")
v.B(["Python 3.12 o superior y el paquete cryptography:  pip install cryptography",
     "El proyecto descargado (carpeta tools/ con emisor_licencias_gui.py y emisor_licencias.py).",
     "El archivo JB_clave_privada.key guardado en una carpeta segura (por ejemplo, un disco cifrado o un USB propio)."])
v.H("3. La llave privada: custodia")
v.B(["NUNCA la suba a GitHub, correo ni nubes compartidas; quien la tenga puede emitir licencias válidas.",
     "Haga al menos dos copias de seguridad cifradas en lugares distintos. Si se pierde, habrá que rotar el par de llaves y reemitir todas las licencias (sección 9).",
     "El archivo .gitignore del proyecto ya excluye *.key, *.jbkey y la carpeta llaves_privadas/ para evitar subidas accidentales."])
v.H("4. Emitir una licencia (herramienta gráfica)")
v.N(["Abra una ventana de comandos en la carpeta del proyecto y ejecute:  python tools/emisor_licencias_gui.py",
     "En «Llave privada» pulse «Examinar…» y elija JB_clave_privada.key.",
     "Escriba el nombre del Cliente (y, opcionalmente, la Entidad si difiere).",
     "Pegue el ID de equipo que le envió el cliente (formato XXXX-XXXX-XXXX-XXXX).",
     "Indique el vencimiento (AAAA-MM-DD) o marque «Licencia perpetua».",
     "Pulse «Emitir licencia». La llave aparece en el recuadro inferior; use «Copiar llave» para pegarla en un correo."])
v.IMG("e01_emisor.png", "Figura 1. Emisor de licencias: datos del cliente, ID de equipo, vencimiento y la llave emitida.", 12.5)
v.P("La herramienta guarda además un archivo licencia_<cliente>_<fecha>.jbkey junto a la llave privada, listo para adjuntar al cliente.")
v.BOX("ID de equipo «*»:", "una licencia con * no queda atada a un equipo y puede usarse en cualquiera. Úsela solo para cortesías o demostraciones, con vencimiento corto.")
v.H("5. Emitir una licencia (línea de comandos)")
v.P("python tools/emisor_licencias.py emitir --privada JB_clave_privada.key --cliente \"GAM de Laja\" --maquina A433-6A35-77D0-80B4 --vence 2027-12-31", bold=True)
v.B(["Sin --vence la licencia es perpetua.", "--entidad permite nombrar la entidad si es distinta del cliente.", "--salida define el nombre del archivo .jbkey."])
v.H("6. Registro de licencias emitidas")
v.P("Cada emisión (gráfica o por comandos) agrega una fila a licencias_emitidas.csv, en la carpeta de la llave privada: fecha de emisión, cliente, entidad, ID de equipo, vencimiento y nombre del archivo. "
    "Use este registro para controlar renovaciones y vencimientos. Es un archivo CSV que se abre con Excel.")
v.T(["fecha_emision", "cliente", "entidad", "id_equipo", "vence", "archivo"], [["2026-12-02", "GAM de Ejemplo", "GAM de Ejemplo", "C801-ED3A-AB9E-84D6", "2027-12-31", "licencia_GAM_de_Ejemplo_20261202.jbkey"]], [2, 2.4, 2.4, 3, 2, 4.2], 8)
v.H("7. Verificar una llave")
v.P("python tools/emisor_licencias.py verificar --clave JB1-... --maquina A433-6A35-77D0-80B4", bold=True)
v.P("Muestra si la llave es auténtica, para qué equipo es y su vigencia. Sin --maquina la compara con el ID del equipo donde se ejecuta.")
v.H("8. Renovaciones, cambios de equipo y casos especiales")
v.T(["Caso", "Procedimiento"], [
    ["Renovación", "Emita una llave nueva con el mismo ID de equipo y nuevo vencimiento. El cliente la activa con «Licencia…»; no reinstala."],
    ["Cambio de computadora", "Solicite el ID del equipo nuevo y emita una llave para ese ID. La anterior deja de servir en el equipo viejo solo al vencer (no hay revocación en línea)."],
    ["Reinstalación de Windows", "El ID puede cambiar: pida el ID mostrado por la aplicación y emita una llave nueva si es distinto."],
    ["Demostración", "Use la prueba de 15 días integrada o emita una licencia corta (30 días) para el equipo del interesado."],
    ["Muchas computadoras", "Una licencia por equipo. Lleve el registro CSV para el seguimiento."]], [4, 12])
v.H("9. Si la llave privada se compromete")
v.N(["Genere un par nuevo:  python tools/emisor_licencias.py init --dir llaves_privadas",
     "Copie el PUBLIC_KEY_B64 mostrado en app/licencia.py y publique una nueva versión del instalador.",
     "Reemita las licencias de sus clientes con la llave nueva. Las firmadas con la anterior dejan de ser válidas en la nueva versión."])
v.H("10. Procedimiento de entrega al cliente")
v.T(["#", "Paso", "Hecho"], [["1", "El cliente instala la aplicación y le envía el ID de equipo (ventana de activación → Copiar).", "☐"], ["2", "Verifique que el ID tenga el formato XXXX-XXXX-XXXX-XXXX.", "☐"],
                                 ["3", "Emita la licencia con el vencimiento acordado y compruebe que quedó en licencias_emitidas.csv.", "☐"], ["4", "Envíe el archivo .jbkey (preferible) o el texto de la llave completo.", "☐"],
                                 ["5", "Indique al cliente el procedimiento del Manual de activación (pegar → Activar).", "☐"], ["6", "Confirme que ve «Licenciada a … · vence el …».", "☐"]], [0.8, 13.2, 1.2])
v.P("Modelo de mensaje al cliente:", bold=True)
v.BOX("Texto sugerido:", "Adjunto su licencia de JB Reportes SIGEP (archivo .jbkey) para el equipo con ID XXXX-XXXX-XXXX-XXXX, válida hasta AAAA-MM-DD. Para activarla: abra la aplicación, pulse «Licencia…», "
      "«Cargar archivo .jbkey…», seleccione el archivo y pulse «Activar». Debe ver el mensaje «Licenciada a … · vence el …».", "E8F1FF")
v.H("11. Alcance y límites")
v.B(["El licenciamiento es un control de uso razonable SIN conexión; no impide que alguien con conocimientos técnicos modifique el programa.",
     "No existe revocación en línea: para limitar el uso se emplean vencimientos periódicos. Si necesita revocación inmediata, límites por usuario o contadores de uso, se requiere un servidor de licencias.",
     "El período de prueba (15 días) se registra con un sello atado al equipo y se detecta el retroceso del reloj; no es infalible."])
v.guardar("Manual_Emision_Licencias_JB")
