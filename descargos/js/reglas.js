'use strict';
// Reglas de negocio: tipos de descargo, escala de viaticos, validaciones y resumen.
// IMPORTANTE: los valores por defecto son REFERENCIALES. Cada municipio los ajusta en "Ajustes"
// segun su reglamento especifico y la escala de viaticos vigente.
const R = {
  TIPOS: {
    viaticos: { nombre: 'Viáticos', icono: '🧳', desc: 'Viaje oficial: viático, pasajes y gastos del viaje', doc: 'DESCARGO DE VIÁTICOS', pasos: ['Datos del viaje', 'Viático', 'Comprobantes', 'Informe', 'Generar'], keys: ['datos', 'viatico', 'comp', 'informe', 'revisar'] },
    avance: { nombre: 'Fondo en avance', icono: '💵', desc: 'Dinero entregado por adelantado para una actividad o compra', doc: 'DESCARGO DE FONDO EN AVANCE', pasos: ['Datos del fondo', 'Comprobantes', 'Informe', 'Generar'], keys: ['datos', 'comp', 'informe', 'revisar'] },
    rotativo: { nombre: 'Fondo rotativo', icono: '🔄', desc: 'Caja para gastos menores que se repone al rendir cuentas', doc: 'RENDICIÓN DE FONDO ROTATIVO', pasos: ['Datos del fondo', 'Comprobantes', 'Informe', 'Generar'], keys: ['datos', 'comp', 'informe', 'revisar'] }
  },
  TIPODOC: { factura: 'Factura', recibo: 'Recibo simple', boleto: 'Boleto / pasaje', deposito: 'Boleta de depósito (devolución de saldo)', otro: 'Otro comprobante' },
  RUBROS: ['Pasajes y transporte', 'Hospedaje', 'Alimentación', 'Materiales y útiles de oficina', 'Combustible y lubricantes', 'Impresión, fotocopias y servicios', 'Mantenimiento y reparaciones', 'Refrigerios y atención', 'Comunicaciones', 'Otros gastos'],
  CFG0: () => ({
    entidad: { nombre: '', nit: '', ciudad: '', depto: '' }, logo: null, logoRel: 1,
    autoridad: { nombre: '', cargo: '' }, financiero: { nombre: '', cargo: '' },
    plazos: { viaticos: 5, avance: 10, rotativo: 10 }, contador: {},
    escala: { confirmada: false, ultimoDia: 70, sinPernocte: 50, cats: [
      { n: 'Máxima autoridad ejecutiva', a: 300, b: 380 }, { n: 'Autoridades y directores', a: 240, b: 300 },
      { n: 'Profesionales y técnicos', a: 180, b: 240 }, { n: 'Personal de apoyo y choferes', a: 130, b: 180 } ] }
  }),
  calcViatico(d, cfg) {
    const v = d.datos, e = cfg.escala, cat = e.cats[+v.categoria || 0] || e.cats[0];
    const tarifa = U.num(v.zona === 'b' ? cat.b : cat.a);
    if (!v.fSalida || !v.fRetorno || v.fRetorno < v.fSalida) return { ok: false, tarifa, noches: 0, base: 0, ultimo: 0, bruto: 0, total: 0 };
    const noches = U.diasEntre(v.fSalida, v.fRetorno);
    let base = 0, ultimo = 0;
    if (noches === 0) ultimo = tarifa * e.sinPernocte / 100; else { base = tarifa * noches; ultimo = tarifa * e.ultimoDia / 100; }
    const bruto = base + ultimo, desc = U.num(v.descuento);
    return { ok: true, tarifa, noches, base, ultimo, bruto, desc, total: Math.max(0, bruto - desc), cat: cat.n };
  },
  nuevo(tipo, cfg) {
    const y = new Date().getFullYear(); cfg.contador[y] = (cfg.contador[y] || 0) + 1;
    return { id: U.uid(), tipo, nro: `DESC-${y}-${String(cfg.contador[y]).padStart(3, '0')}`, estado: 'borrador', creado: Date.now(), actualizado: Date.now(),
      datos: { nombre: '', cargo: '', ci: '', unidad: '', nroAut: '', montoRecibido: '', fRecepcion: '', objeto: '', destino: '', fSalida: '', hSalida: '08:00', fRetorno: '', hRetorno: '18:00', medio: 'Bus', categoria: 0, zona: 'a', descuento: '', desde: '', hasta: '', nroReposicion: '' },
      comp: [], informe: { actividades: '', conclusion: '' } };
  },
  resumen(d, cfg) {
    const gastos = d.comp.filter(c => c.tipoDoc !== 'deposito').reduce((s, c) => s + U.num(c.monto), 0);
    const depositos = d.comp.filter(c => c.tipoDoc === 'deposito').reduce((s, c) => s + U.num(c.monto), 0);
    const viat = d.tipo === 'viaticos' ? this.calcViatico(d, cfg) : null;
    const viatico = viat ? viat.total : 0, justificado = gastos + viatico, recibido = U.num(d.datos.montoRecibido);
    const saldo = Math.round((recibido - justificado) * 100) / 100;
    const pendiente = d.tipo === 'rotativo' ? 0 : Math.max(0, Math.round((saldo - depositos) * 100) / 100);
    return { gastos, depositos, viatico, justificado, recibido, saldo, pendiente, viat };
  },
  fechaClave(d) { const v = d.datos; return d.tipo === 'viaticos' ? v.fRetorno : d.tipo === 'avance' ? (v.fRecepcion || '') : (v.hasta || ''); },
  plazo(d, cfg) {
    const k = this.fechaClave(d); if (!k) return null; const dias = cfg.plazos[d.tipo] || 10;
    const limite = U.sumarHabiles(k, dias), rest = U.habilesEntre(U.hoy(), limite); return { limite, restantes: rest, dias };
  },
  // Lista de verificacion en lenguaje sencillo
  revisar(d, cfg) {
    const out = [], r = this.resumen(d, cfg), v = d.datos, add = (n, t, paso) => out.push({ n, t, paso });
    const falta = []; const req = d.tipo === 'viaticos' ? [['nombre', 'nombre'], ['cargo', 'cargo'], ['ci', 'C.I.'], ['destino', 'destino'], ['objeto', 'objetivo del viaje'], ['fSalida', 'fecha de salida'], ['fRetorno', 'fecha de retorno'], ['montoRecibido', 'monto recibido']]
      : [['nombre', 'nombre'], ['cargo', 'cargo'], ['ci', 'C.I.'], ['objeto', 'destino del fondo'], ['montoRecibido', 'monto recibido']];
    req.forEach(([k, l]) => { if (!String(v[k] || '').trim()) falta.push(l); });
    if (d.tipo === 'avance' && !v.fRecepcion) falta.push('fecha en que recibió el fondo');
    if (d.tipo === 'rotativo' && (!v.desde || !v.hasta)) falta.push('periodo de la rendición');
    falta.length ? add('err', 'Faltan datos: ' + falta.join(', '), 'datos') : add('ok', 'Datos completos', 'datos');
    if (d.tipo === 'viaticos' && v.fSalida && v.fRetorno && v.fRetorno < v.fSalida) add('err', 'La fecha de retorno es anterior a la de salida', 'datos');
    if (d.tipo === 'viaticos' && !cfg.escala.confirmada) add('warn', 'La escala de viáticos es de ejemplo: confírmela en Ajustes con la de su municipio', 'ajustes');
    const comps = d.comp.filter(c => c.tipoDoc !== 'deposito');
    if (!comps.length && d.tipo !== 'viaticos') add('err', 'No hay comprobantes: fotografíe al menos uno', 'comp');
    let problemas = 0;
    d.comp.forEach((c, i) => {
      const p = []; const n = i + 1;
      if (!U.num(c.monto)) p.push('falta el monto'); if (!c.fecha) p.push('falta la fecha');
      if (c.tipoDoc === 'factura') { if (!c.nit) p.push('falta el NIT del proveedor'); if (!c.nro) p.push('falta el N° de factura'); }
      if (c.tipoDoc === 'deposito' && !c.nro) p.push('falta el N° de boleta');
      if (p.length) { problemas++; add('err', `Comprobante ${n}: ${p.join(', ')}`, 'comp'); }
      if (c.tipoDoc === 'factura' && cfg.entidad.nit && c.entidadOk === false) add('warn', `Comprobante ${n}: no se detectó el NIT de la entidad (${cfg.entidad.nit}). La factura debe emitirse a nombre del municipio`, 'comp');
      if (c.tipoDoc === 'factura' && !c.cuf && c.entidadOk !== undefined) add('warn', `Comprobante ${n}: no se leyó el código CUF/autorización; verifique que esté en la factura`, 'comp');
      if (c.tipoDoc === 'recibo') add('warn', `Comprobante ${n} es un recibo simple: normalmente requiere retención de impuestos. Consulte con Administración`, 'comp');
      if (c.fecha) {
        let a = '', b = '';
        if (d.tipo === 'viaticos') { a = v.fSalida; b = v.fRetorno; } else if (d.tipo === 'avance') a = v.fRecepcion; else { a = v.desde; b = v.hasta; }
        if ((a && c.fecha < a) || (b && c.fecha > b)) add('warn', `Comprobante ${n}: la fecha ${U.fecha(c.fecha)} está fuera del periodo del ${d.tipo === 'viaticos' ? 'viaje' : 'fondo'}`, 'comp');
      }
    });
    const vistos = {}; d.comp.forEach((c, i) => { if (c.tipoDoc === 'factura' && c.nit && c.nro) { const k = c.nit + '|' + c.nro; if (vistos[k]) add('err', `Comprobantes ${vistos[k]} y ${i + 1} parecen la misma factura (repetida)`, 'comp'); else vistos[k] = i + 1; } });
    if (d.comp.length && !problemas) add('ok', `${d.comp.length} comprobante(s) con datos completos`, 'comp');
    if (d.tipo === 'viaticos' && !comps.length) add('warn', 'No registró pasajes ni otros gastos. Si compró pasajes, fotografíe el boleto o factura', 'comp');
    if (d.tipo !== 'rotativo') {
      if (r.saldo > 0.005) r.pendiente > 0.005 ? add('err', `Sobró Bs ${U.bs(r.saldo)}: debe depositarlo y fotografiar la boleta de depósito (falta justificar Bs ${U.bs(r.pendiente)})`, 'comp') : add('ok', 'El saldo sobrante fue depositado', 'comp');
      else if (r.saldo < -0.005) add('warn', `Gastó Bs ${U.bs(-r.saldo)} más de lo recibido: corresponde solicitar reembolso a su favor`, 'comp');
      else add('ok', 'Los gastos coinciden con el monto recibido', 'comp');
    } else if (r.saldo < -0.005) add('err', `Los gastos superan el monto del fondo en Bs ${U.bs(-r.saldo)}`, 'comp');
    const pz = this.plazo(d, cfg);
    if (pz) pz.restantes < 0 ? add('warn', `El plazo para descargar venció el ${U.fecha(pz.limite)}. Prepare una nota explicando el motivo del retraso`, 'datos') : add('ok', `Dentro del plazo (límite ${U.fecha(pz.limite)}, ${pz.restantes} día(s) hábil(es))`, 'datos');
    if (!String(d.informe.actividades || '').trim()) add('err', 'Falta describir las actividades en el informe', 'informe');
    if (!cfg.entidad.nombre) add('warn', 'Falta el nombre del municipio en Ajustes (saldrá vacío en los documentos)', 'ajustes');
    return { items: out, r };
  }
};
