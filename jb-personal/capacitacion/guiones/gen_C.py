import json, pathlib
D = pathlib.Path(__file__).parent
def guardar(g):
    (D / f"{g['id']:02d}_{g['slug']}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
DAT = str(D.parent / "datos" / "marcas_demo_nov2026.dat")

guardar({"id": 7, "slug": "importar_marcaciones", "modulo": "C", "demo_minimo": True, "titulo": "Importar marcaciones del reloj biométrico", "siguiente": "Asistencia diaria: faltas y atrasos", "pasos": [
 {"texto": "En este video aprenderá a traer al sistema las marcaciones que registra el reloj biométrico durante el mes. Es el primer paso del ciclo mensual de asistencia.",
  "acciones": [{"ir": "Marcaciones"}]},
 {"texto": "Primero, descargue el archivo desde el reloj. Casi todos los relojes permiten exportar las marcaciones a una memoria USB, en un archivo con extensión punto dat, punto txt, punto csv o Excel. El sistema entiende los formatos de las marcas más comunes.",
  "acciones": [{"resaltar": "input[type=file]"}, {"esperar": 1500}]},
 {"texto": "En la pantalla Marcaciones, elija el archivo del reloj con el selector de archivo. Aquí usaremos un archivo de demostración con las marcaciones de noviembre.",
  "acciones": [{"quitar": 0}, {"archivo": ["input[type=file]", DAT]}, {"esperar": 1200}]},
 {"texto": "Deje el perfil en Automático: el sistema detecta solo la estructura del archivo. Revise el formato de fecha. En Bolivia lo normal es día, mes y año, pero este archivo trae la fecha como año, mes y día, así que elegimos esa opción.",
  "acciones": [{"elegir": ["select >> nth=1", "ymd"]}, {"esperar": 1200}]},
 {"texto": "Pulse Importar. El sistema lee cada línea, descarta las repetidas y guarda las marcas nuevas, tal como las entregó el reloj. Las marcas no se pueden editar después, y eso es una garantía de transparencia para el control de asistencia.",
  "acciones": [{"click": "button:text-is(\"Importar\")"}, {"esperar": 2500}]},
 {"texto": "El resultado indica cuántas marcas se leyeron, cuántas son nuevas, cuántas ya estaban duplicadas y cuántas se rechazaron, con el motivo. Si importa dos veces el mismo archivo, la segunda vez todas figurarán como duplicadas y no se cuentan de nuevo.",
  "acciones": [{"resaltar": "pre.muted"}, {"esperar": 2000}]},
 {"texto": "Más abajo aparece la lista de identificadores del reloj que no corresponden a ningún servidor registrado. Si ve alguno, significa que esa persona marcó pero no está registrada, o que su código del reloj está mal escrito en su ficha. Corríjalo en Personal.",
  "acciones": [{"quitar": 0}, {"bajar": 500}, {"esperar": 1500}]},
 {"texto": "Finalmente, la tabla Lotes importados guarda la historia de cada importación: el archivo, el formato, el usuario que lo cargó, la fecha y una huella digital que garantiza que el archivo no fue alterado.",
  "acciones": [{"bajar": 500}, {"esperar": 2000}]},
 {"texto": "Si su reloj entrega un formato poco común y el sistema no lo reconoce, pulse Analizar estructura. Una pantalla le muestra las primeras filas del archivo y usted indica qué columna es la cédula, cuál la fecha y cuál la hora. Puede guardar esa configuración como perfil para usarla la próxima vez.",
  "acciones": [{"bajar": -2000}, {"archivo": ["input[type=file]", DAT]}, {"click": "button:text-is(\"Analizar estructura…\")"}, {"esperar": 3000}]},
 {"texto": "Con las marcaciones cargadas, el siguiente paso es procesar el periodo desde la pantalla de Inicio. Allí el sistema cruza las marcaciones con el horario, los permisos y los feriados para calcular faltas y retrasos. Lo veremos en los próximos videos. Gracias por su atención.",
  "acciones": [{"click": "dialog button:text-is(\"Cerrar\")"}, {"esperar": 700}, {"ir": "Inicio / Planilla"}, {"click": "button:text-is(\"Procesar periodo\")"}, {"esperar": 2000}]},
]})

guardar({"id": 8, "slug": "asistencia_diaria", "modulo": "C", "titulo": "Asistencia diaria: revisar faltas y atrasos", "siguiente": "Permisos y boletas", "pasos": [
 {"texto": "En este video aprenderá a revisar la asistencia de cada servidor día por día, después de procesar el periodo.",
  "acciones": [{"ir": "Asistencia diaria"}]},
 {"texto": "Entre a Asistencia diaria. Arriba se elige el mes, el año y el servidor. Para cada día laborable, el sistema muestra la fecha, las marcas del reloj, el estado, los minutos de retraso, si fue falta, si está justificado y las observaciones.",
  "acciones": [{"resaltar": ".card.row"}, {"esperar": 1500}, {"quitar": 0}, {"resaltar": "table"}, {"esperar": 2500}]},
 {"texto": "Los estados más frecuentes son: Presente, cuando marcó entrada y salida correctamente; Retraso, cuando llegó después de la hora más la tolerancia; y Falta, cuando no hay marcas en el día y no existe un permiso aprobado.",
  "acciones": [{"quitar": 0}, {"bajar": 400}, {"esperar": 2500}]},
 {"texto": "Veamos a una persona con novedades. Elijamos a la servidora que tuvo faltas durante el mes. Las filas con falta aparecen marcadas con un color distinto, y la columna Falta indica cuántos días se descuentan.",
  "acciones": [{"bajar": -800}, {"elegir": ["select >> nth=1", "4"]}, {"esperar": 2500}, {"bajar": 400}, {"esperar": 1500}]},
 {"texto": "Si un día figura como falta pero la persona sí asistió, revise dos cosas. Primero, que su código del reloj en la ficha de personal coincida con el del reloj. Segundo, que la marcación haya sido importada en Marcaciones. Las marcas no se editan: si faltó una, se regulariza con un permiso de olvido de marcación.",
  "acciones": [{"bajar": -800}, {"esperar": 2000}]},
 {"texto": "Veamos ahora a una persona con retrasos. El sistema aplica la tolerancia del horario y, superada esta, calcula los minutos de retraso. Esos minutos se acumulan en el mes y se sancionan según la escala configurada.",
  "acciones": [{"elegir": ["select >> nth=1", "2"]}, {"esperar": 2500}, {"bajar": 300}, {"esperar": 1500}]},
 {"texto": "Observe también las observaciones. Cuando el día está cubierto por un permiso, aparece el número de la boleta, y el día figura como justificado y no como falta. Esa es la forma correcta de justificar una ausencia.",
  "acciones": [{"bajar": 700}, {"esperar": 2500}]},
 {"texto": "El resumen del mes de todos los servidores está en la pantalla de Inicio, en la liquidación individual: faltas, minutos de retraso, descuentos y líquido pagable. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"ir": "Inicio / Planilla"}, {"resaltar": "table"}, {"esperar": 1500}]},
]})

guardar({"id": 9, "slug": "permisos_boletas", "modulo": "C", "titulo": "Permisos y boletas en PDF, incluidos permisos por horas", "siguiente": "Consultor en línea: día justificado", "pasos": [
 {"texto": "En este video aprenderá a registrar permisos y licencias, a aprobarlos y a imprimir la boleta de permiso en PDF.",
  "acciones": [{"ir": "Permisos y boletas"}]},
 {"texto": "Entre a Permisos y boletas. La lista muestra las solicitudes del mes elegido: el número de boleta, el servidor, el tipo, las fechas y horas, si es con o sin goce de haberes, quién autoriza y el estado: pendiente, aprobado, rechazado o anulado.",
  "acciones": [{"resaltar": "table"}, {"esperar": 2500}, {"quitar": 0}]},
 {"texto": "Para registrar una solicitud, pulse Nueva solicitud. Elija al servidor y el tipo de permiso. El sistema incluye los tipos más usados: licencia médica, duelo, matrimonio, paternidad, lactancia, cumpleaños, comisión oficial, y permisos particulares con o sin goce de haberes.",
  "acciones": [{"click": "button:text-is(\"Nueva solicitud\")"}, {"esperar": 800}, {"elegir": ["dialog select[name=empleado_id]", "1"]}, {"elegir": ["dialog select[name=tipo_codigo]", "PARTICULAR_CGH"]}]},
 {"texto": "Indique la fecha. Si el permiso es por un día completo, deje las horas vacías. Si es por horas, por ejemplo una salida de dos horas por la tarde, llene la hora desde y la hora hasta, y el sistema descontará solamente esas horas.",
  "acciones": [{"llenar": ["dialog input[name=fecha_desde]", "2026-11-16"]}, {"llenar": ["dialog input[name=hora_desde]", "15:00"]}, {"llenar": ["dialog input[name=hora_hasta]", "17:00"]}]},
 {"texto": "Escriba el motivo y el documento de respaldo, si lo hay. En Autorizado por, anote el nombre del inmediato superior. Para los consultores es obligatorio el fiscal de servicio. Si el permiso ya fue autorizado, marque Aprobar de inmediato.",
  "acciones": [{"llenar": ["dialog input[name=motivo]", "Trámite personal en el Banco Unión"]}, {"llenar": ["dialog input[name=autorizado_por]", "Director Financiero"]}, {"marcar": "dialog input[name=aprobar]"}]},
 {"texto": "Pulse Registrar. El sistema asigna un número de boleta correlativo y recalcula la asistencia del mes: esas dos horas quedan justificadas y no se cuentan como retraso ni como falta.",
  "acciones": [{"click": "dialog button:text-is(\"Registrar\")"}, {"esperar": 2500}]},
 {"texto": "Esta es la boleta de permiso en PDF. Lleva los datos del servidor, el tipo, el periodo, el motivo, las firmas de solicitante y de quien autoriza, y el número correlativo. Puede imprimirla desde el botón Boleta PDF de cada fila.",
  "acciones": [{"visor": "/api/permisos/2/boleta.pdf"}, {"esperar": 2500}]},
 {"texto": "Si la solicitud queda en estado pendiente, use el botón Aprobar cuando el superior la autorice, o Rechazar si no procede. Una solicitud aprobada que ya no corresponde se puede Anular, y la asistencia se vuelve a calcular.",
  "acciones": [{"cerrar_visor": 0}, {"resaltar": "table"}, {"esperar": 2500}]},
 {"texto": "Recuerde que no se pueden registrar permisos en un periodo ya cerrado. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"quitar": 0}]},
]})

guardar({"id": 10, "slug": "consultor_justificado", "modulo": "C", "titulo": "Consultor en línea: día justificado y reglas propias", "siguiente": "Multas y descuentos", "pasos": [
 {"texto": "Los consultores individuales de línea no tienen las mismas reglas que el personal de planta. En este video veremos qué cambia y cómo se registra su día justificado.",
  "acciones": [{"ir": "Configuración"}]},
 {"texto": "Los consultores no tienen vacaciones ni licencias de la ley general del trabajo. Su contrato de consultoría les permite un día hábil justificado por mes, con autorización de su fiscal de servicio, sin descuento. Ese tope se configura aquí, en Días justificados libres por mes.",
  "acciones": [{"resaltar": "input[name=max_justificados_consultor]"}, {"esperar": 2500}]},
 {"texto": "Además, la falta injustificada de un consultor se descuenta una vez, y no dos como en el personal de planta. Ese factor también se configura en esta pantalla, junto al factor de planta y eventual.",
  "acciones": [{"quitar": 0}, {"resaltar": "input[name=factor_falta_consultor]"}, {"esperar": 2500}]},
 {"texto": "Veamos cómo se registra el día justificado. Vaya a Permisos y boletas y pulse Nueva solicitud. Elija al consultor y, como tipo, un permiso particular con goce de haberes.",
  "acciones": [{"quitar": 0}, {"ir": "Permisos y boletas"}, {"click": "button:text-is(\"Nueva solicitud\")"}, {"esperar": 800}, {"elegir": ["dialog select[name=empleado_id]", "3"]}, {"elegir": ["dialog select[name=tipo_codigo]", "PARTICULAR_CGH"]}]},
 {"texto": "Escriba la fecha y el motivo. En el campo Autorizado por, el nombre del fiscal de servicio es obligatorio para los consultores. Sin esa autorización, el sistema no permite registrar la solicitud.",
  "acciones": [{"llenar": ["dialog input[name=fecha_desde]", "2026-11-09"]}, {"llenar": ["dialog input[name=motivo]", "Día justificado del mes"]}, {"llenar": ["dialog input[name=autorizado_por]", "Fiscal de servicio del contrato"]}, {"marcar": "dialog input[name=aprobar]"}]},
 {"texto": "Pulse Registrar. El día queda justificado sin descuento. Si el consultor solicita un segundo día en el mismo mes, el sistema lo avisa, porque el contrato solo contempla uno, y el exceso se descuenta.",
  "acciones": [{"click": "dialog button:text-is(\"Registrar\")"}, {"esperar": 2500}]},
 {"texto": "Revise el resultado en Asistencia diaria, eligiendo al consultor. El día aparece como justificado, con el número de boleta en observaciones. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"ir": "Asistencia diaria"}, {"elegir": ["select >> nth=1", "3"]}, {"esperar": 2500}, {"bajar": 300}, {"esperar": 1500}]},
]})

guardar({"id": 11, "slug": "multas_descuentos", "modulo": "C", "titulo": "Multas y descuentos adicionales", "siguiente": "Procesar y cerrar el periodo", "pasos": [
 {"texto": "Además de los descuentos por faltas y retrasos, que el sistema calcula solo, a veces hay que aplicar una multa o un descuento adicional por una resolución o un memorándum. En este video aprenderá a registrarlos.",
  "acciones": [{"ir": "Multas y descuentos"}]},
 {"texto": "Entre a Multas y descuentos. Arriba se elige el periodo. El formulario registra la multa o descuento en el mes elegido, y abajo la tabla lista lo ya registrado, con el monto y el estado.",
  "acciones": [{"resaltar": "form.card"}, {"esperar": 2000}, {"quitar": 0}, {"resaltar": "table"}, {"esperar": 1500}]},
 {"texto": "Para registrar una nueva, elija al servidor y el tipo: Multa, o Descuento adicional. Escriba el monto en bolivianos y el concepto, de forma clara, por ejemplo, el motivo de la sanción.",
  "acciones": [{"quitar": 0}, {"elegir": ["form.card select[name=empleado_id]", "4"]}, {"elegir": ["form.card select[name=tipo]", "MULTA"]}, {"llenar": ["form.card input[name=monto]", "100"]}, {"llenar": ["form.card input[name=concepto]", "Incumplimiento de horario según resolución"]}]},
 {"texto": "En el campo de referencia anote el memorándum o la resolución que respalda la multa. Es importante para la auditoría: toda multa debe tener un documento de respaldo.",
  "acciones": [{"llenar": ["form.card input[name=referencia]", "RA-045/2026"]}]},
 {"texto": "Pulse Registrar. El sistema aplica el monto a la planilla del mes y recalcula todo automáticamente. Ya no hace falta volver a procesar el periodo.",
  "acciones": [{"click": "form.card button:text-is(\"Registrar\")"}, {"esperar": 2500}]},
 {"texto": "La multa aparece en la tabla. Si se registró por error, use el botón Anular: la planilla se recalcula sin esa multa, y el registro anulado queda como evidencia en la auditoría.",
  "acciones": [{"resaltar": "table"}, {"esperar": 2500}]},
 {"texto": "Observe el efecto en la pantalla de Inicio: la columna Multas muestra el nuevo monto, y el líquido pagable se reduce. El sistema no permite que un descuento deje el líquido en negativo.",
  "acciones": [{"quitar": 0}, {"ir": "Inicio / Planilla"}, {"resaltar": "table"}, {"esperar": 2500}]},
 {"texto": "Las multas y descuentos aparecen también en las planillas, en el informe y en el consolidado de auditoría. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"quitar": 0}]},
]})
