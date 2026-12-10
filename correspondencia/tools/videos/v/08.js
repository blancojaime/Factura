module.exports = { id: '08-responder', titulo: 'Responder un trámite', subtitulo: 'La respuesta conserva el mismo NUR', usuario: 'u402', pasos: [
 { di: 'En este video aprenderá a responder un trámite que le enviaron.', titulo: true },
 { di: 'Vamos a Pendientes.', haz: async v => { await v.clic('nav.main a', 'Bandeja'); await v.clic('aside a', 'Pendientes'); } },
 { di: 'Busque el trámite que quiere responder y pulse Generar respuesta.', haz: async v => { await v.clic('article.item a.btn', 'Generar respuesta'); } },
 { di: 'Elija el tipo de documento de su respuesta. Por ejemplo, una nota interna, que es de color turquesa.', haz: async v => { await v.clic('a.tipo-card', 'Nota Interna'); } },
 { di: 'Observe que el NUR ya viene escrito: la respuesta conserva el mismo número de trámite, para que todo quede unido.', haz: async v => { await v.mostrar('[name=nur]'); } },
 { di: 'Elija a quién responde.', haz: async v => { await v.elegir('select[name=_dest]', 'Ana Mamani'); } },
 { di: 'Escriba la referencia.', haz: async v => { await v.escribir('[name=referencia]', 'Respuesta sobre el presupuesto'); } },
 { di: 'Y escriba el texto de su respuesta.', haz: async v => { await v.escribir('#contenido', 'Ya revisé el presupuesto y está conforme. Atentamente.'); } },
 { di: 'Pulse Guardar.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'La respuesta quedó creada con su propio CITE. Ahora toca enviarla: pulse Derivar y elija a la persona que debe recibirla.', haz: async v => { await v.mostrar('main > p'); } },
 { di: 'Gracias por acompañarnos.', titulo: true }] };
