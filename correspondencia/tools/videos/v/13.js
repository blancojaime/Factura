module.exports = { id: '13-ventanilla-registrar', titulo: 'Ventanilla: registrar correspondencia externa', usuario: 'u435', pasos: [
 { di: 'En este video aprenderá a registrar la carta que trae un vecino o una comunidad. Trabajamos como la encargada de ventanilla.', titulo: true },
 { di: 'Entre al menú Ventanilla. Esta es la lista de todo lo recibido. Para registrar una carta nueva, pulse el botón de arriba.', haz: async v => { await v.clic('nav.main a', 'Ventanilla'); await v.mostrar('a.vent-nuevo'); } },
 { di: 'Pulse Registrar correspondencia externa.', haz: async v => { await v.clic('a.vent-nuevo'); } },
 { di: 'El formulario tiene cuatro secciones, cada una de un color. La primera, en azul, es para los datos de quien trae la carta.', haz: async v => { await v.mostrar('.vent-sec.s1'); } },
 { di: 'Escriba el nombre del remitente, la comunidad, y su número de celular, por si hay que llamarlo.', haz: async v => { await v.escribir('[name=remitente]', 'Juan Pérez Mamani'); await v.escribir('[name=institucion]', 'Comunidad Campesina Tacopaya'); await v.escribir('[name=celular]', '71234567'); } },
 { di: 'La segunda sección, en verde, es sobre el documento: de qué tipo es, cuántas hojas tiene, y de qué trata.', haz: async v => { await v.mostrar('.vent-sec.s2'); } },
 { di: 'Escriba el tipo de entrada, el número de fojas, los anexos y la referencia.', haz: async v => { await v.escribir('[name=documento]', 'Nota CCT-014/2026'); await v.escribir('[name=fojas]', '3'); await v.escribir('[name=anexos]', '1 planilla'); await v.escribir('[name=referencia]', 'Solicitud de mantenimiento del camino vecinal'); } },
 { di: 'La tercera sección, en color ocre, es la derivación: a quién se envía la carta.', haz: async v => { await v.elegir('select[name=destino]', 'Ana Mamani'); await v.escribir('[name=proveido]', 'Para su consideración y trámite'); } },
 { di: 'Si es urgente, marque la casilla. Y en la última sección puede anotar observaciones.', haz: async v => { await v.mostrar('.vent-sec.s4'); } },
 { di: 'Pulse Registrar y derivar.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'El sistema creó el NUR del trámite y lo envió a la persona elegida. Ahora puede imprimir el cargo, las etiquetas y el sello. Lo veremos en los siguientes videos.', haz: async v => { await v.mostrar('.flash.ok'); } }] };
