module.exports = { id: '07-pendientes-semaforo', titulo: 'Pendientes y el semáforo', usuario: 'u402', pasos: [
 { di: 'En este video aprenderá a leer su bandeja de Pendientes, que es lo que usted debe atender.', titulo: true },
 { di: 'Entre a Bandeja, y pulse Pendientes.', haz: async v => { await v.clic('nav.main a', 'Bandeja'); await v.clic('aside a', 'Pendientes'); } },
 { di: 'Aquí están los trámites que ya recibió y que todavía no terminó.', haz: async v => { await v.mostrar('article.item'); } },
 { di: 'Cada trámite tiene un semáforo. El color verde significa que llegó hace pocos días.', haz: async v => { await v.mostrar('.sem.verde'); } },
 { di: 'El amarillo significa que ya lleva varios días, de cuatro a siete. Conviene atenderlo pronto.', haz: async v => { await v.mostrar('.sem.amarillo'); } },
 { di: 'Y el rojo indica un retraso de más de siete días. Es lo primero que debe atender.', haz: async v => { await v.mostrar('.sem.rojo'); } },
 { di: 'Con el buscador de esta lista puede filtrar por palabra, por ejemplo, el nombre de una comunidad.', haz: async v => { await v.escribir('input[data-filtro]', 'Tacopaya'); } },
 { di: 'Para cada trámite tiene dos opciones principales: Derivar, para enviarlo a otra persona, o Generar respuesta, que veremos en el siguiente video.', haz: async v => { await v.p.fill('input[data-filtro]', ''); await v.mostrar('article.item a.btn', 'Derivar'); } },
 { di: 'Gracias por acompañarnos.', titulo: true }] };
