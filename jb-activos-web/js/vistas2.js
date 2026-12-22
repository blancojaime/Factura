import { S, cfg, ESTADOS, edificio, ambiente, auxiliar, cuenta, tipoFicha, enriquecer, fmtCodigo, guardarActivo, eliminarActivos, anularActivo, insertarCodificado, subirFotoActivo, nuevoActivoBase, puedeInventariar, esAdmin, upsertLocal } from './dominio.js';
import { CAMPOS, FOTOS, SLOTS } from './fichas.js';
import { esc, $, $$, modal, toast, seguro, confirmar, pedir, opts, val, ctx, fechaHora } from './ui.js';
import { selEdif, selAmb, selResp, activarResp } from './vistas1.js';
import { pdfFicha, pdfAsignacion, pdfAnulados, pdfActaVisita } from './pdf.js';
import { descargar, libroBlob } from './intercambio.js';

// ───────────── Fichas de activos ─────────────
export function vistaActivos(root) {
  const st = ctx.estado; st.fa = st.fa || { ce: '', cm: '', q: '', f: 'todos', sel: new Set() }; const f = st.fa;
  let l = S.activos.filter((a) => (!f.ce || a.cod_edif === f.ce) && (!f.cm || a.cod_amb === f.cm));
  if (f.f === 'pendientes') l = l.filter((a) => !a.anulado && !a.ficha_completa); else if (f.f === 'anulados') l = l.filter((a) => a.anulado); else if (f.f === 'sinsticker') l = l.filter((a) => !a.anulado && !a.sticker_impreso); else l = l.filter((a) => !a.anulado);
  if (f.q) { const q = f.q.toLowerCase(); l = l.filter((a) => (fmtCodigo(a) + ' ' + a.descripcion + ' ' + a.marca + ' ' + a.serie).toLowerCase().includes(q)); }
  l.sort((a, b) => (a.cod_edif + a.cod_amb + a.cod_cta + a.cod_aux + String(a.correlativo).padStart(6, '0')).localeCompare(b.cod_edif + b.cod_amb + b.cod_cta + b.cod_aux + String(b.correlativo).padStart(6, '0')));
  root.innerHTML = `<div class="card"><h2>Fichas de activos <span class="badge">${l.length}</span></h2>
  <div class="fila"><div><label>Edificio</label>${selEdif('a_e', f.ce, 'Todos')}</div><div><label>Ambiente</label>${selAmb('a_m', f.ce, f.cm, 'Todos')}</div><div><label>Mostrar</label><select id="a_f">${opts([['todos', 'Vigentes'], ['pendientes', 'Fichas pendientes'], ['sinsticker', 'Sin sticker impreso'], ['anulados', 'Anulados']], f.f)}</select></div><div><label>Buscar</label><input id="a_q" value="${esc(f.q)}" placeholder="código, descripción, serie…"></div></div>
  ${puedeInventariar() ? `<div class="fila" style="margin-top:8px"><button id="a_new" class="auto">＋ Nuevo activo</button><button class="auto rj" id="a_del" ${f.sel.size ? '' : 'disabled'}>🗑 Eliminar seleccionados (${f.sel.size})</button><span class="mini auto">Solo se eliminan los que aún no tienen sticker impreso; los demás se anulan desde su ficha.</span></div>` : ''}</div>
  <div class="card tbl"><table><tr><th></th><th>Código</th><th>Descripción</th><th>Ambiente</th><th>Estado</th><th></th></tr>${l.slice(0, 300).map((a) => `<tr class="click" data-o="${a.id}"><td><input type="checkbox" data-c="${a.id}" ${f.sel.has(a.id) ? 'checked' : ''}></td><td class="cod">${fmtCodigo(a)}</td><td>${esc(a.descripcion)}<div class="mini">${esc(a.marca)} ${esc(a.serie)}</div></td><td>${esc((ambiente(a.cod_edif, a.cod_amb) || {}).des_ambiente || a.cod_amb)}</td>
  <td>${a.anulado ? '<span class="badge rj">ANULADO</span>' : a.ficha_completa ? `<span class="badge">${esc(a.estado)}</span>` : '<span class="badge na">pendiente</span>'} ${a.sticker_impreso ? '' : '<span class="mini">sin sticker</span>'}</td><td>${a.situacion === 'EN_ALMACEN' ? '<span class="badge az">almacén</span>' : ''}${puedeInventariar() && !a.anulado ? ` <button class="sec" data-dup="${a.id}" title="Copiar este activo (misma ficha y fotos) con códigos nuevos" style="padding:2px 8px">⧉ Copiar</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="6">No hay activos con ese filtro.</td></tr>'}</table>${l.length > 300 ? '<p class="mini">Se muestran 300; use los filtros.</p>' : ''}</div>`;
  $('#a_e', root).onchange = (e) => { f.ce = e.target.value; f.cm = ''; vistaActivos(root); }; $('#a_m', root).onchange = (e) => { f.cm = e.target.value; vistaActivos(root); };
  $('#a_f', root).onchange = (e) => { f.f = e.target.value; vistaActivos(root); };
  $('#a_q', root).oninput = (e) => { f.q = e.target.value; const p = e.target.selectionStart; vistaActivos(root); const n = $('#a_q', root); n.focus(); n.setSelectionRange(p, p); };
  $$('[data-c]', root).forEach((c) => { c.onclick = (e) => e.stopPropagation(); c.onchange = () => { c.checked ? f.sel.add(c.dataset.c) : f.sel.delete(c.dataset.c); vistaActivos(root); }; });
  $('#a_new', root)?.addEventListener('click', () => nuevoActivo());
  $$('[data-dup]', root).forEach((b) => b.onclick = (e) => { e.stopPropagation(); seguro(async () => { const x = S.activos.find((y) => y.id === b.dataset.dup); const k = await pedir('Copiar activo ' + fmtCodigo(x), 'Cantidad de copias (misma ficha y fotos; sin serie)'); const q = parseInt(k, 10); if (!(q > 0)) return; await duplicar({ ...x }, q); toast(`${q} copia(s) creada(s)`); ctx.redibujar(); }); });
  $$('[data-o]', root).forEach((r) => r.onclick = () => editorActivo(S.activos.find((a) => a.id === r.dataset.o)));
  $('#a_del', root)?.addEventListener('click', () => seguro(async () => {
    if (!(await confirmar(`¿Eliminar ${f.sel.size} activo(s)? Los demás correlativos se renumerarán.`, 'Eliminar', 'rj'))) return;
    await eliminarActivos([...f.sel]); f.sel = new Set(); toast('Eliminados y renumerados'); ctx.redibujar();
  }));
}

function campoTec(c, v) {
  const id = 'tc_' + c.clave; const u = c.unidad ? ` (${c.unidad})` : '';
  if (c.tipo === 'opcion') return `<div><label>${esc(c.etiqueta)}</label><select id="${id}">${opts(c.opciones.map((o) => [o, o]), v, '—')}</select></div>`;
  if (c.tipo === 'largo') return `<div style="flex:1 1 100%"><label>${esc(c.etiqueta)}</label><textarea id="${id}">${esc(v)}</textarea></div>`;
  return `<div><label>${esc(c.etiqueta)}${u}</label><input id="${id}" ${c.tipo === 'numero' ? 'inputmode="decimal"' : ''} value="${esc(v)}"></div>`;
}

export async function editorActivo(a, tras) {
  a = { ...a }; const tf = tipoFicha(a); const ed = puedeInventariar() && !a.anulado;
  const dt = (() => { try { return JSON.parse(a.datos_tec || '{}'); } catch { return {}; } })();
  const slots = SLOTS[tf] || SLOTS.GENERAL; const et = FOTOS[tf] || FOTOS.GENERAL; const campos = CAMPOS[tf] || [];
  const n = (v) => (v == null ? '' : v);
  const ficha = tf === 'GENERAL' ? '' : [...new Set(campos.map((c) => c.seccion))].map((sec) => `<div class="sec-t">${esc(sec)}</div><div class="fila">${campos.filter((c) => c.seccion === sec).map((c) => campoTec(c, dt[c.clave] || '')).join('')}</div>`).join('');
  const m = modal(`${fmtCodigo(a)} ${a.anulado ? '— ANULADO' : ''}`, `<div class="mini">${esc((edificio(a.cod_edif) || {}).descripcion)} · ${esc((ambiente(a.cod_edif, a.cod_amb) || {}).des_ambiente)} · ${esc((auxiliar(a.cod_cta, a.cod_aux) || {}).des_auxiliar)} ${tf !== 'GENERAL' ? `<span class="badge az">${tf}</span>` : ''}</div>
  ${a.anulado ? `<div class="aviso">Código anulado: ${esc(a.motivo_anulacion)} (${fechaHora(a.fecha_anulacion)} por ${esc(a.anulado_por)})</div>` : ''}
  <fieldset ${ed ? '' : 'disabled'} style="border:0;padding:0;margin:0"><div class="fila"><div style="flex:3"><label>Descripción</label><input id="e_des" value="${esc(a.descripcion)}"></div><div><label>Cantidad</label><input id="e_can" type="number" min="1" value="${n(a.cantidad)}"></div><div><label>Estado *</label><select id="e_est">${opts(ESTADOS.map((x) => [x, x]), a.estado, '— elija —')}</select></div></div>
  <div class="fila"><div><label>Material</label><input id="e_mat" value="${esc(a.material)}"></div><div><label>Color</label><input id="e_col" value="${esc(a.color)}"></div><div><label>Marca</label><input id="e_mar" value="${esc(a.marca)}"></div><div><label>Serie</label><input id="e_ser" value="${esc(a.serie)}"></div></div>
  <div class="fila"><div><label>Alto (m)</label><input id="e_alt" inputmode="decimal" value="${n(a.alto)}"></div><div><label>Ancho (m)</label><input id="e_anc" inputmode="decimal" value="${n(a.ancho)}"></div><div><label>Largo (m)</label><input id="e_lar" inputmode="decimal" value="${n(a.largo)}"></div><div><label>Costo unitario (Bs)</label><input id="e_cos" inputmode="decimal" value="${n(a.costo_unit)}"></div><div><label>Código anterior</label><input id="e_ant" value="${esc(a.codigo_ant)}"></div></div>
  <div class="fila"><div><label>Responsable</label>${selResp('e_res', a.responsable)}</div><div><label>Cargo</label><input id="e_car" value="${esc(a.cargo)}"></div><div class="auto"><label><input type="checkbox" id="e_don" ${a.donacion ? 'checked' : ''}> Donación</label></div>${a.situacion !== 'EN_ALMACEN' ? `<div class="auto"><label title="Aparecerá en Unidad de Activos Fijos > Recepción cuando su ficha y fotos estén completas"><input type="checkbox" id="e_nue" ${a.situacion === 'POR_INGRESAR' ? 'checked' : ''}> Nueva adquisición (por ingresar a almacén)</label></div>` : ''}</div>
  <label>Observación</label><textarea id="e_obs">${esc(a.observacion)}</textarea>${ficha}
  <div class="sec-t">Fotografías ${tf === 'VEHICULO' ? '(frente, posterior, laterales)' : ''}</div><div class="fotos">${slots.map((k, i) => `<div class="foto"><b>${esc(et[i])}</b><img id="im_${k}" alt=""><input type="file" accept="image/*" data-f="${k}" style="font-size:11px"></div>`).join('')}</div></fieldset>`,
  [{ t: 'Cerrar', cls: 'sec' }, { t: '📄 PDF', cls: 'az', fn: async () => { await pdfFicha(leer(m.el, a, tf, campos, false)); return false; } },
    ...(ed && !a.anulado ? [{ t: '⧉ Copiar / duplicar', cls: 'sec', fn: async (el) => { const k = await pedir('Duplicar en lote', 'Cantidad de copias idénticas'); const q = parseInt(k, 10); if (!(q > 0)) return false; await duplicar(leer(el, a, tf, campos, false), q); toast(`${q} copias creadas`); ctx.redibujar(); } }] : []),
    ...(ed ? [a.sticker_impreso ? { t: '🚫 Anular código', cls: 'rj', fn: async () => { m.cerrar(); anularDialogo(a); return false; } } : { t: '🗑 Eliminar', cls: 'rj', fn: async () => { if (!(await confirmar('¿Eliminar este activo? Los siguientes correlativos se renumerarán.', 'Eliminar', 'rj'))) return false; await eliminarActivos([a.id]); ctx.redibujar(); } }, { t: 'Guardar', fn: async (el) => { const d = leer(el, a, tf, campos, true); await guardarActivo(d); toast('Ficha guardada'); ctx.redibujar(); if (tras) tras(d); } }] : [])]);
  activarResp(m.el);
  for (const k of slots) { const u = await S.be.urlFoto(a[k]); if (u) $('#im_' + k, m.el).src = u; else $('#im_' + k, m.el).style.display = 'none'; }
  $$('input[data-f]', m.el).forEach((i) => i.onchange = () => seguro(async () => {
    const f = i.files[0]; if (!f) return; toast('Subiendo foto…'); const k = i.dataset.f; await subirFotoActivo(a, k, f); const u = await S.be.urlFoto(a[k]); const im = $('#im_' + k, m.el); im.src = u; im.style.display = ''; toast('Foto lista (guarde la ficha)');
  }));
}
function leer(el, base, tf, campos, validar) {
  const a = { ...base };
  const num = (id) => { const v = val(id, el).replace(',', '.'); return v === '' ? null : Number(v); };
  Object.assign(a, { descripcion: val('e_des', el), cantidad: parseInt(val('e_can', el), 10) || 1, estado: val('e_est', el), material: val('e_mat', el), color: val('e_col', el), marca: val('e_mar', el), serie: val('e_ser', el), alto: num('e_alt'), ancho: num('e_anc'), largo: num('e_lar'), costo_unit: num('e_cos'), codigo_ant: val('e_ant', el), responsable: val('e_res', el), cargo: val('e_car', el), donacion: $('#e_don', el).checked, observacion: val('e_obs', el) });
  const nue = $('#e_nue', el); if (nue) { if (nue.checked) a.situacion = 'POR_INGRESAR'; else if (base.situacion === 'POR_INGRESAR') a.situacion = 'EN_USO'; }
  const dt = {}; for (const c of campos) { const v = val('tc_' + c.clave, el); if (v) dt[c.clave] = v; } a.datos_tec = Object.keys(dt).length ? JSON.stringify(dt) : '';
  if (validar && !a.estado) throw new Error('Elija el estado del activo.');
  return a;
}
async function duplicar(a, q) {
  for (let i = 0; i < q; i++) await insertarCodificado({ ...a, id: undefined, ...nuevoActivoBase(a.cod_edif, a.cod_amb, a.cod_cta, a.cod_aux), descripcion: a.descripcion, cantidad: a.cantidad, estado: a.estado, material: a.material, color: a.color, marca: a.marca, alto: a.alto, ancho: a.ancho, largo: a.largo, costo_unit: a.costo_unit, responsable: a.responsable, cargo: a.cargo, donacion: a.donacion, observacion: a.observacion, foto_1: a.foto_1, foto_2: a.foto_2, foto_3: a.foto_3, foto_4: a.foto_4, foto_serie: a.foto_serie, datos_tec: a.datos_tec, ficha_completa: !!a.estado, serie: '' });
}
function anularDialogo(a) {
  modal(`Anular ${fmtCodigo(a)}`, `<p>El sticker ya fue impreso: el código <b>no se elimina</b>, queda <b>ANULADO</b> y su correlativo se reserva.</p><label>Motivo</label><select id="n_m">${opts(['Error de codificación', 'Sticker dañado o ilegible', 'Duplicado', 'Activo dado de baja', 'Otro'].map((x) => [x, x]))}</select><label>Detalle (opcional)</label><input id="n_d"><label><input type="checkbox" id="n_r"> Crear un código de reemplazo</label>`,
    [{ t: 'Cancelar', cls: 'sec' }, { t: 'Anular', cls: 'rj', fn: async (el) => { const r = await anularActivo(a.id, val('n_m', el) + (val('n_d', el) ? ': ' + val('n_d', el) : ''), $('#n_r', el).checked); toast(r ? `Anulado. Reemplazo: ${fmtCodigo(r)}` : 'Código anulado'); ctx.redibujar(); } }]);
}

// ───────────── Reportes ─────────────
export function vistaReportes(root) {
  const st = ctx.estado; st.rp = st.rp || { ce: '' };
  const ce = st.rp.ce; const e = edificio(ce);
  root.innerHTML = `<div class="card"><h2>Reportes y actas</h2><label>Edificio</label>${selEdif('r_e', ce, 'Todos los edificios')}</div>
  <div class="grid"><div class="card"><h3>Reporte de Asignación</h3><p class="mini">Cantidad de activos por ambiente, auxiliar y estado; la columna PENDIENTE sirve de control de cierre.</p><button id="r_asig">PDF</button></div>
  <div class="card"><h3>Códigos anulados</h3><p class="mini">Por edificio y ambiente, con motivo, fecha y usuario.</p><div class="fila"><button id="r_anu">PDF</button><button class="sec" id="r_anux">Excel</button></div></div></div>
  <div class="card"><h3>Acta de visita ${e ? '' : '<span class="mini">(elija un edificio)</span>'}</h3><div class="fila"><div><label>Fecha de la visita (vacío = llenar a mano)</label><input type="date" id="r_fec"></div></div>
  <div class="fila">${[1, 2, 3].map((i) => `<div><label>Firmante ${i}</label><input id="r_n${i}" placeholder="Nombre"><input id="r_c${i}" placeholder="Cargo" style="margin-top:4px"></div>`).join('')}</div><button id="r_acta" style="margin-top:10px" ${e ? '' : 'disabled'}>Generar acta (PDF)</button></div>`;
  $('#r_e', root).onchange = (x) => { st.rp.ce = x.target.value; vistaReportes(root); };
  $('#r_asig', root).onclick = () => seguro(() => pdfAsignacion(ce)); $('#r_anu', root).onclick = () => seguro(() => pdfAnulados(ce));
  $('#r_anux', root).onclick = async () => { const an = S.activos.filter((a) => a.anulado && (!ce || a.cod_edif === ce)).map(enriquecer); const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet([['CODIGO_AF', 'EDIFICIO', 'AMBIENTE', 'AUXILIAR', 'DESCRIPCION', 'MOTIVO', 'FECHA_ANULACION', 'ANULADO_POR'], ...an.map((a) => [a.codigo_fmt, a.des_edificio, a.des_ambiente, a.des_aux, a.descripcion, a.motivo_anulacion, a.fecha_anulacion, a.anulado_por])]), 'ANULADOS'); descargar(await libroBlob(wb), 'JB-Activos_anulados.xlsx'); };
  $('#r_acta', root)?.addEventListener('click', () => seguro(() => pdfActaVisita(ce, val('r_fec', root), [1, 2, 3].map((i) => ({ nombre: val('r_n' + i, root), cargo: val('r_c' + i, root) })).filter((f) => f.nombre || f.cargo))));
}
void cfg; void cuenta; void esAdmin; void upsertLocal;

// ───────────── Nuevo activo individual (equivale al botón «Activo» de la app móvil) ─────────────
function nuevoActivo() {
  const f = ctx.estado.fa || {};
  const ce0 = f.ce || (S.edificios[0] || {}).cod_edif || '';
  const auxs = S.aux_cta.map((x) => { const c = cuenta(x.cod_cta); return [x.cod_cta + '|' + x.cod_aux, `${x.cod_cta}${x.cod_aux} · ${x.des_auxiliar}${c ? ' (' + c.descripcion_cuenta + ')' : ''}`]; });
  const m = modal('Nuevo activo', `<div class="fila"><div><label>Edificio</label>${selEdif('n_e', ce0)}</div><div><label>Ambiente</label>${selAmb('n_m', ce0, f.cm)}</div></div>
  <label><input type="checkbox" id="n_nue"> Nueva adquisición (por ingresar a almacén)</label><label>Auxiliar contable</label><select id="n_x">${opts(auxs, '', 'Elija…')}</select><div class="fila"><div><label>Cantidad de copias idénticas</label><input id="n_q" type="number" min="1" max="200" value="1"></div></div>
  <p class="mini">Se crea el código y se abre la ficha para completar datos y fotos. Con varias copias se crean con correlativos consecutivos.</p>`,
    [{ t: 'Cancelar', cls: 'sec' }, { t: 'Crear y abrir ficha', fn: async (el) => {
      const ce = val('n_e', el), cm = val('n_m', el), x = val('n_x', el); const q = Math.max(1, Math.min(200, parseInt(val('n_q', el), 10) || 1));
      if (!ce || !cm || !x) throw new Error('Elija edificio, ambiente y auxiliar contable.');
      const [cc, cx] = x.split('|'); let primero = null;
      for (let i = 0; i < q; i++) { const a = await insertarCodificado({ ...nuevoActivoBase(ce, cm, cc, cx), descripcion: (auxiliar(cc, cx) || {}).des_auxiliar || '', situacion: $('#n_nue', el).checked ? 'POR_INGRESAR' : 'EN_USO' }); primero = primero || a; }
      toast(q > 1 ? `${q} códigos creados` : 'Código creado'); ctx.redibujar(); setTimeout(() => editorActivo(primero), 50);
    } }]);
  $('#n_e', m.el).onchange = (e) => { $('#n_m', m.el).outerHTML = selAmb('n_m', e.target.value, ''); };
}
