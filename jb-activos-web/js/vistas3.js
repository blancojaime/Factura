import { S, cfg, L, validarLongitudes, edificio, ambiente, auxiliar, fmtCodigo, numeroDoc, NOMBRE_DOC, crearDoc, registrarIngreso, registrarSalida, recepcionarActivos, porRecepcionar, faltanteRecepcion, calcularKardex, puedeAlmacen, esAdmin, rol, marcarEntrega } from './dominio.js';
import { ROLES, uuid } from './datos.js';
import { esc, $, $$, modal, toast, seguro, confirmar, opts, val, abrirArchivo, ctx, fechaHora, hayModal } from './ui.js';
import { selEdif, selAmb, elegirAux } from './vistas1.js';
import { pdfDocAlmacen, pdfKardex } from './pdf.js';
import { exportarExcel, exportarZip, importarPaquete, descargarPlantillaCatalogo } from './intercambio.js';

const n2 = (v) => Number(v || 0).toLocaleString('es-BO', { minimumFractionDigits: 2 });
// ───────────── Unidad de Activos Fijos ─────────────
export function vistaAlmacen(root) {
  if (!puedeAlmacen()) { root.innerHTML = '<div class="card">El módulo de la Unidad de Activos Fijos no está activo o su usuario no tiene permiso. El administrador lo activa en Configuración → Unidad AF.</div>'; return; }
  const st = ctx.estado; const tab = st.al || 'rec';
  const tabs = [['rec', '1 · Recepción'], ['alm', '2 · En almacén'], ['kar', '3 · Kardex'], ['doc', '4 · Documentos']];
  const cab = `<div class="card"><h2>Unidad de Activos Fijos</h2><div class="fila">${tabs.map(([k, t]) => `<button class="${k === tab ? '' : 'sec'}" data-t="${k}">${t}</button>`).join('')}</div></div>`;
  let cuerpo = '';
  const actas = S.docs_almacen.filter((d) => d.tipo === 'ACTA_PROV').sort((a, b) => b.fecha.localeCompare(a.fecha));
  if (tab === 'rec') { st.recSel = st.recSel || new Set(); const pr = porRecepcionar(); cuerpo = `<div class="card"><p class="mini">Los activos nuevos (de la consultoría y de compras posteriores) se inventarían, codifican y se completa su ficha técnica con fotos; en su ficha se marca la situación <b>«Nueva adquisición»</b>. Cuando están listos aparecen aquí: seleccione y se genera el <b>Acta de Conformidad</b> y el <b>Formulario de Ingreso a Almacenes</b> con el código ya asignado; el movimiento queda en el <b>Kardex</b>.</p></div><div class="card"><h3>Por recepcionar <span class="badge">${pr.length}</span></h3>${pr.length ? `<table>${pr.map((a) => { const f = faltanteRecepcion(a); return `<tr><td style="width:30px"><input type="checkbox" data-r="${a.id}" ${f ? 'disabled' : ''} ${st.recSel.has(a.id) ? 'checked' : ''}></td><td class="cod">${fmtCodigo(a)}</td><td>${esc(a.descripcion)}</td><td>${f ? `<span class="badge na">${f}</span>` : '<span class="badge">Listo para conformidad</span>'}</td></tr>`; }).join('')}</table>` : '<p class="mini">No hay activos nuevos pendientes. En la ficha (o al codificar) marque «Nueva adquisición».</p>'}<div class="fila" style="margin-top:8px"><button id="recep" ${st.recSel.size ? '' : 'disabled'}>Recepcionar (${st.recSel.size})</button><button id="nActa" class="sec auto">Acta directa (activos aún sin codificar)</button></div></div>
    <div class="card tbl"><h3 style="padding:8px 10px 0">Actas registradas</h3><table><tr><th>Acta</th><th>Proveedor</th><th>Fecha</th><th>Ítems</th><th>Situación</th><th></th></tr>${actas.map((a) => `<tr><td class="cod">${numeroDoc(a)}</td><td>${esc(a.datos.proveedor)}</td><td>${new Date(a.fecha).toLocaleDateString('es-BO')}</td><td>${a.items.reduce((s, i) => s + Number(i.cantidad), 0)}</td><td>${a.datos.ingresada ? `<span class="badge">Ingresada ${esc(a.datos.ingreso_num || '')}</span>` : '<span class="badge na">Pendiente de ingreso</span>'}</td><td style="white-space:nowrap"><button class="pq sec" data-pdf="${a.id}">PDF</button> ${a.datos.ingresada ? '' : `<button class="pq" data-ing="${a.id}">Registrar ingreso</button> <button class="pq rj" data-del="${a.id}">🗑</button>`}</td></tr>`).join('') || '<tr><td colspan="6">Aún no hay actas.</td></tr>'}</table></div>`; }
  else if (tab === 'alm') {
    const l = S.activos.filter((a) => a.situacion === 'EN_ALMACEN' && !a.anulado); st.alSel = st.alSel || new Set();
    cuerpo = `<div class="card"><button id="entregar" ${st.alSel.size ? '' : 'disabled'}>Entregar (${st.alSel.size})</button> <span class="mini">Marque los activos que salen de almacén.</span></div><div class="card tbl"><table>${l.map((a) => `<tr><td style="width:30px"><input type="checkbox" data-s="${a.id}" ${st.alSel.has(a.id) ? 'checked' : ''}></td><td class="cod">${fmtCodigo(a)}</td><td>${esc(a.descripcion)} <span class="mini">${esc(a.marca)}</span></td><td>${esc((ambiente(a.cod_edif, a.cod_amb) || {}).des_ambiente)}</td></tr>`).join('') || '<tr><td>No hay activos en almacén. Registre un acta y su ingreso.</td></tr>'}</table></div>`;
  } else if (tab === 'kar') {
    const kx = calcularKardex();
    cuerpo = `<div class="card"><div class="fila"><div><h3 style="margin:0">Kardex por auxiliar contable</h3><p class="mini">Control de cantidades y valores: se alimenta con los ingresos a almacén y las salidas a las unidades solicitantes.</p></div><button class="auto" id="kxPdf">📄 Kardex (PDF)</button></div></div>${kx.map((k) => `<div class="card tbl"><h3 style="padding:8px 10px 0">${esc(k.codigo)} · ${esc(k.des_aux)} <span class="badge">saldo ${k.saldo}</span> <span class="mini">entradas ${k.entradas} · salidas ${k.salidas} · Bs ${n2(k.saldoValor)}</span></h3><table><tr><th>Fecha</th><th>Documento</th><th>Detalle</th><th>Entra</th><th>Sale</th><th>Saldo</th><th>Saldo Bs</th></tr>${k.movs.map((m) => `<tr><td>${new Date(m.fecha).toLocaleDateString('es-BO')}</td><td class="cod">${esc(m.documento)}</td><td>${esc(m.detalle)}<div class="mini">${esc(m.codigos.join(', '))}</div></td><td>${m.ingreso ? m.cantidad : ''}</td><td>${m.ingreso ? '' : m.cantidad}</td><td><b>${m.saldo}</b></td><td>${n2(m.saldoValor)}</td></tr>`).join('')}</table></div>`).join('') || '<div class="card">Sin movimientos todavía. Recepcione activos para generar los primeros ingresos.</div>'}`;
  } else cuerpo = `<div class="card tbl"><table><tr><th>Documento</th><th>Tipo</th><th>Fecha</th><th></th></tr>${[...S.docs_almacen].sort((a, b) => b.fecha.localeCompare(a.fecha)).map((d) => `<tr><td class="cod">${numeroDoc(d)}</td><td>${NOMBRE_DOC[d.tipo]}</td><td>${fechaHora(d.fecha)}</td><td><button class="pq sec" data-pdf="${d.id}">PDF</button></td></tr>`).join('') || '<tr><td colspan="4">Aún no hay documentos.</td></tr>'}</table></div>`;
  root.innerHTML = cab + cuerpo;
  $$('[data-t]', root).forEach((b) => b.onclick = () => { st.al = b.dataset.t; vistaAlmacen(root); });
  $$('[data-pdf]', root).forEach((b) => b.onclick = () => seguro(() => pdfDocAlmacen(S.docs_almacen.find((d) => d.id === b.dataset.pdf))));
  $('#nActa', root)?.addEventListener('click', () => formActa());
  $('#kxPdf', root)?.addEventListener('click', () => seguro(() => pdfKardex(calcularKardex())));
  $$('[data-r]', root).forEach((c) => c.onchange = () => { c.checked ? st.recSel.add(c.dataset.r) : st.recSel.delete(c.dataset.r); vistaAlmacen(root); });
  $('#recep', root)?.addEventListener('click', () => formRecepcion([...st.recSel]));
  $$('[data-ing]', root).forEach((b) => b.onclick = () => dialogoIngreso(S.docs_almacen.find((d) => d.id === b.dataset.ing)));
  $$('[data-del]', root).forEach((b) => b.onclick = () => seguro(async () => { if (await confirmar('¿Eliminar el acta?', 'Eliminar', 'rj')) { await S.be.borrar('docs_almacen', b.dataset.del); S.docs_almacen = S.docs_almacen.filter((d) => d.id !== b.dataset.del); ctx.redibujar(); } }));
  $$('[data-s]', root).forEach((c) => c.onchange = () => { c.checked ? st.alSel.add(c.dataset.s) : st.alSel.delete(c.dataset.s); vistaAlmacen(root); });
  $('#entregar', root)?.addEventListener('click', () => dialogoSalida([...st.alSel]));
}
function formRecepcion(ids) {
  const m = modal(`Recepción de ${ids.length} activo(s)`, `<p class="mini">Se generan el Acta de Conformidad y el Formulario de Ingreso a Almacenes con el código ya asignado. Los activos quedan EN ALMACÉN y se registran en el Kardex.</p>
  <div class="fila"><div style="flex:2"><label>Proveedor *</label><input id="p_prov"></div><div><label>NIT</label><input id="p_nit"></div></div>
  <div class="fila"><div><label>Documento de respaldo</label><select id="p_dt">${opts(['ORDEN DE COMPRA', 'CONTRATO', 'FACTURA', 'NOTA DE REMISIÓN', 'DONACIÓN'].map((x) => [x, x]))}</select></div><div><label>N.º</label><input id="p_dn"></div><div><label>Fecha de entrega</label><input type="date" id="p_fe" value="${new Date().toISOString().slice(0, 10)}"></div></div>
  <div class="fila"><div><label>Unidad solicitante</label><input id="p_un"></div><div><label>Lugar de entrega</label><input id="p_lu"></div></div>
  <div class="fila"><div style="flex:2"><label>Entrega (nombre del proveedor)</label><input id="p_en"></div><div><label>C.I.</label><input id="p_ci"></div></div>
  <div class="sec-t">Comisión de recepción</div>${[1, 2, 3].map((i) => `<div class="fila"><div style="flex:2"><input id="p_cn${i}" placeholder="Nombre"></div><div><input id="p_cc${i}" placeholder="Cargo"></div></div>`).join('')}
  <label>Observaciones</label><textarea id="p_ob"></textarea>`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Generar acta e ingreso', fn: async (el) => {
    const r = await recepcionarActivos(ids, { proveedor: val('p_prov', el), nit: val('p_nit', el), doc_tipo: val('p_dt', el), doc_num: val('p_dn', el), fecha_entrega: val('p_fe', el), unidad: val('p_un', el), lugar: val('p_lu', el), entrega_nombre: val('p_en', el), entrega_ci: val('p_ci', el), obs: val('p_ob', el),
      comision: [1, 2, 3].map((i) => ({ nombre: val('p_cn' + i, el), cargo: val('p_cc' + i, el) })).filter((x) => x.nombre) });
    ctx.estado.recSel = new Set(); toast(`${r.n} activo(s) ingresaron al almacén y figuran en el Kardex`); await pdfDocAlmacen(r.acta); setTimeout(() => pdfDocAlmacen(r.ingreso), 800); ctx.redibujar();
  } }]);
  void m;
}
function formActa() {
  const items = []; const c = cfg();
  const m = modal('Acta de conformidad (proveedor)', `<div class="fila"><div style="flex:2"><label>Proveedor *</label><input id="p_prov"></div><div><label>NIT</label><input id="p_nit"></div></div>
  <div class="fila"><div><label>Documento de respaldo</label><select id="p_dt">${opts(['ORDEN DE COMPRA', 'CONTRATO', 'FACTURA', 'NOTA DE REMISIÓN', 'DONACIÓN'].map((x) => [x, x]))}</select></div><div><label>N.º</label><input id="p_dn"></div><div><label>Fecha de entrega</label><input type="date" id="p_fe" value="${new Date().toISOString().slice(0, 10)}"></div></div>
  <div class="fila"><div><label>Unidad solicitante</label><input id="p_un"></div><div><label>Lugar de entrega</label><input id="p_lu"></div></div>
  <div class="fila"><div style="flex:2"><label>Entrega (nombre del proveedor)</label><input id="p_en"></div><div><label>C.I.</label><input id="p_ci"></div></div>
  <div class="sec-t">Comisión de recepción</div>${[1, 2, 3].map((i) => `<div class="fila"><div style="flex:2"><input id="p_cn${i}" placeholder="Nombre"></div><div><input id="p_cc${i}" placeholder="Cargo"></div></div>`).join('')}
  <div class="fila" style="margin-top:12px"><h3 style="flex:1;margin:0">Activos recibidos</h3><button type="button" class="auto" id="p_add">+ Agregar</button></div><div id="p_it"></div><label>Observaciones</label><textarea id="p_ob"></textarea>`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Guardar acta y generar PDF', fn: async (el) => {
    if (!val('p_prov', el)) throw new Error('Escriba el proveedor.'); if (!items.length) throw new Error('Agregue al menos un activo.');
    const d = await crearDoc('ACTA_PROV', { proveedor: val('p_prov', el), nit: val('p_nit', el), doc_tipo: val('p_dt', el), doc_num: val('p_dn', el), fecha_entrega: val('p_fe', el), unidad: val('p_un', el), lugar: val('p_lu', el), entrega_nombre: val('p_en', el), entrega_ci: val('p_ci', el), obs: val('p_ob', el),
      comision: [1, 2, 3].map((i) => ({ nombre: val('p_cn' + i, el), cargo: val('p_cc' + i, el) })).filter((x) => x.nombre) }, items);
    toast(`Acta ${numeroDoc(d)} registrada`); await pdfDocAlmacen(d); ctx.redibujar();
  } }]);
  const pintar = () => { $('#p_it', m.el).innerHTML = `<table>${items.map((it, i) => `<tr><td>${it.cantidad} × ${esc(it.descripcion)}<div class="mini">${esc((auxiliar(it.cod_cta, it.cod_aux) || {}).des_auxiliar)} · ${esc([it.marca, it.modelo].join(' '))} · Bs ${n2(it.costo)} c/u</div></td><td style="width:40px"><button class="pq rj" data-q="${i}">✕</button></td></tr>`).join('')}</table>${items.length ? `<b>Total: Bs ${n2(items.reduce((s, i) => s + i.cantidad * i.costo, 0))}</b>` : ''}`; $$('[data-q]', m.el).forEach((b) => b.onclick = () => { items.splice(b.dataset.q, 1); pintar(); }); };
  $('#p_add', m.el).onclick = () => elegirAux((cc, cx) => { const x = auxiliar(cc, cx);
    modal(x.des_auxiliar, `<label>Descripción / característica</label><input id="i_d" value="${esc(x.des_auxiliar)}"><div class="fila"><div><label>Marca</label><input id="i_m"></div><div><label>Modelo</label><input id="i_o"></div></div><div class="fila"><div><label>Cantidad</label><input id="i_c" type="number" min="1" value="1"></div><div><label>Costo unitario (Bs)</label><input id="i_k" inputmode="decimal"></div></div>`,
      [{ t: 'Cancelar', cls: 'sec' }, { t: 'Aceptar', fn: (e2) => { const cant = parseInt(val('i_c', e2), 10); if (!(cant > 0)) throw new Error('Cantidad inválida.'); items.push({ cod_cta: cc, cod_aux: cx, descripcion: val('i_d', e2), marca: val('i_m', e2), modelo: val('i_o', e2), cantidad: cant, costo: Number(val('i_k', e2).replace(',', '.')) || 0 }); pintar(); } }]); });
  pintar(); void c;
}
function dialogoIngreso(acta) {
  const c = cfg(); const ce = c.almacen_cod_edif || (S.edificios[0] || {}).cod_edif || '';
  const m = modal(`Ingreso a almacén · ${numeroDoc(acta)}`, `<p>Elija el edificio y ambiente donde quedan codificados los activos mientras estén en almacén.</p><label>Edificio</label>${selEdif('g_e', ce, '— elija —')}<label>Ambiente</label>${selAmb('g_m', ce, c.almacen_cod_amb || '', '— elija —')}`,
    [{ t: 'Cancelar', cls: 'sec' }, { t: 'Registrar ingreso', fn: async (el) => { if (!val('g_e', el) || !val('g_m', el)) throw new Error('Elija edificio y ambiente.'); const r = await registrarIngreso(acta, val('g_e', el), val('g_m', el)); toast(`${r.creados.length} activos codificados en almacén`); await pdfDocAlmacen(r.doc); ctx.estado.recien = r.creados.map((a) => a.id); ctx.estado.et = null; ctx.redibujar(); } }]);
  $('#g_e', m.el).onchange = (e) => { $('#g_m', m.el).outerHTML = selAmb('g_m', e.target.value, '', '— elija —'); };
}
function dialogoSalida(ids) {
  const m = modal(`Entrega de ${ids.length} activo(s)`, `<p class="mini">Se generan el Formulario de Salida de Almacén y el Acta de Conformidad de Entrega a la unidad solicitante. Si el destino es otro ambiente, los activos se recodifican (reimprima los stickers).</p>
  <label>Unidad solicitante *</label><input id="s_un"><label>N.º / referencia de la solicitud</label><input id="s_so"><div class="fila"><div><label>Recibe (nombre) *</label><input id="s_re"></div><div><label>Cargo</label><input id="s_ca"></div></div>
  <div class="fila"><div><label>Destino: edificio *</label>${selEdif('s_e', '', '— elija —')}</div><div><label>Ambiente *</label><select id="s_m"></select></div></div><label>Observaciones</label><textarea id="s_ob"></textarea>`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Registrar salida y generar documentos', fn: async (el) => {
    if (!val('s_un', el) || !val('s_re', el) || !val('s_e', el) || !val('s_m', el)) throw new Error('Complete unidad, quien recibe y destino.');
    const r = await registrarSalida(ids, { unidad: val('s_un', el), solicitud: val('s_so', el), recibe: val('s_re', el), cargo: val('s_ca', el), cod_edif: val('s_e', el), cod_amb: val('s_m', el), obs: val('s_ob', el) });
    ctx.estado.alSel = new Set(); toast(`Generados ${numeroDoc(r.salida)} y ${numeroDoc(r.acta)}`); await pdfDocAlmacen(r.salida); setTimeout(() => pdfDocAlmacen(r.acta), 800); ctx.redibujar();
  } }]);
  $('#s_e', m.el).onchange = (e) => { $('#s_m', m.el).innerHTML = opts(S.ambientes.filter((x) => x.cod_edif === e.target.value).map((x) => [x.cod_amb, `${x.cod_amb} · ${x.des_ambiente}`]), '', '— elija —'); };
}

// ───────────── Intercambio con la app móvil ─────────────
export function vistaIntercambio(root) {
  const st = ctx.estado; st.ix = st.ix || { ce: '' }; const ce = st.ix.ce; const ambs = S.ambientes.filter((m) => m.cod_edif === ce);
  root.innerHTML = `<div class="card"><h2>Intercambio con la aplicación móvil y respaldos</h2><p class="mini">Use el MISMO formato de paquetes (ZIP con <code>inventario.xlsx</code> y <code>fotos/</code>) que la app JB-Activos del celular: así puede enviar trabajo a quienes salen sin internet y recibir lo que hicieron.</p></div>
  <div class="card"><h3>Importar paquetes</h3><p class="mini">Paquetes de resultados de la app móvil (ZIP) o un Excel exportado. Se fusionan por código: no se duplican, y si un código ya existe con otro activo se informa como conflicto.</p><button id="x_imp">⬆ Importar ZIP / Excel</button><div id="x_res"></div></div>
  <div class="card"><h3>Paquete de trabajo rápido para la app móvil (un edificio)</h3><p class="mini">Para repartir el trabajo con fechas, instrucciones y orden de trabajo por inventariador use <a href="#/plan"><b>🗓 Planificación</b></a>. Aquí puede crear al instante un paquete simple: edificio + ambientes + catálogo + configuración, sin activos.</p>
  <label>Edificio</label>${selEdif('x_e', ce, '— elija —')}<div id="x_a">${ambs.map((m) => `<label style="display:inline-block;margin-right:12px"><input type="checkbox" data-a="${m.cod_amb}" checked> ${m.cod_amb} ${esc(m.des_ambiente)}</label>`).join('')}</div>
  <div class="fila" style="margin-top:8px"><button class="auto" id="x_tra" ${ce ? '' : 'disabled'}>Crear paquete de trabajo</button><button class="auto sec" id="x_res2" ${ce ? '' : 'disabled'}>Paquete de resultados del edificio</button></div></div>
  <div class="card"><h3>Exportar todo</h3><p class="mini"><b>Continuidad tras la consultoría:</b> al concluir, exporte el <b>ZIP con Excel + fotos</b> y cárguelo en la app móvil (<i>7 · Paquetes → Cargar base de la web</i>) de quien seguirá codificando las nuevas adquisiciones: conserva todos los códigos, fichas y fotos y la numeración continúa sin repetirse.</p><div class="fila"><button class="auto" id="x_xl">Excel (inventario completo)</button><button class="auto sec" id="x_zip">ZIP con Excel + fotos (base completa)</button><button class="auto sec" id="x_pl">Plantilla del catálogo</button></div><p class="mini" id="x_pr"></p></div>`;
  $('#x_e', root).onchange = (e) => { st.ix.ce = e.target.value; vistaIntercambio(root); };
  $('#x_imp', root).onclick = () => seguro(async () => {
    const fs = await abrirArchivo('.zip,.xlsx', true); if (!fs.length) return; const out = []; const caja = $('#x_res', root);
    for (const f of fs) {
      caja.innerHTML = `<p>Importando ${esc(f.name)}…</p>`;
      try { const r = await importarPaquete(f, (t) => { caja.innerHTML = `<p>${esc(f.name)}: ${esc(t)}</p>`; }); const t = await marcarEntrega(r.meta, r, f.name); out.push({ n: f.name, r, t }); }
      catch (e) { out.push({ n: f.name, error: e.message }); }
    }
    const pintar = () => {
      caja.innerHTML = out.map(({ n, r, t, error }, i) => error ? `<div class="aviso"><b>${esc(n)}</b><br><span style="color:#c62828">✘ ${esc(error)}</span></div>` : `<div class="aviso"><b>${esc(n)}</b>${r.meta.codInv ? ` · inventariador <b>${esc(r.meta.codInv)}</b>${r.meta.nombreInv ? ' ' + esc(r.meta.nombreInv) : ''}` : ''}<br>Activos nuevos: <b>${r.nuevos}</b> · Sin cambios: ${r.sinCambios} · Actualizados: ${r.actualizados} · Fotos: ${r.fotos}<br>Nuevos edificios ${r.edificios}, ambientes ${r.ambientes}, cuentas ${r.cuentas}, auxiliares ${r.auxiliares}
      ${t ? `<br>✔ La asignación de <b>${esc(t.nombre)}</b> (${esc(t.cod_inv)}) pasó a «Resultados recibidos».` : ''}
      ${r.avisos.length ? `<br><b>Avisos (${r.avisos.length}):</b> ${r.avisos.slice(0, 10).map(esc).join('; ')}` : ''}
      ${r.conflictos.length ? `<br><b style="color:#c62828">⚠ Conflictos (${r.conflictos.length}) — no se importaron:</b> ${r.conflictos.slice(0, 12).map(esc).join('; ')}<br><button class="pq" data-res="${i}">Resolver: asignarles un correlativo libre (sus stickers deberán reimprimirse)</button>` : ''}${r.errores.length ? `<br><b>Errores (${r.errores.length}):</b> ${r.errores.slice(0, 12).map(esc).join('; ')}` : ''}</div>`).join('');
      $$('[data-res]', caja).forEach((b) => b.onclick = () => seguro(async () => {
        const { r } = out[Number(b.dataset.res)]; const h = await r.resolver(); toast(`${h.length} activo(s) recodificados`);
        modal('Activos recodificados', `<p class="mini">Reimprima sus stickers desde «Stickers» (quedaron como no impresos).</p><div class="aviso">${h.map(esc).join('<br>')}</div>`, [{ t: 'Cerrar' }]); pintar();
      }));
    };
    pintar(); toast('Importación terminada');
  });
  $('#x_tra', root).onclick = () => seguro(() => exportarZip({ codEdif: ce, ambs: new Set($$('[data-a]', root).filter((c) => c.checked).map((c) => c.dataset.a)), incluirActivos: false, incluirFotos: false, prefijo: 'trabajo' }, (t) => { $('#x_pr', root).textContent = t; }));
  $('#x_res2', root).onclick = () => seguro(() => exportarZip({ codEdif: ce, prefijo: 'resultados' }, (t) => { $('#x_pr', root).textContent = t; }));
  $('#x_xl', root).onclick = () => seguro(exportarExcel); $('#x_zip', root).onclick = () => seguro(() => exportarZip({}, (t) => { $('#x_pr', root).textContent = t; })); $('#x_pl', root).onclick = descargarPlantillaCatalogo;
}

// ───────────── Configuración ─────────────
export function vistaConfig(root) {
  const st = ctx.estado; const tab = st.cf || (esAdmin() ? 'ent' : 'con'); const c = cfg();
  const tabs = [...(esAdmin() ? [['ent', 'Entidad'], ['cod', 'Codificación'], ['una', 'Unidad AF'], ['usu', 'Usuarios']] : []), ['con', 'Conexión y cuenta']];
  root.innerHTML = `<div class="card"><h2>Configuración</h2><div class="fila">${tabs.map(([k, t]) => `<button class="${k === tab ? '' : 'sec'}" data-t="${k}">${t}</button>`).join('')}</div></div><div id="cfcuerpo"></div>`;
  $$('[data-t]', root).forEach((b) => b.onclick = () => { st.cf = b.dataset.t; vistaConfig(root); });
  const cu = $('#cfcuerpo', root);
  // Lo escrito y los archivos elegidos se conservan aunque la pantalla se redibuje o se cambie de pestaña.
  const borr = st.draft || (st.draft = {}); const archivos = st.archivos || (st.archivos = {});
  const fijar = () => {
    $$('input:not([type=file]):not([type=checkbox]), textarea', cu).forEach((e) => {
      if (!e.id) return; if (e.id in borr) e.value = borr[e.id];
      e.addEventListener('input', () => { borr[e.id] = e.value; ctx.sucio = true; });
    });
    $$('input[type=checkbox]', cu).forEach((e) => { if (!e.id) return; if (e.id in borr) e.checked = borr[e.id]; e.addEventListener('change', () => { borr[e.id] = e.checked; ctx.sucio = true; }); });
  };
  const limpiar = () => { $$('[id]', cu).forEach((e) => { delete borr[e.id]; delete archivos[e.id]; }); ctx.sucio = false; };
  const guardar = async (cambios) => { const n = { ...S.cfg, ...cambios }; await S.be.setConfig(n); S.cfg = n; limpiar(); toast('Configuración guardada'); };
  const inp = (id, et, k, extra = '') => `<div><label>${et}</label><input id="${id}" value="${esc(c[k] ?? '')}" ${extra}></div>`;
  if (tab === 'ent') {
    cu.innerHTML = `<div class="card"><div class="fila">${inp('c_nom', 'Nombre de la entidad', 'nombre')}${inp('c_sig', 'Sigla', 'sigla')}</div><div class="fila">${inp('c_eje', 'Empresa ejecutora', 'ejecutora')}${inp('c_tit', 'Título del servicio', 'titulo_servicio')}</div>
    <div class="fila">${inp('c_pd', 'Pie: dirección', 'pie_direccion')}${inp('c_pe', 'Pie: correo', 'pie_email')}${inp('c_pc', 'Pie: celular', 'pie_celular')}</div>
    <div class="fila"><div><label>Logo de la entidad (PNG/JPG)</label><input type="file" id="c_lg" accept="image/*"><img id="pv_lg" class="pvlogo" alt="Vista previa del logo"><div class="mini" id="m_lg">${c.logo ? 'Logo cargado (se reemplaza si elige otro archivo).' : 'Sin logo'}</div></div><div><label>Logo de la empresa ejecutora</label><input type="file" id="c_lge" accept="image/*"><img id="pv_lge" class="pvlogo" alt="Vista previa del logo"><div class="mini" id="m_lge">${c.logo_ejecutora ? 'Cargado (se reemplaza si elige otro archivo).' : 'Sin logo'}</div></div></div>
    <div class="fila">${inp('c_cols', 'Etiquetas: columnas por hoja', 'etiqueta_cols', 'type=number')}${inp('c_fil', 'Etiquetas: filas por hoja', 'etiqueta_filas', 'type=number')}</div><button id="c_g" style="margin-top:10px">Guardar entidad</button></div>`;
    fijar();
    const vista = async (id, pv, ruta) => { const el = $('#' + pv, cu); const f = archivos[id]; if (f) { el.src = URL.createObjectURL(f); el.style.display = 'block'; } else if (ruta) { const u = await S.be.urlFoto(ruta); if (u) { el.src = u; el.style.display = 'block'; } } };
    for (const [id, pv, k, mm] of [['c_lg', 'pv_lg', 'logo', 'm_lg'], ['c_lge', 'pv_lge', 'logo_ejecutora', 'm_lge']]) {
      $('#' + id, cu).onchange = (e) => { const f = e.target.files[0]; if (f) { archivos[id] = f; ctx.sucio = true; $('#' + mm, cu).textContent = `Seleccionado: ${f.name}. Pulse «Guardar entidad» para cargarlo.`; } vista(id, pv, c[k]); };
      if (archivos[id]) $('#' + mm, cu).textContent = `Seleccionado: ${archivos[id].name}. Pulse «Guardar entidad» para cargarlo.`;
      vista(id, pv, c[k]);
    }
    $('#c_g', cu).onclick = () => seguro(async () => {
      const sube = async (id, clave) => { const f = archivos[id] || $('#' + id, cu).files[0]; if (!f) return {}; const ruta = `config/${clave}_${Date.now().toString(36)}.${f.type.includes('png') ? 'png' : 'jpg'}`; await S.be.subirFoto(ruta, f); return { [clave]: ruta }; };
      await guardar({ nombre: val('c_nom', cu), sigla: val('c_sig', cu), ejecutora: val('c_eje', cu), titulo_servicio: val('c_tit', cu), pie_direccion: val('c_pd', cu), pie_email: val('c_pe', cu), pie_celular: val('c_pc', cu), etiqueta_cols: val('c_cols', cu), etiqueta_filas: val('c_fil', cu), ...(await sube('c_lg', 'logo')), ...(await sube('c_lge', 'logo_ejecutora')) }); ctx.redibujar();
    });
  } else if (tab === 'cod') {
    const ks = [['len_edif', 'Edificio'], ['len_amb', 'Ambiente'], ['len_cta', 'Cuenta (parte del aux. contable)'], ['len_aux', 'Auxiliar (parte del aux. contable)'], ['len_corr', 'Correlativo']];
    cu.innerHTML = `<div class="card"><p>El código impreso lleva 3 guiones y no puede pasar de 15 caracteres (máx. 12 dígitos). La cuenta y el auxiliar contable van unidos, sin punto. Ejemplo con 3-2-2+3-2: <b class="cod">025-02-35021-01</b>.</p><div class="fila">${ks.map(([k, t]) => `<div><label>${t}</label><input type="number" min="1" max="9" id="${k}" value="${c[k]}"></div>`).join('')}</div><p id="c_tot" class="cod"></p>${S.activos.length ? '<div class="aviso">Ya hay activos codificados: cambiar las longitudes NO modifica los códigos existentes. Hágalo solo antes de empezar y use la misma configuración en la app móvil.</div>' : ''}<button id="c_g">Guardar</button></div>`;
    const tot = () => { const o = Object.fromEntries(ks.map(([k]) => [k, Number(val(k, cu))])); const e = validarLongitudes(o); const t = ks.reduce((s, [k]) => s + o[k], 0); $('#c_tot', cu).innerHTML = e ? `<span style="color:#c62828">${esc(e)}</span>` : `Total ${t} dígitos + 3 separadores = ${t + 3} caracteres ✔`; return e || o; };
    fijar(); ks.forEach(([k]) => { $('#' + k, cu).addEventListener('input', tot); }); tot();
    $('#c_g', cu).onclick = () => seguro(async () => { const o = tot(); if (typeof o === 'string') throw new Error(o); await guardar(o); });
  } else if (tab === 'una') {
    cu.innerHTML = `<div class="card"><label><input type="checkbox" id="u_mod" ${c.modulo_almacen === '1' ? 'checked' : ''}> Activar el módulo de la Unidad de Activos Fijos (almacén)</label><div class="fila">${inp('u_un', 'Nombre de la unidad', 'unidad_af')}${inp('u_je', 'Responsable (firma de entrega)', 'jefe_unidad_af')}${inp('u_ca', 'Cargo', 'cargo_jefe_unidad_af')}</div>
    <div class="fila"><div><label>Edificio de almacén (predeterminado)</label>${selEdif('u_e', c.almacen_cod_edif, '—')}</div><div><label>Ambiente de almacén</label>${selAmb('u_m', c.almacen_cod_edif, c.almacen_cod_amb, '—')}</div></div><button id="c_g" style="margin-top:10px">Guardar</button></div>`;
    fijar();
    $('#u_e', cu).onchange = (e) => { $('#u_m', cu).outerHTML = selAmb('u_m', e.target.value, '', '—'); };
    $('#c_g', cu).onclick = () => seguro(async () => { await guardar({ modulo_almacen: $('#u_mod', cu).checked ? '1' : '0', unidad_af: val('u_un', cu), jefe_unidad_af: val('u_je', cu), cargo_jefe_unidad_af: val('u_ca', cu), almacen_cod_edif: val('u_e', cu), almacen_cod_amb: val('u_m', cu) }); ctx.redibujar(); });
  } else if (tab === 'usu') usuarios(cu);
  else conexion(cu);
}
async function usuarios(cu) {
  const l = await S.be.perfiles();
  cu.innerHTML = `<div class="card"><div class="fila"><h3 style="flex:1;margin:0">Usuarios</h3><button class="auto" id="nu">+ Nuevo usuario</button></div><p class="mini">Administrador: todo · Inventariador: codificar, fichas, fotos, reportes · Unidad de Activos Fijos: módulo de almacén y reportes.${S.be.modo === 'online' ? ' Los usuarios que se registran solos quedan PENDIENTES hasta que usted les asigne un rol.' : ''}</p>
  <div class="tbl"><table><tr><th>Usuario</th><th>Nombre</th><th>Rol</th><th>Activo</th></tr>${l.map((u) => `<tr><td class="cod">${esc(u.usuario)}</td><td>${esc(u.nombre)}</td><td><select data-r="${u.id}">${opts([...ROLES, 'PENDIENTE'].map((r) => [r, r]), u.rol)}</select></td><td><input type="checkbox" data-a="${u.id}" ${u.activo ? 'checked' : ''}></td></tr>`).join('')}</table></div></div>`;
  $$('[data-r]', cu).forEach((s) => s.onchange = () => seguro(async () => { await S.be.actualizarPerfil(s.dataset.r, { rol: s.value }); toast('Rol actualizado'); }));
  $$('[data-a]', cu).forEach((s) => s.onchange = () => seguro(async () => { await S.be.actualizarPerfil(s.dataset.a, { activo: s.checked }); toast('Actualizado'); }));
  $('#nu', cu).onclick = () => modal('Nuevo usuario', `<label>Usuario (minúsculas, sin espacios)</label><input id="n_u"><label>Nombre completo</label><input id="n_n"><label>Contraseña (mínimo 6)</label><input id="n_c" type="password"><label>Rol</label><select id="n_r">${opts(ROLES.map((r) => [r, r]), 'INVENTARIADOR')}</select>`,
    [{ t: 'Cancelar', cls: 'sec' }, { t: 'Crear', fn: async (el) => { await S.be.registrar(val('n_u', el), $('#n_c', el).value, val('n_n', el), val('n_r', el)); toast('Usuario creado'); usuarios(cu); } }]);
}
async function conexion(cu) {
  const online = S.be.modo === 'online';
  cu.innerHTML = `<div class="card"><h3>Conexión</h3><p>Modo: <span class="badge ${online ? '' : 'na'}">${online ? 'EN LÍNEA (base compartida)' : 'DEMO (solo este navegador)'}</span></p>${online ? '' : '<div class="aviso">Está en modo demo: los datos se guardan únicamente en este navegador. Para trabajar con varios inventariadores en línea complete <code>config.js</code> con los datos de su proyecto Supabase (ver el manual).</div>'}
  <p>Sesión: <b>${esc(S.ses.usuario)}</b> (${esc(S.ses.nombre)}) · Rol <b>${esc(rol())}</b></p><p>Cambios pendientes de enviar: <b id="pend">${S.be.pendientes()}</b></p><div class="fila"><button class="auto" id="sync">🔄 Sincronizar ahora</button><button class="auto sec" id="diag">Probar conexión</button></div><pre id="dg" class="mini"></pre></div>
  <div class="card"><h3>Mi contraseña</h3><div class="fila"><div><input id="p1" type="password" placeholder="Nueva contraseña (mínimo 6)"></div><button class="auto" id="cp">Cambiar</button></div></div>`;
  $('#sync', cu).onclick = () => seguro(async () => { if (S.be.vaciarCola) await S.be.vaciarCola(); const { cargar } = await import('./dominio.js'); await cargar(); toast('Datos actualizados'); ctx.redibujar(); });
  $('#diag', cu).onclick = () => seguro(async () => { $('#dg', cu).textContent = (await S.be.diagnostico()).join('\n'); });
  $('#cp', cu).onclick = () => seguro(async () => { const v = $('#p1', cu).value; if (v.length < 6) throw new Error('Mínimo 6 caracteres.'); await S.be.cambiarClave(v); $('#p1', cu).value = ''; toast('Contraseña cambiada'); });
}
void L; void uuid; void edificio; void hayModal;
