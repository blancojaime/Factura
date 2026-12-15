import json, pathlib
D = pathlib.Path(__file__).parent
def guardar(g):
    (D / f"{g['id']:02d}_{g['slug']}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

guardar({"id": 22, "slug": "respaldos", "modulo": "F", "titulo": "Respaldos y restauración", "siguiente": "Auditoría y bitácora", "pasos": [
 {"texto": "La información de personal y de asistencia es valiosa. En este video aprenderá a proteger sus datos con copias de seguridad, y a verificarlas.",
  "acciones": [{"ir": "Respaldos"}]},
 {"texto": "Entre a la opción Respaldos, que solo ve el Administrador. La primera tarjeta crea una copia de seguridad cifrada de toda la base de datos. El cifrado usa una contraseña que usted elige, y sin ella el respaldo no se puede abrir.",
  "acciones": [{"resaltar": ".card >> nth=0"}, {"esperar": 2500}]},
 {"texto": "Escriba una contraseña de al menos ocho caracteres y anótela en un lugar seguro, separado de la computadora. Esto es muy importante: si la pierde, nadie podrá recuperar el respaldo.",
  "acciones": [{"quitar": 0}, {"llenar": ["input[type=password]", "RespaldoSeguro#26"]}, {"esperar": 800}]},
 {"texto": "En Destino puede indicar una carpeta o una memoria USB, por ejemplo la unidad E, para que además de guardarse en la computadora, se copie allí. Es la mejor práctica: nunca deje los respaldos solo en el mismo equipo.",
  "acciones": [{"llenar": ["input[placeholder^=\"Opcional\"]", ""]}, {"esperar": 1500}]},
 {"texto": "Pulse Crear respaldo. En pocos segundos el respaldo queda registrado en la lista, con su fecha, el nombre del archivo, el tamaño, el usuario y una huella de verificación, llamada SHA-256.",
  "acciones": [{"click": "button:text-is(\"Crear respaldo\")"}, {"esperar": 3500}]},
 {"texto": "La huella SHA-256 sirve para comprobar que el archivo no se dañó ni fue modificado. Puede descargar el respaldo con el botón Descargar, y guardar el archivo y su huella en una memoria USB o en un disco externo.",
  "acciones": [{"resaltar": "table"}, {"esperar": 3000}]},
 {"texto": "La segunda tarjeta sirve para verificar y restaurar. Elija el archivo de respaldo, escriba su huella y la contraseña, y pulse Verificar integridad para comprobar que está sano, sin tocar los datos actuales.",
  "acciones": [{"quitar": 0}, {"resaltar": ".card >> nth=1"}, {"esperar": 3000}]},
 {"texto": "El botón Restaurar reemplaza todos los datos actuales por los del respaldo. Antes de hacerlo el sistema guarda una copia de lo que había, por seguridad. Úselo solo ante una pérdida de datos o un problema grave, y con la guía del administrador del sistema.",
  "acciones": [{"resaltar": "button:text-is(\"Restaurar\")"}, {"esperar": 3000}]},
 {"texto": "Recomendaciones: haga un respaldo al cerrar cada periodo, antes de actualizar el programa y antes de importaciones grandes. Y guarde copias fuera de la computadora. Gracias por su atención.",
  "acciones": [{"quitar": 0}]},
]})

guardar({"id": 23, "slug": "auditoria", "modulo": "F", "titulo": "Auditoría y bitácora del sistema", "siguiente": "Problemas frecuentes y cómo pedir ayuda", "pasos": [
 {"texto": "Todo lo que se hace en JB-Personal queda registrado. En este video veremos la bitácora de auditoría, que muestra quién hizo qué y cuándo.",
  "acciones": [{"ir": "Auditoría"}]},
 {"texto": "Entre a Auditoría. La tabla muestra, de la acción más reciente a la más antigua, el número de registro, la fecha y hora, el usuario, la acción, el elemento afectado y un detalle.",
  "acciones": [{"resaltar": "table"}, {"esperar": 3000}]},
 {"texto": "Aquí aparecen, por ejemplo, el ingreso de usuarios, la creación de personal, la importación de marcaciones, el procesamiento y el cierre de periodos, los permisos, las multas, la emisión de contratos y la descarga de reportes.",
  "acciones": [{"bajar": 400}, {"esperar": 2500}]},
 {"texto": "Cada registro lleva una huella digital que depende de los registros anteriores. Esto forma una cadena: si alguien intentara modificar o borrar un registro antiguo, la cadena se rompería y el sistema lo detectaría.",
  "acciones": [{"bajar": -800}, {"esperar": 2000}]},
 {"texto": "Para comprobarlo, pulse Verificar integridad de la cadena. El sistema recorre todos los registros y confirma que ninguno fue alterado. Si todo está bien, muestra el mensaje Cadena íntegra, con la cantidad de registros revisados.",
  "acciones": [{"click": "button:text-is(\"Verificar integridad de la cadena\")"}, {"esperar": 2500}]},
 {"texto": "La bitácora es de solo lectura: nadie, ni siquiera el Administrador, puede editarla o borrarla desde el sistema. Por eso es una evidencia confiable ante una auditoría interna o externa.",
  "acciones": [{"esperar": 2500}]},
 {"texto": "Úsela también para aclarar dudas del día a día. Si alguien pregunta quién cambió el haber de una persona o quién anuló un permiso, la respuesta está en esta pantalla. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"esperar": 1500}]},
]})

guardar({"id": 24, "slug": "problemas_frecuentes", "modulo": "F", "titulo": "Problemas frecuentes y cómo pedir ayuda", "siguiente": None, "pasos": [
 {"texto": "Para terminar esta capacitación, repasaremos los problemas más frecuentes que tienen los usuarios, y cómo resolverlos o dónde pedir ayuda.",
  "acciones": [{"ir": "Inicio / Planilla"}]},
 {"texto": "Primer problema: el sistema no abre en el navegador. Verifique que la dirección sea la correcta, la que indicó el administrador. Si no abre, en el menú Inicio de Windows, dentro de JB-Personal, hay un acceso llamado Diagnóstico, que revisa el servicio y muestra qué falla.",
  "acciones": [{"esperar": 3000}]},
 {"texto": "Segundo problema: aparecen faltas que no corresponden. Casi siempre se debe a que el código del reloj de la persona, en su ficha, no coincide con el del reloj, o a que falta importar las marcaciones. Revise la pantalla Marcaciones, en la lista de identificadores sin servidor asociado.",
  "acciones": [{"ir": "Marcaciones"}, {"bajar": 500}, {"esperar": 2500}]},
 {"texto": "Tercer problema: no deja registrar un permiso, una multa o una importación. Probablemente el periodo ya está cerrado. Pida al Administrador que lo reabra, si corresponde, indicando el motivo.",
  "acciones": [{"bajar": -800}, {"ir": "Permisos y boletas"}, {"esperar": 2500}]},
 {"texto": "Cuarto problema: un mensaje de error en rojo. Léalo con atención: casi siempre dice exactamente qué dato falta o está mal, por ejemplo una fecha fuera de rango, un código repetido, o un campo obligatorio vacío.",
  "acciones": [{"ir": "Personal"}, {"click": "button:text-is(\"Nuevo servidor\")"}, {"esperar": 800}, {"click": "dialog button:text-is(\"Guardar\")"}, {"esperar": 2000}]},
 {"texto": "Quinto problema: un dato se registró mal. La mayoría de los datos se pueden corregir editando la ficha. Los documentos emitidos, como memorándums y contratos, no se editan: se anulan con un motivo y se emiten de nuevo, porque la numeración no se reutiliza.",
  "acciones": [{"click": "dialog button:text-is(\"Cerrar\")"}, {"ir": "Memorándums"}, {"esperar": 2500}]},
 {"texto": "Antes de cualquier actualización del programa o cambio grande, haga siempre un respaldo, como vimos en el video de respaldos. Sus datos nunca se pierden al actualizar, pero un respaldo le da tranquilidad.",
  "acciones": [{"ir": "Respaldos"}, {"esperar": 2500}]},
 {"texto": "Si el problema persiste, anote qué estaba haciendo, qué mensaje apareció y la hora, y comuníquese con el administrador del sistema o con su proveedor. La bitácora de auditoría ayuda a reconstruir lo ocurrido.",
  "acciones": [{"ir": "Auditoría"}, {"esperar": 2500}]},
 {"texto": "Con esto concluye la capacitación de JB-Personal. Recuerde que puede volver a ver cualquier video las veces que necesite, y que el manual de usuario tiene el detalle de cada pantalla. Gracias por su atención, y mucho éxito en su trabajo con el sistema.",
  "acciones": [{"ir": "Inicio / Planilla"}]},
]})
