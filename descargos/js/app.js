'use strict';
(() => {
  const $ = s => document.querySelector(s), app = $('#app'), top = $('#top'), dlg = $('#dlg');
  const cfg = cargarCfg(); let cur = null, instalar = null, tmr;
  const get = (o, p) => p.split('.').reduce((a, k) => a == null ? a : a[k], o);
  const setp = (o, p, v) => { const k = p.split('.'), l = k.pop(); k.reduce((a, x) => a[x], o)[l] = v; };
  const toast = m => { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('on'), 2800); };
  const esc = U.esc, bs = U.bs;
  const guardar = () => { cur.actualizado = Date.now(); clearTimeout(tmr); tmr = setTimeout(() => DB.put(cur), 250); };
  const ir = h => { location.hash = h; };

  function barra(t, atras, der) {
    top.innerHTML = `${atras ? '<button data-ir="' + atras + '" aria-label="Volver">←</button>' : ''}<h1>${t}</h1>${der || ''}`;
  }
  // Campo de formulario con enlace a datos (data-c: d|cfg|c)
  function F(ctx, o, p, l, a = {}) {
    const val = get(o, p) ?? '', t = a.type || 'text', req = a.req && !String(val).trim() ? ' vacio' : '';
    const at = `data-c="${ctx}" data-f="${p}" ${a.req ? 'data-req="1"' : ''}`;
    let inp;
    if (t === 'textarea') inp = `<textarea ${at} class="${req}" placeholder="${esc(a.ph || '')}" rows="${a.rows || 4}">${esc(val)}</textarea>`;
    else if (t === 'select') inp = `<select ${at}>${a.opts.map(([k, n]) => `<option value="${esc(k)}" ${String(k) === String(val) ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select>`;
    else if (t === 'money') inp = `<input ${at} class="${req}" type="number" inputmode="decimal" step="0.01" min="0" value="${esc(val)}" placeholder="0.00">`;
    else inp = `<input ${at} class="${req}" type="${t}" value="${esc(val)}" placeholder="${esc(a.ph || '')}" ${a.type === 'text' || !a.type ? 'autocomplete="off"' : ''}>`;
    return `<label>${l}${a.opt ? ' <small>(opcional)</small>' : ''}${inp}${a.hint ? '<div class="hint">' + a.hint + '</div>' : ''}</label>`;
  }
  function enlazar(root, ctxs, cambio) {
    root.querySelectorAll('[data-f]').forEach(el => {
      const h = () => {
        const o = ctxs[el.dataset.c]; if (!o) return; const v = el.type === 'checkbox' ? el.checked : el.value;
        setp(o, el.dataset.f, v); if (el.dataset.req) el.classList.toggle('vacio', !String(v).trim());
        if (el.dataset.c === 'cfg') guardarCfg(cfg); else if (el.dataset.c === 'd') { if (['nombre', 'cargo', 'ci', 'unidad'].includes(el.dataset.f.split('.')[1])) { cfg.ultimo = { ...(cfg.ultimo || {}), [el.dataset.f.split('.')[1]]: v }; guardarCfg(cfg); } guardar(); }
        cambio && cambio(el);
      };
      el.addEventListener(el.tagName === 'SELECT' || el.type === 'checkbox' ? 'change' : 'input', h);
    });
  }

  // ------------------------------------------------------------------ INICIO
  async function vHome() {
    cur = null; barra('Descargos Municipales', '', '<button data-ir="/ajustes" aria-label="Ajustes">⚙️</button>');
    const lista = (await DB.all()).sort((a, b) => b.actualizado - a.actualizado);
    const ios = /iphone|ipad/i.test(navigator.userAgent) && !matchMedia('(display-mode: standalone)').matches;
    app.innerHTML = `
      ${!cfg.entidad.nombre ? `<div class="aviso">👋 <b>Primera vez:</b> escriba el nombre de su municipio para que salga en los documentos. <br><br><button class="btn min" data-ir="/ajustes">Configurar ahora</button></div>` : ''}
      <h2 style="margin-top:.2rem">¿Qué desea descargar?</h2>
      ${Object.entries(R.TIPOS).map(([k, t]) => `<button class="card tipo" data-nuevo="${k}"><span class="ic">${t.icono}</span><div><b>${t.nombre}</b><span>${t.desc}</span></div></button>`).join('')}
      ${instalar ? '<button class="btn sec" id="inst">📲 Instalar la aplicación en este teléfono</button>' : ''}
      ${ios ? '<div class="aviso">📲 Para instalarla en iPhone: toque <b>Compartir</b> y luego <b>«Agregar a pantalla de inicio»</b>.</div>' : ''}
      <h2>Mis descargos</h2>
      ${lista.length ? lista.map(d => { const r = R.resumen(d, cfg); return `<div class="card item" data-abrir="${d.id}"><div><b>${R.TIPOS[d.tipo].icono} ${esc(d.datos.nombre || 'Sin nombre')}</b><span class="badge ${d.estado === 'listo' ? 'ok' : ''}">${d.estado === 'listo' ? 'Terminado' : 'Borrador'}</span><br><small>${d.nro} · ${R.TIPOS[d.tipo].nombre} · ${d.comp.length} comprobante(s)</small></div><div class="m">Bs ${bs(r.justificado)}</div></div>`; }).join('') : '<p class="hint">Todavía no tiene descargos. Elija una opción arriba para comenzar.</p>'}`;
    const b = $('#inst'); if (b) b.onclick = async () => { instalar.prompt(); await instalar.userChoice; instalar = null; vHome(); };
  }
  async function nuevo(tipo) {
    if (!R.TIPOS[tipo]) return ir('/');
    const d = R.nuevo(tipo, cfg); Object.assign(d.datos, cfg.ultimo || {}); guardarCfg(cfg); await DB.put(d); ir(`/d/${d.id}/1`);
  }

  // ------------------------------------------------------------------ DESCARGO (asistente)
  async function vDescargo(id, n) {
    if (!cur || cur.id !== id) cur = await DB.get(id); if (!cur) return ir('/');
    const T = R.TIPOS[cur.tipo], total = T.keys.length; n = Math.max(1, Math.min(total, n)); const key = T.keys[n - 1];
    barra(`${T.icono} ${T.nombre}`, '/', '<button data-borrar aria-label="Eliminar">🗑️</button>');
    const prog = `<div class="pasos">${T.keys.map((k, i) => `<i class="${i + 1 < n ? 'hecho' : i + 1 === n ? 'on' : ''}"></i>`).join('')}</div><p class="psub">Paso ${n} de ${total} · ${cur.nro}</p>`;
    const P = { datos: pDatos, viatico: pViatico, comp: pComp, informe: pInforme, revisar: pRevisar }[key];
    app.innerHTML = prog + `<h1 class="ptitulo">${T.pasos[n - 1]}</h1>` + P();
    const fin = key === 'revisar';
    document.querySelectorAll('.barra').forEach(e => e.remove());
    const bar = document.createElement('div'); bar.className = 'barra';
    bar.innerHTML = `<button class="btn sec" data-ir="${n > 1 ? `/d/${id}/${n - 1}` : '/'}">← ${n > 1 ? 'Atrás' : 'Inicio'}</button>` + (fin ? `<button class="btn" data-ir="/">✔ Terminar</button>` : `<button class="btn" data-ir="/d/${id}/${n + 1}">Siguiente →</button>`);
    app.appendChild(bar);
    enlazar(app, { d: cur }, el => { if (key === 'viatico') pintarCalc(); });
    if (key === 'viatico') pintarCalc();
    if (key === 'comp') enlazarCamara();
    if (key === 'informe') { const bb = $('#borrador'); if (bb) bb.onclick = () => { const t = $('[data-f="informe.actividades"]'); if (t.value.trim() && !confirm('Se reemplazará el texto actual. ¿Continuar?')) return; t.value = borrador(); cur.informe.actividades = t.value; guardar(); }; }
    if (key === 'revisar') enlazarRevisar();
    scrollTo(0, 0);
  }
  const irPaso = k => { const i = R.TIPOS[cur.tipo].keys.indexOf(k); return i < 0 ? '/ajustes' : `/d/${cur.id}/${i + 1}`; };

  function pDatos() {
    const t = cur.tipo, d = cur.datos, h = {
      viaticos: '<p class="psub">Complete lo que se pide. Lo que está en amarillo es obligatorio.</p>',
      avance: '<p class="psub">Datos del dinero que recibió por adelantado.</p>',
      rotativo: '<p class="psub">Datos del fondo y del periodo que va a rendir.</p>' }[t];
    let s = h + F('d', cur, 'datos.nombre', 'Nombre completo del responsable', { req: 1, ph: 'Nombres y apellidos' }) + F('d', cur, 'datos.cargo', 'Cargo', { req: 1, ph: 'Ej.: Técnico de Obras' }) +
      '<div class="row">' + F('d', cur, 'datos.ci', 'Cédula de identidad', { req: 1 }) + F('d', cur, 'datos.unidad', 'Unidad / Secretaría', { opt: 1 }) + '</div>';
    if (t === 'viaticos') s += F('d', cur, 'datos.destino', 'Lugar de destino', { req: 1, ph: 'Ej.: La Paz' }) + F('d', cur, 'datos.objeto', 'Objetivo del viaje', { req: 1, type: 'textarea', rows: 3, ph: 'Ej.: Participar en el taller de capacitación del Ministerio…' }) +
      '<div class="row">' + F('d', cur, 'datos.fSalida', 'Fecha de salida', { req: 1, type: 'date' }) + F('d', cur, 'datos.hSalida', 'Hora', { type: 'time' }) + '</div><div class="row">' + F('d', cur, 'datos.fRetorno', 'Fecha de retorno', { req: 1, type: 'date' }) + F('d', cur, 'datos.hRetorno', 'Hora', { type: 'time' }) + '</div>' +
      F('d', cur, 'datos.medio', 'Medio de transporte', { type: 'select', opts: ['Bus', 'Avión', 'Vehículo oficial', 'Vehículo propio', 'Otro'].map(x => [x, x]) }) +
      F('d', cur, 'datos.nroAut', 'N° de memorándum u orden de viaje', { opt: 1 }) + F('d', cur, 'datos.montoRecibido', 'Total que le entregaron (Bs)', { req: 1, type: 'money', hint: 'Viáticos + pasajes u otros montos que recibió por adelantado. Si no recibió nada, ponga 0.' });
    if (t === 'avance') s += F('d', cur, 'datos.nroAut', 'N° de resolución o autorización', { opt: 1 }) + '<div class="row">' + F('d', cur, 'datos.fRecepcion', 'Fecha en que lo recibió', { req: 1, type: 'date' }) + F('d', cur, 'datos.montoRecibido', 'Monto recibido (Bs)', { req: 1, type: 'money' }) + '</div>' +
      F('d', cur, 'datos.objeto', '¿Para qué se entregó el dinero?', { req: 1, type: 'textarea', rows: 3, ph: 'Ej.: Compra de materiales para el taller de capacitación' });
    if (t === 'rotativo') s += F('d', cur, 'datos.nroAut', 'Resolución que crea el fondo', { opt: 1 }) + F('d', cur, 'datos.montoRecibido', 'Monto total del fondo (Bs)', { req: 1, type: 'money' }) + '<div class="row">' + F('d', cur, 'datos.desde', 'Rendición desde', { req: 1, type: 'date' }) + F('d', cur, 'datos.hasta', 'Hasta', { req: 1, type: 'date' }) + '</div>' +
      F('d', cur, 'datos.nroReposicion', 'N° de reposición', { opt: 1 }) + F('d', cur, 'datos.objeto', 'Destino del fondo', { req: 1, ph: 'Ej.: Gastos menores de funcionamiento' });
    return s;
  }
  function pViatico() {
    const e = cfg.escala;
    return `${!e.confirmada ? '<div class="aviso err">⚠️ La escala de viáticos que usa la aplicación es <b>de ejemplo</b>. Pida a Administración la escala vigente de su municipio y cárguela en <a href="#/ajustes">Ajustes</a>.</div>' : ''}
      <p class="psub">El viático se calcula solo con las fechas del viaje. Elija su categoría y el tipo de destino.</p>` +
      F('d', cur, 'datos.categoria', 'Su categoría', { type: 'select', opts: e.cats.map((c, i) => [i, c.n]) }) +
      F('d', cur, 'datos.zona', 'Destino', { type: 'select', opts: [['a', 'Dentro de mi departamento'], ['b', 'A otro departamento']] }) +
      F('d', cur, 'datos.descuento', 'Descuento por gastos cubiertos por la entidad (Bs)', { opt: 1, type: 'money', hint: 'Solo si le pagaron alojamiento o alimentación directamente.' }) + '<div class="calc" id="calc"></div>';
  }
  function pintarCalc() {
    const c = R.calcViatico(cur, cfg), el = $('#calc'); if (!el) return;
    if (!c.ok) { el.innerHTML = '<b>Complete las fechas de salida y retorno en el paso 1.</b>'; return; }
    el.innerHTML = `<div class="res"><span>Tarifa diaria</span><span>Bs ${bs(c.tarifa)}</span></div>` +
      (c.noches ? `<div class="res"><span>${c.noches} noche(s) × Bs ${bs(c.tarifa)}</span><span>Bs ${bs(c.base)}</span></div><div class="res"><span>Día de retorno (${cfg.escala.ultimoDia}%)</span><span>Bs ${bs(c.ultimo)}</span></div>` : `<div class="res"><span>Viaje sin pernocte (${cfg.escala.sinPernocte}%)</span><span>Bs ${bs(c.ultimo)}</span></div>`) +
      (c.desc ? `<div class="res"><span>Descuento</span><span>- Bs ${bs(c.desc)}</span></div>` : '') + `<div class="res t"><span>Viático a justificar</span><span>Bs ${bs(c.total)}</span></div>`;
  }

  // ---- comprobantes
  function pComp() {
    const r = R.resumen(cur, cfg), t = cur.tipo;
    const tips = { viaticos: 'Fotografíe pasajes, peajes, hospedaje y comidas <b>con factura</b>. El viático ya se calcula solo.', avance: 'Fotografíe <b>todas las facturas</b> de lo que gastó. Que estén a nombre del municipio y con NIT.', rotativo: 'Fotografíe todas las facturas y recibos de los gastos de este periodo.' };
    const dep = t !== 'rotativo' && r.saldo > 0.005 ? `<div class="aviso">💡 Le sobran <b>Bs ${bs(r.saldo)}</b>${r.depositos ? ' (ya depositó Bs ' + bs(r.depositos) + ')' : ''}. Debe devolverlos con depósito bancario y fotografiar la boleta.<br><br><button class="btn acc" data-cam="deposito">🏦 Fotografiar boleta de depósito</button></div>` : '';
    return `<p class="psub">${tips[t]}</p>
      <div class="cam"><button class="btn" data-cam="comp"><span>📷</span>Tomar foto</button><button class="btn sec" data-gal="comp"><span>🖼️</span>Elegir de galería</button></div>
      <input type="file" id="fcam" accept="image/*" capture="environment" hidden><input type="file" id="fgal" accept="image/*" hidden>
      <div class="aviso" style="background:#eaf4f6;border-color:#bcd8de">La aplicación <b>lee la foto</b> y llena los datos. Usted solo revisa y corrige. Para mejor lectura: buena luz, comprobante plano y sin sombras.</div>
      ${cur.comp.map((c, i) => { const w = (!U.num(c.monto) || !c.fecha || (c.tipoDoc === 'factura' && (!c.nit || !c.nro))); return `<div class="card comp" data-edit="${i}">${c.foto ? `<img src="${c.foto}" alt="">` : '<img alt="">'}<div class="d"><b>${i + 1}. ${esc(c.proveedor || R.TIPODOC[c.tipoDoc])}</b><small>${R.TIPODOC[c.tipoDoc].replace(/ \(.*\)/, '')} · ${U.fecha(c.fecha) || 'sin fecha'}</small><br><span class="m">${c.tipoDoc === 'deposito' ? '- ' : ''}Bs ${bs(c.monto)}</span>${w ? '<div class="w">⚠ Faltan datos: toque para completar</div>' : ''}</div></div>`; }).join('')}
      ${dep}
      <button class="btn sec" data-manual style="margin-top:.4rem">✍️ Agregar sin foto (escribir a mano)</button>
      <div class="card" style="margin-top:1rem"><div class="res"><span>Comprobantes</span><span>Bs ${bs(r.gastos)}</span></div>${t === 'viaticos' ? `<div class="res"><span>Viático calculado</span><span>Bs ${bs(r.viatico)}</span></div>` : ''}<div class="res t"><span>Total justificado</span><span>Bs ${bs(r.justificado)}</span></div></div>`;
  }
  let modoFoto = 'comp';
  function enlazarCamara() {
    const fc = $('#fcam'), fg = $('#fgal'); const go = f => { if (f.files[0]) procesarFoto(f.files[0], modoFoto); f.value = ''; };
    fc.onchange = () => go(fc); fg.onchange = () => go(fg);
    app.querySelectorAll('[data-cam]').forEach(b => b.onclick = () => { modoFoto = b.dataset.cam; fc.click(); });
    app.querySelectorAll('[data-gal]').forEach(b => b.onclick = () => { modoFoto = b.dataset.gal; fg.click(); });
    app.querySelector('[data-manual]').onclick = () => editor({ id: U.uid(), tipoDoc: 'factura', fecha: '', proveedor: '', nit: '', nro: '', cuf: '', concepto: '', rubro: cur.tipo === 'viaticos' ? 'Pasajes y transporte' : R.RUBROS[3], partida: '', monto: '' }, true);
    app.querySelectorAll('[data-edit]').forEach(b => b.onclick = () => editor(JSON.parse(JSON.stringify(cur.comp[+b.dataset.edit])), false, +b.dataset.edit));
  }
  async function procesarFoto(file, modo) {
    dlg.innerHTML = `<div class="in"><h1 class="ptitulo">Leyendo el comprobante…</h1><p class="psub" id="pmsg">Preparando imagen</p><div class="prog"><i id="pbar"></i></div><p class="hint">La primera lectura puede tardar unos segundos. Todo se procesa en su teléfono, sin internet.</p></div>`;
    dlg.showModal(); const msg = t => { const e = $('#pmsg'); if (e) e.textContent = t; };
    let u; try { u = await U.cargarImagen(file); } catch (e) { dlg.close(); return toast('No se pudo abrir esa imagen'); }
    let o = { tipoDoc: modo === 'deposito' ? 'deposito' : 'factura', proveedor: '', nit: '', nro: '', cuf: '', fecha: '', monto: '', entidadOk: null }, ocrOk = true;
    try {
      msg('Buscando código QR…'); const q = await OCR.qr(u.original);
      msg('Leyendo texto…'); OCR.onProgreso = p => { const b = $('#pbar'); if (b) b.style.width = Math.round(p * 100) + '%'; };
      const txt = await OCR.leer(u.ocr); o = OCR.parse(txt, cfg);
      if (q) { o.nit = q.nit || o.nit; o.cuf = q.cuf || o.cuf; o.nro = q.nro || o.nro; o.tipoDoc = 'factura'; }
    } catch (e) { console.error(e); ocrOk = false; }
    if (modo === 'deposito') { o.tipoDoc = 'deposito'; o.nit = ''; o.cuf = ''; }
    const c = { id: U.uid(), tipoDoc: o.tipoDoc, fecha: o.fecha, proveedor: o.proveedor, nit: o.nit, nro: o.nro, cuf: o.cuf, concepto: '', rubro: o.tipoDoc === 'boleto' ? 'Pasajes y transporte' : (cur.tipo === 'viaticos' ? 'Pasajes y transporte' : R.RUBROS[3]), partida: '', monto: o.monto, entidadOk: o.entidadOk, foto: u.foto, w: u.w, h: u.h };
    if (c.tipoDoc === 'deposito' && !c.monto) c.monto = Math.max(0, R.resumen(cur, cfg).pendiente).toFixed(2);
    editor(c, true, -1, ocrOk ? '' : 'No se pudo leer automáticamente. Escriba los datos mirando la foto.');
  }
  function editor(c, esNuevo, idx = -1, aviso = '') {
    const dep = c.tipoDoc === 'deposito', fac = c.tipoDoc === 'factura';
    dlg.innerHTML = `<div class="in"><h1 class="ptitulo">${esNuevo ? 'Revise los datos' : 'Editar comprobante'}</h1>
      ${aviso ? `<div class="aviso err">${aviso}</div>` : '<p class="psub">Compare con la foto. Lo que está en amarillo no se pudo leer o falta.</p>'}
      ${c.foto ? `<img class="foto" src="${c.foto}" alt="Comprobante">` : ''}
      ${F('c', c, 'tipoDoc', 'Tipo de comprobante', { type: 'select', opts: Object.entries(R.TIPODOC) })}
      <div class="row">${F('c', c, 'fecha', 'Fecha', { req: 1, type: 'date' })}${F('c', c, 'monto', dep ? 'Monto depositado (Bs)' : 'Monto total (Bs)', { req: 1, type: 'money' })}</div>
      ${F('c', c, 'proveedor', dep ? 'Banco' : 'Proveedor (quién emitió)', { req: !dep, ph: dep ? 'Ej.: Banco Unión' : 'Ej.: Librería El Estudiante' })}
      ${fac ? F('c', c, 'nit', 'NIT del proveedor', { req: 1, type: 'text' }) : ''}
      ${fac || dep || c.tipoDoc === 'recibo' || c.tipoDoc === 'boleto' ? F('c', c, 'nro', dep ? 'N° de boleta de depósito' : 'N° de ' + (fac ? 'factura' : 'documento'), { req: fac || dep }) : ''}
      ${fac ? F('c', c, 'cuf', 'Código CUF / autorización', { opt: 1, hint: 'Aparece en la factura (código largo debajo del QR).' }) : ''}
      ${dep ? '' : F('c', c, 'concepto', '¿Qué se compró o pagó?', { ph: 'Ej.: 2 resmas de papel bond', opt: 1 }) + F('c', c, 'rubro', 'Rubro', { type: 'select', opts: R.RUBROS.map(x => [x, x]) }) + F('c', c, 'partida', 'Partida presupuestaria', { opt: 1, hint: 'Solo si Administración se la pide.' })}
      ${c.entidadOk === false && fac ? `<div class="aviso err">⚠ No se encontró el NIT del municipio (${esc(cfg.entidad.nit)}) en la foto. Verifique que la factura esté a nombre de la entidad.</div>` : ''}
    </div><div class="barra"><button class="btn sec" id="ecan">Cancelar</button>${!esNuevo ? '<button class="btn mal" id="eelim" style="flex:.6">Eliminar</button>' : ''}<button class="btn" id="egua">Guardar</button></div>`;
    if (!dlg.open) dlg.showModal();
    const raiz = dlg; enlazar(raiz, { c }, el => { if (el.dataset.f === 'tipoDoc') editor(c, esNuevo, idx, aviso); });
    $('#ecan').onclick = () => dlg.close();
    const el = $('#eelim'); if (el) el.onclick = () => { if (confirm('¿Eliminar este comprobante?')) { cur.comp.splice(idx, 1); guardar(); dlg.close(); vDescargo(cur.id, R.TIPOS[cur.tipo].keys.indexOf('comp') + 1); } };
    $('#egua').onclick = () => {
      if (!U.num(c.monto)) return toast('Escriba el monto');
      if (c.tipoDoc !== 'factura') { c.entidadOk = undefined; }
      if (esNuevo) cur.comp.push(c); else cur.comp[idx] = c; guardar(); dlg.close(); vDescargo(cur.id, R.TIPOS[cur.tipo].keys.indexOf('comp') + 1); toast('Comprobante guardado ✔');
    };
  }

  // ---- informe
  function borrador() {
    const v = cur.datos, lista = cur.comp.filter(c => c.tipoDoc !== 'deposito').map(c => `- ${c.proveedor || 'Proveedor'}${c.concepto ? ': ' + c.concepto : ''} (Bs ${bs(c.monto)})`).join('\n');
    if (cur.tipo === 'viaticos') return `Se cumplió con el objetivo del viaje: ${v.objeto || ''}\n\nActividades realizadas:\n1. \n2. \n\nResultados obtenidos:\n` + (lista ? `\nGastos del viaje:\n${lista}` : '');
    return `Los recursos ${cur.tipo === 'avance' ? 'del fondo en avance' : 'del fondo rotativo'} se utilizaron para: ${v.objeto || ''}\n\n` + (lista ? `Se realizaron los siguientes gastos:\n${lista}` : 'Detalle de los gastos realizados:\n- ');
  }
  function pInforme() {
    return `<p class="psub">Este texto sale en el <b>Informe de descargo</b>. Cuente brevemente qué se hizo.</p>` +
      `<button class="btn sec" id="borrador">✨ Escribir un borrador por mí</button>` +
      F('d', cur, 'informe.actividades', cur.tipo === 'viaticos' ? 'Actividades realizadas y resultados' : 'Descripción del uso de los fondos', { req: 1, type: 'textarea', rows: 9 }) +
      F('d', cur, 'informe.conclusion', 'Algo más que quiera agregar a la conclusión', { opt: 1, type: 'textarea', rows: 3 });
  }

  // ---- revisar y generar
  function pRevisar() {
    const { items, r } = R.revisar(cur, cfg), t = cur.tipo, ic = { ok: '✅', warn: '⚠️', err: '❌' };
    const nErr = items.filter(i => i.n === 'err').length;
    return `<div class="card"><div class="res"><span>Monto recibido</span><span>Bs ${bs(r.recibido)}</span></div><div class="res"><span>Total justificado</span><span>Bs ${bs(r.justificado)}</span></div>
      ${t === 'rotativo' ? `<div class="res t"><span>A reponer</span><span>Bs ${bs(r.gastos)}</span></div>` : r.saldo > 0.005 ? `<div class="res t pos"><span>Debe devolver</span><span>Bs ${bs(r.saldo)}</span></div>` : r.saldo < -0.005 ? `<div class="res t neg"><span>Reembolso a su favor</span><span>Bs ${bs(-r.saldo)}</span></div>` : '<div class="res t neg"><span>Saldo</span><span>Bs 0,00 ✔</span></div>'}</div>
      <h2>Revisión automática</h2><div class="card">${items.map(i => `<div class="chk ${i.n}"><span class="s">${ic[i.n]}</span><span>${esc(i.t)}</span>${i.n !== 'ok' ? `<a href="#${irPaso(i.paso)}">Corregir</a>` : ''}</div>`).join('')}</div>
      <h2>Documentos</h2>
      <button class="btn" data-gen="pdf" style="margin-bottom:.6rem">📄 Descargar PDF</button>
      <button class="btn" data-gen="word" style="margin-bottom:.6rem;background:#2b579a">📝 Descargar Word</button>
      <button class="btn sec" data-gen="share" ${navigator.canShare ? '' : 'disabled'}>📤 Compartir (WhatsApp, correo…)</button>
      <p class="hint">Incluye: formulario de descargo, informe de descargo y anexo con las fotografías.${nErr ? ` <b style="color:var(--err)">Hay ${nErr} problema(s) por corregir.</b>` : ''}</p>
      <label style="display:flex;gap:.6rem;align-items:center;font-weight:500;margin-top:1rem"><input type="checkbox" id="listo" style="width:26px;min-height:26px" ${cur.estado === 'listo' ? 'checked' : ''}> Marcar este descargo como terminado</label>
      <p class="hint" style="margin-top:1.2rem">Las alertas se basan en reglas generales y en los plazos que usted configuró en Ajustes. Verifique siempre con el reglamento específico de su municipio.</p>`;
  }
  function enlazarRevisar() {
    $('#listo').onchange = e => { cur.estado = e.target.checked ? 'listo' : 'borrador'; guardar(); };
    app.querySelectorAll('[data-gen]').forEach(b => b.onclick = async () => {
      const { items } = R.revisar(cur, cfg), n = items.filter(i => i.n === 'err').length;
      if (n && !confirm(`Hay ${n} problema(s) sin corregir. ¿Generar los documentos de todos modos?`)) return;
      const modo = b.dataset.gen; toast('Generando documento…'); await new Promise(r => setTimeout(r, 60));
      try {
        const pdf = modo !== 'word', blob = pdf ? DOCS.pdf(cur, cfg) : await DOCS.word(cur, cfg), nombre = DOCS.nombreArchivo(cur, pdf ? 'pdf' : 'docx');
        if (modo === 'share') { const f = new File([blob], nombre, { type: 'application/pdf' }); if (navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: nombre }); return; } }
        U.descargar(blob, nombre); toast('Listo: revise su carpeta de descargas ✔');
      } catch (e) { console.error(e); if (e.name !== 'AbortError') toast('No se pudo generar: ' + e.message); }
    });
  }

  // ------------------------------------------------------------------ AJUSTES
  function vAjustes() {
    cur = null; barra('Ajustes', '/');
    const e = cfg.escala;
    app.innerHTML = `<p class="psub">Estos datos se configuran <b>una sola vez</b> y salen en todos los documentos.</p>
      <h2>Su municipio</h2>${F('cfg', cfg, 'entidad.nombre', 'Nombre de la entidad', { req: 1, ph: 'Gobierno Autónomo Municipal de …' })}${F('cfg', cfg, 'entidad.nit', 'NIT de la entidad', { opt: 1, hint: 'Sirve para verificar que las facturas estén a nombre del municipio.' })}
      <div class="row">${F('cfg', cfg, 'entidad.ciudad', 'Municipio / ciudad', { opt: 1 })}${F('cfg', cfg, 'entidad.depto', 'Departamento', { opt: 1 })}</div>
      <label>Logo del municipio <small>(opcional)</small><input type="file" id="logo" accept="image/*"></label>${cfg.logo ? `<img src="${cfg.logo}" style="height:60px;margin-top:.5rem"> <button class="btn min mal" id="qlogo">Quitar</button>` : ''}
      <h2>Firmas que salen en los documentos</h2>
      ${F('cfg', cfg, 'autoridad.nombre', 'Autoridad a quien se dirige el informe', { ph: 'Nombre' })}${F('cfg', cfg, 'autoridad.cargo', 'Cargo', { ph: 'Ej.: Alcalde Municipal' })}
      ${F('cfg', cfg, 'financiero.nombre', 'Responsable Administrativo-Financiero', { ph: 'Nombre' })}${F('cfg', cfg, 'financiero.cargo', 'Cargo', { ph: 'Ej.: Director Administrativo Financiero' })}
      <h2>Plazos para descargar <small style="font-weight:400">(días hábiles)</small></h2>
      <div class="row">${F('cfg', cfg, 'plazos.viaticos', 'Viáticos', { type: 'number' })}${F('cfg', cfg, 'plazos.avance', 'Fondo en avance', { type: 'number' })}</div>${F('cfg', cfg, 'plazos.rotativo', 'Fondo rotativo', { type: 'number' })}
      <h2>Escala de viáticos (Bs por día)</h2>
      <div class="aviso">Los montos que aparecen son <b>de ejemplo</b>. Pida a Administración la escala aprobada por su municipio, escríbala aquí y active la casilla de confirmación.</div>
      <table class="tabla"><tr><th>Categoría</th><th>Mismo depto.</th><th>Otro depto.</th></tr>${e.cats.map((c, i) => `<tr><td><input data-c="cfg" data-f="escala.cats.${i}.n" value="${esc(c.n)}"></td><td><input data-c="cfg" data-f="escala.cats.${i}.a" type="number" inputmode="decimal" value="${c.a}"></td><td><input data-c="cfg" data-f="escala.cats.${i}.b" type="number" inputmode="decimal" value="${c.b}"></td></tr>`).join('')}</table>
      <div class="row">${F('cfg', cfg, 'escala.ultimoDia', '% del día de retorno', { type: 'number' })}${F('cfg', cfg, 'escala.sinPernocte', '% si no pernocta', { type: 'number' })}</div>
      <label style="display:flex;gap:.6rem;align-items:center;font-weight:600"><input type="checkbox" data-c="cfg" data-f="escala.confirmada" style="width:26px;min-height:26px" ${e.confirmada ? 'checked' : ''}> Confirmo que esta escala es la vigente en mi municipio</label>
      <h2>Copia de seguridad</h2><p class="hint">Los datos se guardan solo en este teléfono. Haga una copia de vez en cuando.</p>
      <button class="btn sec" id="exp" style="margin-bottom:.6rem">⬇️ Guardar copia de seguridad</button>
      <button class="btn sec" id="imp" style="margin-bottom:.6rem">⬆️ Restaurar copia</button><input type="file" id="fimp" accept=".json" hidden>
      <button class="btn mal" id="borrar">Borrar todos los datos de este teléfono</button>
      <p class="hint" style="margin-top:1.5rem">Descargos Municipales · funciona sin internet · Los comprobantes no salen de su teléfono.</p>`;
    enlazar(app, { cfg });
    $('#logo').onchange = async ev => { const f = ev.target.files[0]; if (!f) return; const u = await U.cargarImagen(f); const c = document.createElement('canvas'), k = Math.min(1, 300 / Math.max(u.w, u.h)); c.width = u.w * k; c.height = u.h * k; const x = c.getContext('2d'); x.drawImage(u.original, 0, 0, c.width, c.height); cfg.logo = c.toDataURL('image/png'); cfg.logoRel = c.width / c.height; guardarCfg(cfg); vAjustes(); };
    const q = $('#qlogo'); if (q) q.onclick = () => { cfg.logo = null; guardarCfg(cfg); vAjustes(); };
    $('#exp').onclick = async () => U.descargar(new Blob([JSON.stringify({ v: 1, cfg, descargos: await DB.all() })], { type: 'application/json' }), `respaldo-descargos-${U.hoy()}.json`);
    $('#imp').onclick = () => $('#fimp').click();
    $('#fimp').onchange = async ev => { try { const j = JSON.parse(await ev.target.files[0].text()); if (j.cfg) { Object.assign(cfg, j.cfg); guardarCfg(cfg); } for (const d of j.descargos || []) await DB.put(d); toast('Copia restaurada ✔'); vAjustes(); } catch (e) { toast('Archivo no válido'); } };
    $('#borrar').onclick = async () => { if (confirm('Se borrarán TODOS los descargos y ajustes de este teléfono. ¿Seguro?') && confirm('Esta acción no se puede deshacer. ¿Borrar todo?')) { await DB.clear(); localStorage.removeItem(CFGKEY); location.href = location.pathname; } };
  }

  // ------------------------------------------------------------------ RUTAS Y EVENTOS
  function ruta() {
    if (dlg.open) dlg.close();
    const p = (location.hash.slice(1) || '/').split('/').filter(Boolean);
    if (p[0] === 'nuevo') return nuevo(p[1]); if (p[0] === 'd') return vDescargo(p[1], +p[2] || 1); if (p[0] === 'ajustes') return vAjustes(); vHome();
  }
  document.addEventListener('click', async e => {
    const t = e.target.closest('[data-ir],[data-nuevo],[data-abrir],[data-borrar]'); if (!t) return;
    if (t.dataset.ir) ir(t.dataset.ir); else if (t.dataset.nuevo) ir('/nuevo/' + t.dataset.nuevo); else if (t.dataset.abrir) ir(`/d/${t.dataset.abrir}/1`);
    else if (t.hasAttribute('data-borrar') && cur && confirm('¿Eliminar este descargo completo?')) { await DB.del(cur.id); cur = null; ir('/'); }
  });
  addEventListener('hashchange', ruta);
  addEventListener('beforeinstallprompt', e => { e.preventDefault(); instalar = e; if (!location.hash || location.hash === '#/') vHome(); });
  if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => { });
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist();
  ruta();
  window.__app = { cfg, get cur() { return cur; } };
})();
