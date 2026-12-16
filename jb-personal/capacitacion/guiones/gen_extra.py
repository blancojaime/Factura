"""Pasos adicionales (buenas prácticas, advertencias, ejemplos) para completar 3-5 min por video.
Se ejecuta DESPUÉS de gen_A..gen_F. Inserta los pasos antes del último paso (cierre)."""
import json, pathlib
D = pathlib.Path(__file__).parent
def E(t, ms=2500): return {"texto": t, "acciones": [{"esperar": ms}]}
EXTRA = {
3: [E("Un consejo importante: los horarios determinan cuándo se considera un atraso y cuándo una falta. Si el horario configurado no coincide con el real de su entidad, todos los cálculos de asistencia saldrán distintos de lo esperado. Por eso conviene revisarlo con cuidado antes de importar la primera marcación."),
    E("También puede crear turnos especiales, por ejemplo para personal de guardia, serenos o choferes, con horas de entrada y salida diferentes, y asignarlos a las personas que los necesitan. Así, la misma planilla respeta cada realidad."),
    E("Todos los cambios en la configuración quedan registrados en la bitácora de auditoría, con el nombre de quien los hizo. Si algo cambia a mitad del mes, conviene anotar la fecha, para saber desde cuándo rige.")],
4: [E("Recuerde que si falta un feriado, el sistema contará ese día como laboral, y a quien no asista le registrará una falta injustificada. Por eso, al comenzar cada gestión, cargue todos los feriados nacionales, departamentales y municipales."),
    E("Los feriados que se declaran de forma extraordinaria durante el año, por decreto o por resolución, también deben cargarse apenas se conozcan. Si ya había procesado el periodo, deberá volver a procesarlo para que la planilla los considere."),
    E("En cuanto a las unidades, mantenga actualizada la estructura organizacional. Cuando alguien cambia de unidad, edite su ficha, y los reportes por unidad mostrarán la información correcta desde ese momento.")],
6: [E("Antes de importar, descargue siempre la plantilla oficial desde la pantalla de Personal. Así se asegura de que las columnas tengan los nombres correctos y estén en el orden que el sistema espera."),
    E("Si una fila tiene un problema, por ejemplo una cédula repetida o una fecha mal escrita, el sistema no la rechaza en silencio: le muestra un informe con el número de fila y el motivo, para que lo corrija en el archivo y lo vuelva a importar."),
    E("Las personas que ya existen se actualizan y las nuevas se crean, de modo que puede volver a importar el mismo archivo sin duplicar a nadie. Revise siempre el resultado en la lista de Personal.")],
8: [E("Para cada día, el sistema compara las marcaciones del reloj con el horario de la persona y determina si hay atraso, falta, salida anticipada o jornada completa. Los permisos aprobados y los feriados se descuentan automáticamente."),
    E("Si una persona olvidó marcar pero sí trabajó, no se modifica la marcación: se registra un permiso o una justificación con su respaldo, de modo que la corrección queda documentada y transparente."),
    E("Haga esta revisión varias veces al mes, no solo al final. Es mucho más fácil aclarar un atraso de hace tres días que uno de hace tres semanas, y evita sorpresas al procesar el periodo.")],
9: [E("Tenga presente que no todos los permisos tienen el mismo efecto. Algunos, como la licencia médica con respaldo, no generan descuento. Otros, como los permisos particulares sin goce de haber, sí se descuentan en la planilla, y el sistema lo hace automáticamente."),
    E("Los permisos por horas se descuentan proporcionalmente. El sistema convierte las horas en la fracción de día correspondiente, y aplica el descuento según el haber de la persona."),
    E("Guarde la boleta firmada en el archivo de la persona. Es el respaldo ante cualquier revisión posterior, y evita discusiones sobre si el permiso fue o no autorizado.")],
10: [E("Esta regla existe porque el consultor en línea no está sujeto a horario ni a marcación diaria. Lo que se controla es el cumplimiento de su producto, y el sistema solo necesita saber qué día del mes se considera justificado."),
     E("Si el consultor no tiene registrado su día justificado, el sistema no le descuenta nada, pero el reporte lo mostrará como pendiente. Conviene registrarlo siempre, para que la planilla y el informe estén completos."),
     E("Recuerde que el cálculo de su honorario usa meses comerciales de treinta días. Revise el resultado en la liquidación antes de cerrar el periodo.")],
11: [E("Las multas y los descuentos requieren siempre un respaldo documental: un memorándum, una resolución o un informe. Por eso el sistema pide una referencia, por ejemplo el cite del memorándum que sustenta la sanción."),
     E("Una vez registrada, la multa se descuenta en todas las planillas e informes que correspondan, sin que usted tenga que repetirla. Si se registró por error, se anula con un motivo, y el descuento desaparece al volver a procesar el periodo."),
     E("Verifique siempre el monto en la liquidación individual, en la columna Multas, antes de cerrar el periodo. Una vez cerrado, ya no se puede modificar sin la autorización del Administrador.")],
12: [E("Antes de cerrar, haga una lista de verificación: que estén importadas todas las marcaciones, que todos los permisos estén registrados, que las multas estén cargadas y que no queden faltas sin explicar. Si todo está correcto, cierre el periodo."),
     E("Cerrar el periodo protege los datos: nadie puede cambiar asistencia, permisos ni multas de ese mes sin que el Administrador lo reabra, dejando constancia del motivo. Esto garantiza que las planillas ya presentadas no cambien."),
     E("Si necesita corregir algo después de cerrado, pida la reapertura al Administrador, haga el cambio, vuelva a procesar y cierre otra vez. Todo el proceso queda registrado en la auditoría.")],
13: [E("Todos los reportes se descargan en PDF y en Excel. El PDF sirve para imprimir y firmar. El Excel sirve cuando necesita analizar los datos, filtrarlos o combinarlos con otras planillas."),
     E("Antes de enviar una planilla, verifique que el periodo esté procesado. Si cambió algo después de procesar, los reportes mostrarán los datos viejos hasta que vuelva a procesar. Un buen hábito es procesar y luego descargar, siempre en ese orden."),
     E("El reporte consolidado para la Unidad de Auditoría Interna y para Contraloría reúne las observaciones de asistencia de todo el personal en un solo documento, con las mismas columnas que normalmente se solicitan.")],
14: [E("El informe en Word es editable: puede ajustar el texto, agregar su firma y el sello, y completar cualquier observación particular de su entidad antes de remitirlo a la autoridad."),
     E("Las planillas de nuevo personal y de desvinculados son especialmente útiles, porque toman automáticamente las fechas de ingreso y de retiro de cada ficha. Por eso es importante mantener esas fechas al día."),
     E("Conserve en el archivo una copia de cada informe enviado, junto con el cite que le corresponde. Es la forma más simple de demostrar que se cumplió con los plazos de presentación.")],
15: [E("Una buena práctica: use siempre las plantillas, y revise el texto antes de emitir. Un memorándum de designación, por ejemplo, debe mencionar correctamente el cargo, la unidad y la fecha de inicio. Un error en estos datos genera trámites de corrección."),
     E("Recuerde que el número de cite es correlativo y único. Por eso el sistema no permite editar ni borrar un documento emitido. Si hay un error, se anula con su motivo y se emite uno nuevo con el siguiente número.")],
16: [E("Los instructivos son útiles para comunicar disposiciones que afectan a todo el personal: horarios, uso del reloj biométrico, plazos para entregar documentos, o cambios en los procedimientos. Redáctelos de forma clara y breve."),
     E("Un instructivo en borrador puede editarse tantas veces como sea necesario. Una vez emitido, su contenido queda fijo, y cualquier cambio requiere anularlo y emitir uno nuevo. Revíselo bien antes de emitir."),
     E("Guarde el PDF del instructivo emitido junto con la lista de notificación firmada. Juntos forman el respaldo completo ante cualquier consulta o auditoría posterior.")],
17: [E("Si el contrato corresponde a una persona que aún no está registrada, puede crearla aquí mismo, y el sistema la agrega a la lista de Personal con los datos del contrato. Así evita registrar la misma información dos veces."),
     E("La modalidad determina el modelo de Word que se utiliza: el del consultor en línea, que tiene veinticuatro cláusulas, o el del personal eventual. Elegir bien la modalidad desde el inicio evita tener que rehacer el documento."),
     E("Revise siempre el monto total y la fecha de fin antes de emitir. Una vez emitido el contrato, esos datos solo se modifican mediante un contrato modificatorio.")],
18: [E("Cada modificatorio debe firmarse antes de que venza el contrato anterior. Si el plazo se vence sin que el modificatorio esté firmado, el contrato queda concluido y la persona no puede seguir prestando servicios."),
     E("El sistema también calcula la fecha final acumulada y el monto total acumulado, teniendo en cuenta el contrato principal y las modificaciones. Esto le ahorra cálculos manuales que suelen generar errores."),
     E("Si se cancela una adenda emitida por error, el sistema la marca como anulada, y vuelve a estar disponible ese número de modificación, siempre respetando el máximo de dos.")],
19: [E("Si su entidad usa un modelo propio, pídale a la Unidad Jurídica que lo prepare en Word, con las marcas del sistema. Una vez cargado, puede elegir cuál usar en cada contrato nuevo, desde la lista de modelos."),
     E("El sistema guarda una copia del modelo con el que se emitió cada contrato. Así, aunque después cambie el modelo, el documento anterior siempre se puede regenerar tal como se firmó."),
     E("Tenga en cuenta que el sistema ya incluye los modelos base de la entidad. No es necesario crear nada para empezar a trabajar: solo ajuste los textos si la Unidad Jurídica lo indica.")],
20: [E("El archivo del personal es la base para responder a cualquier requerimiento de auditoría, porque demuestra que cada persona cumple con todos los requisitos de su modalidad. Manténgalo al día desde el primer día de trabajo."),
     E("Se recomienda escanear los documentos en buena calidad, con un tamaño razonable. El sistema acepta archivos PDF e imágenes, y conserva los originales sin modificarlos."),
     E("Cada vez que se carga, se marca o se cambia un documento, queda registrado en la auditoría, con el usuario y la fecha. Esto da confianza sobre la integridad del archivo.")],
21: [E("El avance del archivo se calcula sobre los documentos que sí aplican a cada persona. Por eso es importante marcar como no aplica lo que no corresponde, para no ver avances falsamente bajos."),
     E("Puede imprimir el reporte por persona y entregarlo en el acto de revisión del archivo, o enviar el informe institucional a la máxima autoridad ejecutiva, para que conozca el estado real de los expedientes."),
     E("Cuando la normativa cambie y se exijan nuevos requisitos, agréguelos en la lista de documentos requeridos. A partir de ese momento, todas las fichas mostrarán el nuevo requisito como pendiente.")],
22: [E("Practique al menos una vez la verificación de un respaldo, en un momento tranquilo y no en una emergencia. Así comprobará que su contraseña y su archivo funcionan, y sabrá cómo proceder cuando realmente lo necesite."),
     E("Defina un responsable y una frecuencia. Por ejemplo, el Administrador hace un respaldo cada viernes y otro al cerrar cada periodo, y entrega una copia a la unidad de sistemas.")],
23: [E("Cuando haga una auditoría interna, puede descargar la bitácora completa en Excel, desde la misma pantalla, para filtrarla por usuario, por fecha o por tipo de acción."),
     E("La bitácora también ayuda a capacitar: si un usuario cometió un error, puede ver exactamente qué pasos siguió, y corregir el procedimiento en lugar de buscar culpables.")],
24: [E("Si olvidó su contraseña, solo el Administrador puede restablecerla desde la opción Usuarios. Por seguridad, el sistema no envía contraseñas por correo ni las muestra a nadie."),
     E("Finalmente, recuerde revisar el manual de usuario, que se incluye con el programa, y está disponible en el menú Inicio, dentro de la carpeta JB-Personal. Contiene la explicación detallada de cada pantalla.")],
}
for n, extras in EXTRA.items():
    f = next(D.glob(f"{n:02d}_*.json"))
    g = json.loads(f.read_text(encoding="utf-8"))
    g["pasos"][-1:-1] = extras
    f.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

MAS = {
10: [E("Un ejemplo práctico: si el consultor firmó su contrato el uno de diciembre, y su día justificado es el quince, registre esa fecha en su ficha. En la planilla de ese mes, el sistema mostrará el día como justificado y no lo considerará falta. Revise este dato cada mes, junto con el informe de cumplimiento."),
      E("Si la persona consultora trabaja en varias entidades, o tiene su propio calendario, coordine con ella la fecha, y deje el respaldo en su archivo. De esta forma, ante cualquier observación, usted puede demostrar cuándo y por qué se aplicó la regla.")],
11: [E("Distinga bien entre una multa y un descuento por asistencia. Los atrasos y las faltas se calculan solos, a partir de las marcaciones. La multa, en cambio, es un monto que usted registra manualmente, por una sanción o una obligación específica, y siempre necesita su respaldo documental."),
      E("Tome como ejemplo una multa de ciento cincuenta bolivianos, registrada en noviembre con la referencia del memorándum. Al procesar el periodo, el monto aparece en la columna Multas, y se resta del líquido pagable de esa persona en la planilla, en el informe y en el consolidado.")],
16: [E("Un ejemplo: ante el inicio de la gestión, la entidad emite un instructivo sobre el uso del reloj biométrico. Usted lo crea para todo el personal, lo emite, imprime el PDF y la tabla de notificación, y recoge las firmas. Cada firma se marca en el sistema, y el control queda al día."),
      E("Si el instructivo debe llegar solo a algunas unidades o cargos, no marque la casilla Todos. Elija únicamente a los destinatarios, y el sistema generará una lista más corta, evitando notificar a quien no corresponde.")],
18: [E("Un ejemplo: un consultor inicia el uno de enero con un contrato de tres meses. Antes del treinta y uno de marzo se firma el primer modificatorio por tres meses más. Si luego se necesita otra ampliación, se firma el segundo. A partir de allí, ya no se puede ampliar, y toca una nueva contratación."),
      E("Use la pestaña Vencimientos como una agenda de trabajo. Cada lunes, revise quién vence en las próximas semanas, y adelante los trámites con la Unidad Jurídica, de modo que el nuevo documento esté firmado a tiempo.")],
19: [E("Un ejemplo: la convocatoria, el número de proceso, la fecha de adjudicación y el lugar de suscripción suelen repetirse en varios contratos. Si ya los tiene, cópielos a cada nuevo contrato, y el documento Word saldrá con esos datos listos."),
      E("Un consejo final: descargue el Word generado y revíselo con calma, de principio a fin, antes de imprimirlo. Si encuentra una marca sin completar, vuelva al sistema, edite el borrador, y genere el documento nuevamente, sin escribir nada a mano en el Word."),
      E("Esta forma de trabajo reduce los errores de transcripción, y asegura que todos los contratos de su entidad tengan el mismo formato y los mismos datos que usted registró en el sistema.")],
23: [E("Un ejemplo: si en la planilla de un mes aparece una multa que nadie recuerda haber registrado, busque en la bitácora la acción de creación de multa. Verá quién la registró, a qué hora, y con qué referencia. Con esa información, se resuelve la duda en minutos."),
      E("Y si necesita demostrar a un auditor que un periodo no se modificó después de cerrado, la bitácora, junto con la verificación de la cadena, es la evidencia más sólida que el sistema le puede ofrecer.")],
}
for n, extras in MAS.items():
    f = next(D.glob(f"{n:02d}_*.json"))
    g = json.loads(f.read_text(encoding="utf-8"))
    g["pasos"][-1:-1] = extras
    f.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
