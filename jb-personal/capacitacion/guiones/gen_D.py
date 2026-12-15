import json, pathlib
D = pathlib.Path(__file__).parent
def guardar(g):
    (D / f"{g['id']:02d}_{g['slug']}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
R = "/api/reportes/2026/11/"

guardar({"id": 12, "slug": "procesar_cerrar", "modulo": "D", "demo_minimo": False, "titulo": "Procesar y cerrar el periodo", "siguiente": "Reportes de planillas y consolidado para auditoría", "pasos": [
 {"texto": "Ya tenemos el personal, las marcaciones, los permisos y las multas. En este video aprenderá a procesar el periodo, para calcular la planilla, y a cerrarlo cuando todo está correcto.",
  "acciones": [{"ir": "Inicio / Planilla"}]},
 {"texto": "La pantalla de Inicio trabaja con un mes y un año. Elija el periodo con los selectores de arriba. Al lado aparece su estado: sin procesar, procesado o cerrado.",
  "acciones": [{"resaltar": ".card.row"}, {"esperar": 2000}]},
 {"texto": "Pulse Procesar periodo. El sistema cruza las marcaciones con el horario, los permisos aprobados, los feriados y las fechas de ingreso y baja de cada servidor, y calcula faltas, retrasos, descuentos, aportes y el líquido pagable.",
  "acciones": [{"quitar": 0}, {"click": "button:text-is(\"Procesar periodo\")"}, {"esperar": 2500}]},
 {"texto": "Los indicadores de arriba resumen el mes: cantidad de personal, días de falta, minutos de retraso, total ganado, descuentos por asistencia, multas y líquido pagable total.",
  "acciones": [{"resaltar": ".kpis"}, {"esperar": 2500}]},
 {"texto": "Y la liquidación individual detalla a cada servidor. Revise especialmente las columnas de faltas, minutos de retraso y descuentos. Si algo no coincide con lo esperado, corrija el origen: un permiso faltante, una multa mal registrada, o una marcación sin importar, y vuelva a procesar. Se puede reprocesar cuantas veces sea necesario mientras el periodo esté abierto.",
  "acciones": [{"quitar": 0}, {"resaltar": "table"}, {"esperar": 3500}]},
 {"texto": "Observe la columna Sanción u observaciones. Allí el sistema explica el cálculo: por ejemplo, cuando el descuento por asistencia fue limitado al total ganado, o cuando se aplicó una escala por minutos de retraso.",
  "acciones": [{"bajar": 300}, {"esperar": 2500}]},
 {"texto": "Cuando la planilla esté revisada y aprobada, pulse Cerrar periodo. El sistema le pide confirmación porque el cierre congela los resultados: se bloquean las importaciones, los permisos, las multas y el reproceso de ese mes.",
  "acciones": [{"bajar": -600}, {"click": "button:text-is(\"Cerrar periodo\")"}, {"esperar": 2500}]},
 {"texto": "Con el periodo cerrado, los reportes ya no se recalculan: usan los valores congelados. Si después de cerrar se descubre un error, solo el Administrador puede reabrir el periodo, indicando un motivo, que queda registrado en la auditoría.",
  "acciones": [{"resaltar": ".card.row"}, {"esperar": 2500}]},
 {"texto": "Recuerde el orden: importar marcaciones, registrar permisos y multas, procesar, revisar, y recién cerrar. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"quitar": 0}]},
]})

guardar({"id": 13, "slug": "reportes_planillas", "modulo": "D", "titulo": "Reportes de planillas y consolidado para la UAI y la CGE", "siguiente": "Informe en Word y planillas especiales", "pasos": [
 {"texto": "El sistema genera todos los reportes del mes con un clic. En este video veremos la planilla de sueldos y salarios, el reporte de asistencia y el consolidado para la Unidad de Auditoría Interna y la Contraloría.",
  "acciones": [{"ir": "Reportes"}]},
 {"texto": "Entre a Reportes y elija el mes y el año. Mientras el periodo esté abierto, los reportes se recalculan al descargarse, así que siempre reflejan los últimos cambios. Un periodo cerrado usa los valores congelados.",
  "acciones": [{"resaltar": ".card >> nth=0"}, {"esperar": 2500}]},
 {"texto": "El reporte cuatro es la Planilla de sueldos y salarios, en Excel. Está dividida por modalidad: personal permanente, eventual y consultores. Muestra el haber, los descuentos por asistencia, las multas, los aportes y el líquido pagable de cada servidor.",
  "acciones": [{"quitar": 0}, {"resaltar": ".card:has(b:text-matches(\"^4\\\\.\"))"}, {"esperar": 2500}, {"quitar": 0}, {"visor": R + "planilla.xlsx"}, {"esperar": 3500}, {"cerrar_visor": 0}]},
 {"texto": "El reporte cinco es el detalle de asistencia, faltas y retrasos, también en Excel. Incluye el resumen institucional, el detalle día por día de cada servidor y la imputación de cada falta y retraso. Es el respaldo de la planilla ante cualquier consulta.",
  "acciones": [{"resaltar": ".card:has(b:text-matches(\"^5\\\\.\"))"}, {"esperar": 3500}]},
 {"texto": "El reporte seis es el consolidado plano para auditoría. Reúne, en una sola tabla por servidor, el periodo, la cédula, el código, el tipo de contrato, los días laborables, los asistidos, las faltas, los minutos de retraso y los descuentos. Es el archivo que se entrega a la Unidad de Auditoría Interna o a la Contraloría.",
  "acciones": [{"quitar": 0}, {"bajar": 700}, {"resaltar": ".card:has(b:text-matches(\"^6\\\\.\"))"}, {"esperar": 3500}]},
 {"texto": "Puede descargarlo como texto o csv, eligiendo el delimitador: tabulador, coma o punto y coma. Si su versión de Excel es antigua y muestra mal las tildes, marque Incluir BOM. También hay una versión en Excel, con solo los títulos y los datos, lista para filtrar.",
  "acciones": [{"elegir": ["select >> nth=1", "pyc"]}, {"esperar": 2500}]},
 {"texto": "Para descargar cualquier reporte, pulse el botón Descargar. El archivo se guarda en la carpeta de descargas de su navegador. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"quitar": 0}, {"click": ".card:has(b:text-matches(\"^6\\\\.\")) button:text-is(\"Descargar .xlsx (solo títulos y datos)\")"}, {"esperar": 1500}]},
]})

guardar({"id": 14, "slug": "informe_word_especiales", "modulo": "D", "titulo": "Informe en Word y planillas de nuevo personal y desvinculados", "siguiente": "Memorándums y control de cites", "pasos": [
 {"texto": "En este video veremos el informe técnico de asistencia en Word, y las dos planillas especiales: la de nuevo personal y la de personal desvinculado.",
  "acciones": [{"ir": "Reportes"}]},
 {"texto": "El reporte uno es el Informe de asistencia de personal, en formato Word. Es un informe técnico completo y editable, con membrete, antecedentes, marco normativo, análisis, cuadro resumen, conclusiones y recomendaciones, y espacio para las firmas.",
  "acciones": [{"resaltar": ".card:has(b:text-matches(\"^1\\\\.\"))"}, {"esperar": 2500}]},
 {"texto": "Esta es la primera página del informe. Como es un documento Word, usted puede modificarlo: ajustar el texto, agregar observaciones o cambiar el formato antes de firmarlo y enviarlo.",
  "acciones": [{"quitar": 0}, {"visor": R + "informe.docx"}, {"esperar": 3500}, {"cerrar_visor": 0}]},
 {"texto": "Observe la casilla Emitir con número correlativo oficial. Si no la marca, el informe sale como borrador y no consume número. Si la marca, el sistema le asigna el siguiente cite correlativo y el informe queda como documento oficial. Marque la casilla solo cuando el informe sea definitivo.",
  "acciones": [{"resaltar": ".card:has(b:text-matches(\"^1\\\\.\")) input[type=checkbox]"}, {"esperar": 3000}]},
 {"texto": "El reporte dos es la Planilla de nuevo personal. Lista las altas del periodo, es decir, las personas que ingresaron en el mes, con su designación o contrato, su partida presupuestaria y la fecha de vigencia. Se alimenta sola con los datos de la ficha de personal.",
  "acciones": [{"quitar": 0}, {"resaltar": ".card:has(b:text-matches(\"^2\\\\.\"))"}, {"esperar": 3000}]},
 {"texto": "El reporte tres es la Planilla de personal desvinculado. Muestra las bajas del periodo, con la causal, por ejemplo renuncia o fin de contrato, y la fecha efectiva. Para que una persona aparezca aquí, hay que registrar su baja en su ficha, en la pantalla Personal, o emitir su memorándum de aceptación de renuncia.",
  "acciones": [{"resaltar": ".card:has(b:text-matches(\"^3\\\\.\"))"}, {"esperar": 3500}]},
 {"texto": "Estas planillas se entregan habitualmente junto con la planilla de sueldos, como respaldo de los cambios de personal del mes. Gracias por su atención, y nos vemos en el siguiente video.",
  "acciones": [{"quitar": 0}]},
]})
