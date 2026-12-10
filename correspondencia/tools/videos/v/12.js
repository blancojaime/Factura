module.exports = { id: '12-reportes-y-dependientes', titulo: 'Reportes y usuarios dependientes', subtitulo: 'Para jefes y autoridades', usuario: 'u401', pasos: [
 { di: 'Este video es para jefes y autoridades. Aprenderá a ver el trabajo de su equipo y a sacar reportes.', titulo: true },
 { di: 'En la pantalla de Inicio, abajo, están los usuarios dependientes: las personas que trabajan en su oficina o bajo su cargo.', haz: async v => { await v.ir('dashboard/index'); await v.mostrar('.deps'); } },
 { di: 'Cada tarjeta muestra cuántos trámites pendientes tiene esa persona. Así sabe quién está atrasado.', haz: async v => { await v.mostrar('.deps > *'); } },
 { di: 'Entre al menú Reportes.', haz: async v => { await v.clic('nav.main a', 'Reportes'); } },
 { di: 'El reporte de la oficina muestra los pendientes y archivados de cada persona, en un gráfico y en una tabla.', haz: async v => { await v.mostrar('canvas, table.t'); } },
 { di: 'El reporte de correspondencia recibida y enviada se puede filtrar por fechas y por persona.', haz: async v => { await v.ir('reporte/recibida&generar=1'); await v.mostrar('select[name=quien], form'); } },
 { di: 'Y con el botón CSV puede descargar el reporte para abrirlo en una hoja de cálculo.', haz: async v => { await v.mostrar('button, a', 'CSV'); } },
 { di: 'El reporte personalizado permite elegir el estado del trámite, por ejemplo, solo los que están en proceso. Gracias por acompañarnos.', haz: async v => { await v.ir('reporte/personalizado'); await v.mostrar('select[name=estado]'); } }] };
