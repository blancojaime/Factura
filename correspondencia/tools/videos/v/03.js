module.exports = { id: '03-crear-documento', titulo: 'Crear un documento', subtitulo: 'Los tipos de documento y sus colores', usuario: 'u401', pasos: [
 { di: 'Bienvenida o bienvenido. En este video aprenderá a crear un documento oficial en el Sistema de Correspondencia.', titulo: true },
 { di: 'Arriba a la derecha puede ver quién ha ingresado: su nombre y su cargo. Nosotros estamos trabajando como la señora alcaldesa.', haz: async v => { await v.ir('dashboard/index'); await v.mostrar('.who .quien'); } },
 { di: 'Para empezar, pulse en el menú Documentos.', haz: async v => { await v.clic('nav.main a', 'Documentos'); } },
 { di: 'Aquí están todos los tipos de documento. Cada tipo tiene su propio color, para reconocerlo de un vistazo. El informe es azul marino, la carta es color vino, y la circular es verde.', haz: async v => { await v.mostrar('.tipos-vivos'); } },
 { di: 'Vamos a crear un informe. Pulse sobre la tarjeta Informe.', haz: async v => { await v.clic('a.tipo-card', 'Informe'); } },
 { di: 'Fíjese que arriba del formulario aparece una franja con el mismo color y el nombre del tipo de documento.', haz: async v => { await v.mostrar('.tipo-banner'); } },
 { di: 'En destinatario, elija a la persona que recibirá el documento. Elegimos a Beto Flores.', haz: async v => { await v.elegir('select[name=_dest]', 'Beto Flores'); } },
 { di: 'En referencia escriba, en pocas palabras, de qué trata el documento.', haz: async v => { await v.escribir('[name=referencia]', 'Solicitud de presupuesto anual 2027'); } },
 { di: 'Y en el cuadro grande escriba el contenido del documento.', haz: async v => { await v.escribir('#contenido', 'Estimado Beto, necesito el presupuesto del próximo año. Gracias.'); } },
 { di: 'Cuando termine, pulse el botón Guardar.', haz: async v => { await v.clic('button.btn.primary'); } },
 { di: 'Listo. El sistema creó el documento y le dio dos números muy importantes: el NUR, que identifica el trámite, y el CITE, que es el número oficial del documento.', haz: async v => { await v.mostrar('main > p'); } },
 { di: 'Anote el NUR: lo usará para buscar este trámite en cualquier momento. Gracias por acompañarnos. En el siguiente video aprenderá a derivar el documento.', titulo: true }
] };
