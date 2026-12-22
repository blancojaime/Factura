import { S, cfg, L, padTxt, siguienteCod, edificio, ambiente, cuenta, auxiliar, resumen, enriquecer, fmtCodigo, guardarCuenta, guardarAuxiliar, importarCatalogo, eliminarCatalogo, codificarLote, upsertLocal, puedeInventariar, esAdmin, tipoFicha } from './dominio.js';
import { uuid } from './datos.js';
import { esc, $, $$, modal, toast, seguro, confirmar, pedir, opts, val, abrirArchivo, ctx } from './ui.js';
import { descargarPlantillaCatalogo, exportarCatalogo } from './intercambio.js';
import { pdfStickers } from './pdf.js';
import { htmlAsignacion } from './vistas4.js';

export const nombresResp = () => [...new Set([...S.edificios.map((e) => e.responsable), ...S.ambientes.map((m) => m.responsable), ...S.activos.map((a) => a.responsable)].map((x) => (x || '').trim()).filter(Boolean))].sort();
/** Lista desplegable de responsables con la opción «Registrar otro nombre…». */
export function selResp(id, valor) {
  const n = nombresResp(); if (valor && !n.includes(valor)) n.push(valor);
  return `<select id="${id}" data-resp="1">${opts(n.map((x) => [x, x]), valor, '— sin responsable —')}<option value="__otro">➕ Registrar otro nombre…</option></select>`;
}
export function activarResp(root) {
  $$('select[data-resp]', root).forEach((s) => { s.dataset.prev = s.value; s.onchange = async () => {
    if (s.value !== '__otro') { s.dataset.prev = s.value; return; }
    const n = await pedir('Nuevo responsable', 'Nombre completo');
    if (n) { const o = document.createElement('option'); o.value = n; o.textContent = n; s.insertBefore(o, s.lastElementChild); s.value = n; } else s.value = s.dataset.prev || '';
    s.dataset.prev = s.value;
  }; });
}
const selEdif = (id, v, vacio) => `<select id="${id}">${opts(S.edificios.map((e) => [e.cod_edif, `${e.cod_edif} · ${e.descripcion}`]), v, vacio)}</select>`;
export const selAmb = (id, ce, v, vacio) => `<select id="${id}">${opts(S.ambientes.filter((m) => m.cod_edif === ce).map((m) => [m.cod_amb, `${m.cod_amb} · ${m.des_ambiente}`]), v, vacio)}</select>`;
export { selEdif };

// ───────────── Inicio ─────────────
export function vistaInicio(root) {
  const r = resumen(); const por = Object.entries(r.por);
  root.innerHTML = `<div class="grid">
    <div class="kpi k1"><b>${r.total}</b>Activos codificados</div><div class="kpi k2"><b>${r.pendientes}</b>Fichas pendientes</div>
    <div class="kpi k3"><b>${S.edificios.length}</b>Edificios · ${S.ambientes.length} ambientes</div><div class="kpi k4"><b>${r.sinSticker}</b>Sin sticker impreso</div>
    <div class="kpi k5"><b>${r.anulados}</b>Códigos anulados</div>${cfg().modulo_almacen === '1' ? `<div class="kpi k3"><b>${r.enAlmacen}</b>En almacén</div>` : ''}</div>
    <div style="margin-top:12px">${htmlAsignacion()}</div>
    <div class="card" style="margin-top:12px"><h3>Avance por inventariador</h3>${por.length ? `<table><tr><th>Usuario</th><th>Codificados</th><th>Pendientes</th><th>Avance de fichas</th></tr>${por.map(([u, v]) => `<tr><td>${esc(u)}</td><td>${v.total}</td><td>${v.pend}</td><td><progress max="${v.total}" value="${v.total - v.pend}" style="width:100%"></progress></td></tr>`).join('')}</table>` : '<p class="mini">Aún no hay activos codificados.</p>'}</div>
    <div class="card"><h3>Primeros pasos</h3><ol><li><b>Configuración:</b> entidad, logo y longitudes del código.</li><li><b>Catálogo:</b> importe el Excel de cuentas y auxiliares.</li><li><b>Edificios:</b> registre edificios y ambientes (con su responsable).</li><li><b>Codificar:</b> elija el ambiente y cuántos activos hay de cada tipo.</li><li><b>Etiquetas:</b> imprima stickers. <b>Fichas:</b> complete datos y fotos.</li></ol></div>`;
}

// ───────────── Edificios y ambientes ─────────────
export function vistaEdificios(root) {
  const st = ctx.estado; const sel = st.edifSel;
  root.innerHTML = `<div class="card"><div class="fila"><h2 style="flex:1;margin:0">Edificios</h2>${puedeInventariar() ? '<button class="auto" id="nuevoE">+ Edificio</button>' : ''}</div>
  <div class="tbl"><table><tr><th>Cód.</th><th>Descripción</th><th>Sector</th><th>Responsable</th><th>Ambientes</th><th>Activos</th><th></th></tr>
  ${S.edificios.map((e) => `<tr class="${e.cod_edif === sel ? 'sel' : ''}"><td class="cod">${e.cod_edif}</td><td>${esc(e.descripcion)}</td><td>${esc(e.sector)}</td><td>${esc(e.responsable)}</td><td>${S.ambientes.filter((m) => m.cod_edif === e.cod_edif).length}</td><td>${S.activos.filter((a) => a.cod_edif === e.cod_edif && !a.anulado).length}</td>
  <td style="white-space:nowrap"><button class="pq sec" data-amb="${e.cod_edif}">Ambientes</button> ${puedeInventariar() ? `<button class="pq sec" data-ed="${e.cod_edif}">✏</button> <button class="pq rj" data-de="${e.cod_edif}">🗑</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="7">No hay edificios. Cree el primero.</td></tr>'}</table></div></div>
  <div id="ambs"></div>`;
  $('#nuevoE', root)?.addEventListener('click', () => formEdificio());
  $$('[data-ed]', root).forEach((b) => b.onclick = () => formEdificio(edificio(b.dataset.ed)));
  $$('[data-amb]', root).forEach((b) => b.onclick = () => { st.edifSel = b.dataset.amb; vistaEdificios(root); });
  $$('[data-de]', root).forEach((b) => b.onclick = () => seguro(async () => {
    const e = edificio(b.dataset.de);
    if (S.ambientes.some((m) => m.cod_edif === e.cod_edif) || S.activos.some((a) => a.cod_edif === e.cod_edif)) throw new Error('No se puede eliminar: tiene ambientes o activos.');
    if (await confirmar(`¿Eliminar el edificio ${e.descripcion}?`, 'Eliminar', 'rj')) { await S.be.borrar('edificios', e.id); S.edificios = S.edificios.filter((x) => x.id !== e.id); ctx.redibujar(); }
  }));
  if (sel) vistaAmbientes($('#ambs', root), sel);
}
function formEdificio(e) {
  const nuevo = !e; e = e || { cod_edif: siguienteCod(S.edificios, 'cod_edif', L('len_edif')) };
  const m = modal(nuevo ? 'Nuevo edificio' : 'Editar edificio', `<div class="fila"><div><label>Código (${L('len_edif')} dígitos)</label><input id="f_cod" value="${esc(e.cod_edif)}" ${nuevo ? '' : 'disabled'} inputmode="numeric"></div><div style="flex:3"><label>Descripción *</label><input id="f_des" value="${esc(e.descripcion)}"></div></div>
  <div class="fila"><div><label>Sector</label><input id="f_sec" value="${esc(e.sector)}"></div><div><label>Dirección</label><input id="f_dir" value="${esc(e.direccion)}"></div></div>
  <div class="fila"><div><label>GPS (lat, lon)</label><input id="f_gps" value="${esc(e.ubicacion_gps)}"></div><div class="auto"><button type="button" class="sec" id="gps">📍 Capturar</button></div></div>
  <div class="fila"><div><label>Responsable</label>${selResp('f_resp', e.responsable)}</div><div><label>Cargo</label><input id="f_car" value="${esc(e.cargo)}"></div></div><label>Observación</label><textarea id="f_obs">${esc(e.observacion)}</textarea>`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Guardar', fn: async (el) => {
    const cod = padTxt(val('f_cod', el), L('len_edif')); if (cod.length > L('len_edif')) throw new Error(`El código admite ${L('len_edif')} dígitos.`);
    if (!val('f_des', el)) throw new Error('Escriba la descripción.');
    if (nuevo && edificio(cod)) throw new Error('Ese código de edificio ya existe.');
    const d = { ...e, id: e.id || uuid(), cod_edif: cod, descripcion: val('f_des', el), sector: val('f_sec', el), direccion: val('f_dir', el), ubicacion_gps: val('f_gps', el), responsable: val('f_resp', el), cargo: val('f_car', el), observacion: val('f_obs', el) };
    await S.be.guardar('edificios', d); upsertLocal('edificios', d); S.edificios.sort((a, b) => a.cod_edif.localeCompare(b.cod_edif)); ctx.redibujar();
  } }]);
  activarResp(m.el);
  $('#gps', m.el).onclick = () => navigator.geolocation ? navigator.geolocation.getCurrentPosition((p) => { $('#f_gps', m.el).value = `${p.coords.latitude.toFixed(6)}, ${p.coords.longitude.toFixed(6)}`; }, () => toast('No se pudo obtener el GPS', true), { enableHighAccuracy: true, timeout: 15000 }) : toast('Este navegador no tiene GPS', true);
}
function vistaAmbientes(el, ce) {
  const e = edificio(ce); if (!e) return;
  el.innerHTML = `<div class="card"><div class="fila"><h3 style="flex:1;margin:0">Ambientes de ${esc(e.descripcion)}</h3>${puedeInventariar() ? '<button class="auto" id="nuevoA">+ Ambiente</button>' : ''}</div>
  <div class="tbl"><table><tr><th>Cód.</th><th>Ambiente</th><th>Responsable</th><th>Activos</th><th></th></tr>${S.ambientes.filter((m) => m.cod_edif === ce).map((m) => `<tr><td class="cod">${m.cod_amb}</td><td>${esc(m.des_ambiente)}</td><td>${esc(m.responsable)}</td><td>${S.activos.filter((a) => a.cod_edif === ce && a.cod_amb === m.cod_amb && !a.anulado).length}</td>
  <td style="white-space:nowrap">${puedeInventariar() ? `<button class="pq sec" data-ea="${m.cod_amb}">✏</button> <button class="pq rj" data-da="${m.cod_amb}">🗑</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="5">Sin ambientes.</td></tr>'}</table></div></div>`;
  $('#nuevoA', el)?.addEventListener('click', () => formAmbiente(ce));
  $$('[data-ea]', el).forEach((b) => b.onclick = () => formAmbiente(ce, ambiente(ce, b.dataset.ea)));
  $$('[data-da]', el).forEach((b) => b.onclick = () => seguro(async () => {
    const m = ambiente(ce, b.dataset.da);
    if (S.activos.some((a) => a.cod_edif === ce && a.cod_amb === m.cod_amb)) throw new Error('No se puede eliminar: tiene activos.');
    if (await confirmar(`¿Eliminar el ambiente ${m.des_ambiente}?`, 'Eliminar', 'rj')) { await S.be.borrar('ambientes', m.id); S.ambientes = S.ambientes.filter((x) => x.id !== m.id); ctx.redibujar(); }
  }));
}
function formAmbiente(ce, m) {
  const nuevo = !m; m = m || { cod_edif: ce, cod_amb: siguienteCod(S.ambientes.filter((x) => x.cod_edif === ce), 'cod_amb', L('len_amb')) };
  const mo = modal(nuevo ? 'Nuevo ambiente' : 'Editar ambiente', `<div class="fila"><div><label>Código (${L('len_amb')} dígitos)</label><input id="a_cod" value="${esc(m.cod_amb)}" ${nuevo ? '' : 'disabled'} inputmode="numeric"></div><div style="flex:3"><label>Nombre del ambiente *</label><input id="a_des" value="${esc(m.des_ambiente)}"></div></div>
  <label>Responsable del ambiente</label>${selResp('a_resp', m.responsable)}<label>Observación</label><textarea id="a_obs">${esc(m.observacion)}</textarea>`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Guardar', fn: async (el) => {
    const cod = padTxt(val('a_cod', el), L('len_amb')); if (cod.length > L('len_amb')) throw new Error(`El código admite ${L('len_amb')} dígitos.`);
    if (!val('a_des', el)) throw new Error('Escriba el nombre del ambiente.'); if (nuevo && ambiente(ce, cod)) throw new Error('Ese código de ambiente ya existe en el edificio.');
    const d = { ...m, id: m.id || uuid(), cod_amb: cod, des_ambiente: val('a_des', el), responsable: val('a_resp', el), observacion: val('a_obs', el) };
    await S.be.guardar('ambientes', d); upsertLocal('ambientes', d); ctx.redibujar();
  } }]);
  activarResp(mo.el);
}

// ───────────── Catálogo ─────────────
export function vistaCatalogo(root) {
  const cs = S.cuentas; const q = (ctx.estado.qCat || '').toLowerCase();
  const puede = esAdmin() || puedeInventariar(); const sel = ctx.estado.selCat || (ctx.estado.selCat = new Set());
  for (const k of [...sel]) { const [t, a, b] = k.split('|'); if (t === 'C' ? !cuenta(a) : !auxiliar(a, b)) sel.delete(k); }
  const chk = (k) => (puede ? `<input type="checkbox" class="sel" data-k="${k}" ${sel.has(k) ? 'checked' : ''} title="Seleccionar">` : '');
  root.innerHTML = `<div class="card"><div class="fila"><h2 style="flex:1;margin:0">Catálogo contable</h2>${esAdmin() || puedeInventariar() ? `<button class="auto" id="impCat">⬆ Importar Excel</button><button class="auto sec" id="plant">Plantilla</button><button class="auto sec" id="expCat">Exportar</button><button class="auto sec" id="nCta">+ Cuenta</button><button class="auto sec" id="nAux">+ Auxiliar</button><button class="auto sec" id="selAll">☑ Seleccionar todo</button>${sel.size ? `<button class="auto sec" id="selNone">Quitar selección</button><button class="auto rj" id="delSel">🗑 Eliminar seleccionados (${sel.size})</button>` : ''}` : ''}</div>
  <input id="qCat" placeholder="Buscar cuenta o auxiliar…" value="${esc(ctx.estado.qCat || '')}" style="margin-top:8px"></div>
  ${cs.filter((c) => !q || c.descripcion_cuenta.toLowerCase().includes(q) || c.cod_cta.includes(q) || S.aux_cta.some((x) => x.cod_cta === c.cod_cta && x.des_auxiliar.toLowerCase().includes(q))).map((c) => `<div class="card"><h3>${chk('C|' + c.cod_cta)} <span class="cod">${c.cod_cta}</span> ${esc(c.descripcion_cuenta)} ${c.tipo_ficha && c.tipo_ficha !== 'GENERAL' ? `<span class="badge az">${c.tipo_ficha}</span>` : ''} <button class="pq sec" data-ec="${c.cod_cta}">✏</button></h3>
  <div class="mini">Partida ${esc(c.partida)} ${esc(c.descripcion_partida)} ${c.cuenta ? '· Cuenta ' + esc(c.cuenta) : ''}</div>
  <div class="tbl"><table>${S.aux_cta.filter((x) => x.cod_cta === c.cod_cta && (!q || x.des_auxiliar.toLowerCase().includes(q) || c.descripcion_cuenta.toLowerCase().includes(q))).map((x) => `<tr><td style="width:28px">${chk('X|' + c.cod_cta + '|' + x.cod_aux)}</td><td class="cod" style="width:60px">${x.cod_aux}</td><td>${esc(x.des_auxiliar)} ${x.tipo_ficha ? `<span class="badge az">${x.tipo_ficha}</span>` : ''}</td><td style="width:50px"><button class="pq sec" data-ex="${c.cod_cta}|${x.cod_aux}">✏</button></td></tr>`).join('')}</table></div></div>`).join('') || '<div class="card">El catálogo está vacío. Importe el Excel con la plantilla.</div>'}`;
  $('#qCat', root).oninput = (e) => { ctx.estado.qCat = e.target.value; const p = e.target.selectionStart; vistaCatalogo(root); const n = $('#qCat', root); n.focus(); n.setSelectionRange(p, p); };
  $('#plant', root)?.addEventListener('click', descargarPlantillaCatalogo); $('#expCat', root)?.addEventListener('click', exportarCatalogo);
  $('#impCat', root)?.addEventListener('click', () => seguro(async () => {
    const f = await abrirArchivo('.xlsx,.xls'); if (!f) return;
    const r = await importarCatalogo(XLSX.read(await f.arrayBuffer(), { type: 'array' }));
    modal('Resultado de la importación', `<p><b>${r.cuentas}</b> cuentas y <b>${r.auxiliares}</b> auxiliares importados.</p>${r.errores.length ? `<div class="aviso"><b>${r.errores.length} filas con error:</b><br>${r.errores.slice(0, 40).map(esc).join('<br>')}</div>` : ''}`, [{ t: 'Cerrar' }]); ctx.redibujar();
  }));
  $$('input.sel', root).forEach((i) => { i.onchange = () => { if (i.checked) sel.add(i.dataset.k); else sel.delete(i.dataset.k); vistaCatalogo(root); }; });
  $('#selAll', root)?.addEventListener('click', () => { const visibles = $$('input.sel', root); const todas = visibles.every((i) => sel.has(i.dataset.k)); visibles.forEach((i) => { if (todas) sel.delete(i.dataset.k); else sel.add(i.dataset.k); }); vistaCatalogo(root); });
  $('#selNone', root)?.addEventListener('click', () => { sel.clear(); vistaCatalogo(root); });
  $('#delSel', root)?.addEventListener('click', () => seguro(async () => {
    const cuentasSel = [...sel].filter((k) => k.startsWith('C|')).map((k) => k.split('|')[1]);
    const auxSel = [...sel].filter((k) => k.startsWith('X|')).map((k) => { const [, a, b] = k.split('|'); return { cod_cta: a, cod_aux: b }; }).filter((x) => !cuentasSel.includes(x.cod_cta));
    const nAuxDeCuentas = S.aux_cta.filter((x) => cuentasSel.includes(x.cod_cta)).length;
    const txt = `Se eliminarán ${cuentasSel.length} cuenta(s)${nAuxDeCuentas ? ' (con sus ' + nAuxDeCuentas + ' auxiliares)' : ''} y ${auxSel.length} auxiliar(es). Las que tengan activos codificados NO se eliminan. ¿Continuar?`;
    if (!(await confirmar(txt, 'Eliminar', 'rj'))) return;
    const r = await eliminarCatalogo({ cuentas: cuentasSel, aux: auxSel }); sel.clear();
    modal('Resultado', `<p><b>${r.eliminadas}</b> cuenta(s) y <b>${r.auxEliminados}</b> auxiliar(es) eliminados.</p>${r.bloqueados.length ? `<div class="aviso"><b>No se eliminaron (tienen activos):</b><br>${r.bloqueados.map(esc).join('<br>')}</div>` : ''}`, [{ t: 'Cerrar' }]); ctx.redibujar();
  }));
  $('#nCta', root)?.addEventListener('click', () => formCuenta()); $('#nAux', root)?.addEventListener('click', () => formAuxiliar());
  $$('[data-ec]', root).forEach((b) => b.onclick = () => formCuenta(cuenta(b.dataset.ec)));
  $$('[data-ex]', root).forEach((b) => { const [c, x] = b.dataset.ex.split('|'); b.onclick = () => formAuxiliar(auxiliar(c, x)); });
}
const selFicha = (id, v, vacio) => `<select id="${id}">${vacio ? '<option value="">(igual que la cuenta)</option>' : ''}${opts([['GENERAL', 'General'], ['VEHICULO', 'Vehículo (revalúo técnico)'], ['INMUEBLE', 'Inmueble (avalúo técnico)']], v)}</select>`;
function formCuenta(c) {
  const nuevo = !c; c = c || { cod_cta: siguienteCod(S.cuentas, 'cod_cta', L('len_cta')), tipo_ficha: 'GENERAL' };
  modal(nuevo ? 'Nueva cuenta' : 'Editar cuenta', `<div class="fila"><div><label>Código</label><input id="c_cod" value="${esc(c.cod_cta)}" ${nuevo ? '' : 'disabled'}></div><div style="flex:3"><label>Descripción de la cuenta *</label><input id="c_des" value="${esc(c.descripcion_cuenta)}"></div></div>
  <div class="fila"><div><label>Partida</label><input id="c_par" value="${esc(c.partida)}"></div><div><label>Descripción de la partida</label><input id="c_dpar" value="${esc(c.descripcion_partida)}"></div><div><label>Cuenta contable</label><input id="c_cta" value="${esc(c.cuenta)}"></div></div><label>Tipo de ficha</label>${selFicha('c_tf', c.tipo_ficha)}`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Guardar', fn: async (el) => {
    const cod = padTxt(val('c_cod', el), L('len_cta')); if (cod.length > L('len_cta')) throw new Error(`El código admite ${L('len_cta')} dígitos.`); if (!val('c_des', el)) throw new Error('Escriba la descripción.');
    if (nuevo && cuenta(cod)) throw new Error('Esa cuenta ya existe.');
    await guardarCuenta({ ...c, cod_cta: cod, descripcion_cuenta: val('c_des', el), partida: val('c_par', el), descripcion_partida: val('c_dpar', el), cuenta: val('c_cta', el), tipo_ficha: val('c_tf', el) }); ctx.redibujar();
  } }]);
}
export function formAuxiliar(x, cc, despues) {
  const nuevo = !x; x = x || { cod_cta: cc || (S.cuentas[0] && S.cuentas[0].cod_cta) || '', tipo_ficha: '' };
  const prop = () => siguienteCod(S.aux_cta.filter((y) => y.cod_cta === $('#x_cta', m.el).value), 'cod_aux', L('len_aux'));
  const m = modal(nuevo ? 'Nuevo auxiliar' : 'Editar auxiliar', `<label>Cuenta *</label><select id="x_cta" ${nuevo ? '' : 'disabled'}>${opts(S.cuentas.map((c) => [c.cod_cta, `${c.cod_cta} · ${c.descripcion_cuenta}`]), x.cod_cta)}</select>
  <div class="fila"><div><label>Código (se propone el siguiente de la cuenta)</label><input id="x_cod" value="${esc(x.cod_aux || '')}" ${nuevo ? '' : 'disabled'}></div><div style="flex:3"><label>Nombre del auxiliar *</label><input id="x_des" value="${esc(x.des_auxiliar || '')}"></div></div><label>Tipo de ficha</label>${selFicha('x_tf', x.tipo_ficha, true)}`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Guardar', fn: async (el) => {
    if (!val('x_des', el)) throw new Error('Escriba el nombre.');
    const r = await guardarAuxiliar({ ...x, cod_cta: val('x_cta', el), cod_aux: val('x_cod', el), des_auxiliar: val('x_des', el), tipo_ficha: val('x_tf', el) });
    ctx.redibujar(); if (despues) despues(r);
  } }]);
  if (nuevo) { $('#x_cod', m.el).value = prop(); $('#x_cta', m.el).onchange = () => { $('#x_cod', m.el).value = prop(); }; }
}

// ───────────── Codificar ambiente ─────────────
export function vistaCodificar(root) {
  const st = ctx.estado; st.cod = st.cod || { ce: '', cm: '', items: [] }; const c = st.cod;
  root.innerHTML = `<div class="card"><h2>Codificar ambiente</h2><p class="mini">Elija el ambiente e indique qué tipos de activo hay y cuántos. La app asigna cuenta y correlativo.</p>
  <div class="fila"><div><label>Edificio</label>${selEdif('k_e', c.ce, '— elija —')}</div><div><label>Ambiente</label>${selAmb('k_m', c.ce, c.cm, '— elija —')}</div></div></div>
  <div class="card"><div class="fila"><h3 style="flex:1;margin:0">Activos del ambiente</h3><button class="auto sec" id="kNuevoAux">+ Nuevo auxiliar</button><button class="auto" id="kAdd">+ Agregar</button></div>
  <div class="tbl"><table>${c.items.map((it, i) => { const x = auxiliar(it.cod_cta, it.cod_aux); const cu = cuenta(it.cod_cta); return `<tr><td>${esc(x ? x.des_auxiliar : '')}<div class="mini">Cuenta ${it.cod_cta} ${esc(cu ? cu.descripcion_cuenta : '')}</div></td><td style="width:80px"><input type="number" min="1" value="${it.cantidad}" data-q="${i}"></td><td style="width:50px"><button class="pq rj" data-x="${i}">✕</button></td></tr>`; }).join('') || '<tr><td>Agregue los tipos de activo (sillas, mesas, camillas…).</td></tr>'}</table></div>
  <label style="display:block;margin-top:10px"><input type="checkbox" id="kNue" ${c.nue ? 'checked' : ''}> Nueva adquisición (por ingresar a almacén)</label>
  <button id="kGen" style="margin-top:10px" ${c.items.length && c.cm ? '' : 'disabled'}>Generar ${c.items.reduce((s, i) => s + (Number(i.cantidad) || 0), 0)} códigos</button></div><div id="kRes"></div>`;
  $('#k_e', root).onchange = (e) => { c.ce = e.target.value; c.cm = ''; vistaCodificar(root); };
  $('#k_m', root).onchange = (e) => { c.cm = e.target.value; vistaCodificar(root); };
  const agregar = () => elegirAux((cc, cx) => { const ex = c.items.find((i) => i.cod_cta === cc && i.cod_aux === cx); if (ex) ex.cantidad++; else c.items.push({ cod_cta: cc, cod_aux: cx, cantidad: 1 }); vistaCodificar(root); });
  $('#kAdd', root).onclick = agregar;
  $('#kNuevoAux', root).onclick = () => formAuxiliar(null, null, (x) => { c.items.push({ cod_cta: x.cod_cta, cod_aux: x.cod_aux, cantidad: 1 }); vistaCodificar(root); });
  $$('[data-q]', root).forEach((i) => i.onchange = () => { c.items[i.dataset.q].cantidad = Math.max(1, parseInt(i.value, 10) || 1); vistaCodificar(root); });
  $$('[data-x]', root).forEach((b) => b.onclick = () => { c.items.splice(b.dataset.x, 1); vistaCodificar(root); });
  $('#kGen', root).onclick = () => seguro(async () => {
    $('#kGen', root).disabled = true;
    c.nue = $('#kNue', root).checked; const creados = await codificarLote(c.ce, c.cm, c.items, c.nue ? { situacion: 'POR_INGRESAR' } : {}); c.items = [];
    ctx.estado.recien = creados.map((a) => a.id); ctx.estado.et = null;
    $('#kRes', root).innerHTML = `<div class="card"><b>${creados.length} códigos generados</b><div class="mini">${creados.slice(0, 6).map((a) => fmtCodigo(a)).join(' · ')}${creados.length > 6 ? ' …' : ''}</div><button id="kImp" style="margin-top:8px">Imprimir stickers</button></div>`;
    $('#kImp', root).onclick = () => ctx.ir('#/etiquetas'); toast(`${creados.length} códigos generados`);
    vistaCodificarSinRes(root);
  });
}
function vistaCodificarSinRes(root) { const r = $('#kRes', root).innerHTML; vistaCodificar(root); $('#kRes', root).innerHTML = r; $('#kImp', root).onclick = () => ctx.ir('#/etiquetas'); }
export function elegirAux(fn) {
  const m = modal('Elegir tipo de activo', `<input id="qa" placeholder="Buscar auxiliar…"><div id="la" class="tbl" style="max-height:50vh;overflow:auto"></div>`, [{ t: 'Cerrar', cls: 'sec' }]);
  const pintar = () => { const q = $('#qa', m.el).value.toLowerCase(); $('#la', m.el).innerHTML = `<table>${S.aux_cta.filter((x) => !q || x.des_auxiliar.toLowerCase().includes(q)).slice(0, 80).map((x) => { const c = cuenta(x.cod_cta); return `<tr class="click" data-p="${x.cod_cta}|${x.cod_aux}"><td class="cod">${x.cod_aux}</td><td>${esc(x.des_auxiliar)}<div class="mini">Cuenta ${x.cod_cta} ${esc(c ? c.descripcion_cuenta : '')}</div></td></tr>`; }).join('')}</table>`;
    $$('[data-p]', m.el).forEach((r) => r.onclick = () => { const [a, b] = r.dataset.p.split('|'); m.cerrar(); fn(a, b); }); };
  $('#qa', m.el).oninput = pintar; pintar();
}

// ───────────── Etiquetas ─────────────
export function vistaEtiquetas(root) {
  const st = ctx.estado; st.et = st.et || { ce: '', cm: '', solo: true, pos: 1, sel: null };
  const e = st.et;
  let lista = S.activos.filter((a) => !a.anulado && (!e.ce || a.cod_edif === e.ce) && (!e.cm || a.cod_amb === e.cm) && (!e.solo || !a.sticker_impreso));
  if (st.recien && e.sel === null) { e.sel = new Set(st.recien); lista = S.activos.filter((a) => e.sel.has(a.id)); }
  if (!e.sel) e.sel = new Set(lista.map((a) => a.id));
  root.innerHTML = `<div class="card"><h2>Stickers</h2><div class="fila"><div><label>Edificio</label>${selEdif('t_e', e.ce, 'Todos')}</div><div><label>Ambiente</label>${selAmb('t_m', e.ce, e.cm, 'Todos')}</div><div><label>Iniciar en posición</label><input id="t_p" type="number" min="1" value="${e.pos}"></div></div>
  <label><input type="checkbox" id="t_s" ${e.solo ? 'checked' : ''}> Solo etiquetas no impresas</label>
  <div class="fila" style="margin-top:8px"><button class="auto sec" id="t_all">Marcar todo</button><button class="auto sec" id="t_none">Ninguno</button><button class="auto" id="t_pdf" ${e.sel.size ? '' : 'disabled'}>Generar PDF (${[...e.sel].filter((id) => lista.some((a) => a.id === id)).length})</button></div></div>
  <div class="card tbl"><table>${lista.slice(0, 400).map((a) => `<tr><td style="width:30px"><input type="checkbox" data-s="${a.id}" ${e.sel.has(a.id) ? 'checked' : ''}></td><td class="cod">${fmtCodigo(a)}</td><td>${esc(a.descripcion)}</td><td>${a.sticker_impreso ? '<span class="badge">impreso</span>' : ''}</td></tr>`).join('') || '<tr><td>No hay etiquetas para mostrar.</td></tr>'}</table>${lista.length > 400 ? '<p class="mini">Se muestran 400; filtre por ambiente para ver el resto.</p>' : ''}</div>`;
  $('#t_e', root).onchange = (x) => { e.ce = x.target.value; e.cm = ''; e.sel = null; st.recien = null; vistaEtiquetas(root); };
  $('#t_m', root).onchange = (x) => { e.cm = x.target.value; e.sel = null; st.recien = null; vistaEtiquetas(root); };
  $('#t_s', root).onchange = (x) => { e.solo = x.target.checked; e.sel = null; st.recien = null; vistaEtiquetas(root); };
  $('#t_p', root).onchange = (x) => { e.pos = Math.max(1, parseInt(x.target.value, 10) || 1); };
  $('#t_all', root).onclick = () => { e.sel = new Set(lista.map((a) => a.id)); vistaEtiquetas(root); }; $('#t_none', root).onclick = () => { e.sel = new Set(); vistaEtiquetas(root); };
  $$('[data-s]', root).forEach((c) => c.onchange = () => { c.checked ? e.sel.add(c.dataset.s) : e.sel.delete(c.dataset.s); $('#t_pdf', root).textContent = `Generar PDF (${[...e.sel].filter((id) => lista.some((a) => a.id === id)).length})`; });
  $('#t_pdf', root).onclick = () => seguro(async () => {
    const act = lista.filter((a) => e.sel.has(a.id)); toast('Generando PDF…');
    await pdfStickers(act, e.pos - 1);
    if (await confirmar('¿Ya imprimió estas etiquetas? Se marcarán como impresas (después no podrán eliminarse, solo anularse).', 'Sí, marcar')) {
      for (const a of act) { a.sticker_impreso = true; a.fecha_modificacion = new Date().toISOString(); await S.be.guardar('activos', a); }
      st.recien = null; e.sel = null; ctx.redibujar();
    }
  });
}
void tipoFicha; void enriquecer; void $$;
