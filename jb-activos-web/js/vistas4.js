// Planificación del trabajo de campo: el coordinador reparte ambientes entre inventariadores y genera sus carpetas de trabajo.
import { S, esAdmin, edificio, ESTADOS_TAREA, ambientesDe, avanceTarea, revisarPlan, resumenAmbito, guardarPlan } from './dominio.js';
import { uuid } from './datos.js';
import { esc, $, $$, modal, toast, seguro, confirmar, opts, val, ctx } from './ui.js';
import { crearCarpetaTrabajo } from './intercambio.js';
import { pdfOrdenTrabajo } from './pdf.js';

const nombreEstado = (e) => (ESTADOS_TAREA.find(([k]) => k === e) || [e, e])[1];
const fch = (v) => (v ? new Date(v + 'T12:00:00').toLocaleDateString('es-BO') : '—');
const siguienteCodInv = () => { let n = 1; const usados = new Set(S.plan.tareas.map((t) => (t.cod_inv || '').toUpperCase())); while (usados.has('INV' + n)) n++; return 'INV' + n; };
const pctFichas = (av) => (av.activos ? Math.round((100 * av.fichas) / av.activos) : 0);

export function vistaPlan(root) {
  const tareas = S.plan.tareas; const rv = revisarPlan(); const total = S.ambientes.length;
  const fila = (t) => {
    const av = avanceTarea(t);
    return `<tr><td><b>${esc(t.nombre)}</b><br><span class="cod">${esc(t.cod_inv)}</span>${t.usuario ? ` <span class="mini">· usuario web: ${esc(t.usuario)}</span>` : ' <span class="mini">· solo app móvil</span>'}</td>
    <td class="mini">${esc(resumenAmbito(t)) || '—'}</td><td class="mini">${fch(t.ini)}<br>${fch(t.fin)}</td>
    <td><select data-est="${t.id}">${opts(ESTADOS_TAREA, t.estado)}</select>${t.entregado ? `<div class="mini">Recibido: ${new Date(t.entregado).toLocaleString('es-BO')}</div>` : ''}</td>
    <td class="mini">${av.conActivos}/${av.ambientes} ambientes con activos<br><b>${av.activos}</b> activos · fichas ${pctFichas(av)}%<br><progress max="100" value="${pctFichas(av)}"></progress></td>
    <td style="white-space:nowrap"><button class="pq" data-car="${t.id}" title="Carpeta de trabajo (ZIP) para la app móvil">📁 Carpeta</button> <button class="pq sec" data-ord="${t.id}" title="Orden de trabajo en PDF">📄 Orden</button><br><button class="pq sec" data-ed="${t.id}">✏ Editar</button> <button class="pq rj" data-del="${t.id}">🗑</button></td></tr>`;
  };
  root.innerHTML = `<div class="card"><div class="fila"><h2 style="flex:1;margin:0">Planificación del trabajo de campo</h2>${esAdmin() ? '<button class="auto" id="pNueva">+ Nueva asignación</button>' : ''}</div>
  <p class="mini">Reparta edificios y ambientes entre los inventariadores, defina fechas e indicaciones y genere la <b>carpeta de trabajo</b> (ZIP) que cada inventariador instala en la app móvil. Cuando devuelva su <b>carpeta de entrega</b>, impórtela en «Intercambio»: la asignación pasa sola a «Resultados recibidos».</p>
  <div class="grid"><div class="kpi k1"><b>${tareas.length}</b>Asignaciones</div><div class="kpi k3"><b>${rv.asignados}/${total}</b>Ambientes asignados</div><div class="kpi k4"><b>${rv.sin.length}</b>Sin asignar</div><div class="kpi k5"><b>${rv.dup.length}</b>Cruces de ambientes</div></div>
  ${rv.dup.length ? `<div class="aviso" style="margin-top:8px"><b>⚠ Ambientes asignados a más de un inventariador</b> (podrían repetirse códigos al consolidar): ${rv.dup.slice(0, 12).map(esc).join('; ')}</div>` : ''}</div>
  <div class="card"><div class="tbl"><table><tr><th>Inventariador</th><th>Alcance</th><th>Fechas</th><th>Estado</th><th>Avance</th><th></th></tr>${tareas.map(fila).join('') || '<tr><td colspan="6">Aún no hay asignaciones. Pulse «+ Nueva asignación».</td></tr>'}</table></div></div>
  ${rv.sin.length ? `<div class="card"><h3>Ambientes sin asignar (${rv.sin.length})</h3><p class="mini">${rv.sin.slice(0, 60).map((m) => `${m.cod_edif}-${m.cod_amb} ${esc(m.des_ambiente)}`).join(' · ')}${rv.sin.length > 60 ? ' …' : ''}</p></div>` : ''}
  <div class="card"><h3>¿Qué lleva la carpeta de trabajo de cada inventariador?</h3><ul class="mini"><li><b>inventario.xlsx</b>: datos de la entidad, formato del código, <b>catálogo completo</b> de cuentas y auxiliares, SUS edificios y ambientes y los activos ya registrados en ellos.</li><li><b>config/</b>: logos de la entidad y de la empresa ejecutora.</li><li><b>ORDEN_DE_TRABAJO.pdf</b>: hoja de asignación con alcance, fechas, indicaciones y listas de verificación.</li><li><b>LEEME_INVENTARIADOR.txt</b>: pasos de instalación, trabajo en campo y entrega.</li><li>Su <b>código de inventariador</b> y su plan: la app los instala sola.</li></ul></div>`;
  $('#pNueva', root)?.addEventListener('click', () => seguro(() => formTarea()));
  $$('[data-est]', root).forEach((s) => s.onchange = () => seguro(async () => { const t = tareas.find((x) => x.id === s.dataset.est); t.estado = s.value; await guardarPlan(); toast('Estado actualizado'); ctx.redibujar(); }));
  $$('[data-ed]', root).forEach((b) => b.onclick = () => seguro(() => formTarea(tareas.find((x) => x.id === b.dataset.ed))));
  $$('[data-del]', root).forEach((b) => b.onclick = () => seguro(async () => { const t = tareas.find((x) => x.id === b.dataset.del); if (!(await confirmar(`¿Eliminar la asignación de ${t.nombre}? (no borra activos)`, 'Eliminar', 'rj'))) return; S.plan.tareas = tareas.filter((x) => x.id !== t.id); await guardarPlan(); ctx.redibujar(); }));
  $$('[data-ord]', root).forEach((b) => b.onclick = () => seguro(() => pdfOrdenTrabajo(tareas.find((x) => x.id === b.dataset.ord))));
  $$('[data-car]', root).forEach((b) => b.onclick = () => seguro(async () => {
    const t = tareas.find((x) => x.id === b.dataset.car);
    if (!ambientesDe(t).length) throw new Error('Esta asignación no tiene ambientes. Edítela y marque al menos uno.');
    const m = modal(`Carpeta de trabajo · ${t.nombre}`, `<p>Se creará un ZIP con el catálogo, la configuración, los logos y los edificios/ambientes asignados, más la orden de trabajo y el léame.</p>
    <label><input type="checkbox" id="k_act" checked> Incluir los activos ya registrados en esos ambientes (recomendado: así la app continúa los correlativos)</label>
    <label><input type="checkbox" id="k_fot"> Incluir también sus fotografías (el archivo será más pesado)</label><p class="mini" id="k_pr"></p>`,
    [{ t: 'Cancelar', cls: 'sec' }, { t: 'Crear carpeta (ZIP)', fn: async (el) => { await crearCarpetaTrabajo(t, { conActivos: $('#k_act', el).checked, conFotos: $('#k_fot', el).checked }, (x) => { $('#k_pr', el).textContent = x; }); toast('Carpeta creada. Envíela al inventariador.'); ctx.redibujar(); } }]);
    void m;
  }));
}

async function formTarea(t) {
  const nuevo = !t;
  t = t || { id: uuid(), cod_inv: siguienteCodInv(), nombre: '', usuario: '', ambitos: [], ini: '', fin: '', instr: '', estado: 'PLANIFICADA' };
  const perf = (await S.be.perfiles().catch(() => [])).filter((p) => p.activo && ['INVENTARIADOR', 'ADMIN'].includes(p.rol));
  const marcado = new Set(ambientesDe(t));
  const otros = new Map(); for (const o of S.plan.tareas) if (o.id !== t.id) for (const k of ambientesDe(o)) otros.set(k, o.nombre || o.cod_inv);
  const bloques = S.edificios.map((e) => { const ms = S.ambientes.filter((m) => m.cod_edif === e.cod_edif); return `<details ${ms.some((m) => marcado.has(`${e.cod_edif}|${m.cod_amb}`)) ? 'open' : ''} style="margin:4px 0"><summary><label><input type="checkbox" data-e="${e.cod_edif}"> <b>${e.cod_edif}</b> ${esc(e.descripcion)} <span class="mini">(${ms.length} ambientes)</span></label></summary>
    <div style="margin-left:22px">${ms.map((m) => { const k = `${e.cod_edif}|${m.cod_amb}`; return `<label style="display:block"><input type="checkbox" data-a="${k}" ${marcado.has(k) ? 'checked' : ''}> ${m.cod_amb} ${esc(m.des_ambiente)}${otros.has(k) ? ` <span class="mini" style="color:#e65100">· ya asignado a ${esc(otros.get(k))}</span>` : ''}</label>`; }).join('') || '<span class="mini">Sin ambientes registrados</span>'}</div></details>`; }).join('');
  const m = modal(nuevo ? 'Nueva asignación' : 'Editar asignación', `<div class="fila"><div><label>Usuario web (si tiene cuenta)</label><select id="p_usr">${opts(perf.map((p) => [p.usuario, `${p.nombre || p.usuario} (${p.usuario})`]), t.usuario, '— solo usa la app móvil —')}</select></div><div style="flex:2"><label>Nombre del inventariador *</label><input id="p_nom" value="${esc(t.nombre)}"></div><div><label>Código *</label><input id="p_cod" value="${esc(t.cod_inv)}" maxlength="8"></div></div>
    <div class="fila"><div><label>Fecha de inicio</label><input id="p_ini" type="date" value="${esc(t.ini)}"></div><div><label>Fecha de fin</label><input id="p_fin" type="date" value="${esc(t.fin)}"></div></div>
    <label>Indicaciones para el inventariador</label><textarea id="p_ins" placeholder="Ej.: fotografiar cada activo, completar fichas de vehículos, imprimir stickers al terminar cada ambiente…">${esc(t.instr)}</textarea>
    <label>Edificios y ambientes asignados *</label><div style="max-height:260px;overflow:auto;border:1px solid #cfd8dc;border-radius:8px;padding:6px">${bloques || '<p class="mini">Primero registre edificios y ambientes.</p>'}</div>`,
  [{ t: 'Cancelar', cls: 'sec' }, { t: 'Guardar asignación', fn: async (el) => {
    const nombre = val('p_nom', el), cod = val('p_cod', el).toUpperCase();
    if (!nombre) throw new Error('Escriba el nombre del inventariador.');
    if (!/^[A-Z0-9]{1,8}$/.test(cod)) throw new Error('El código admite letras y números (máx. 8), ej. INV2.');
    if (S.plan.tareas.some((o) => o.id !== t.id && (o.cod_inv || '').toUpperCase() === cod)) throw new Error(`El código ${cod} ya lo usa otro inventariador.`);
    const ini = val('p_ini', el), fin = val('p_fin', el); if (ini && fin && fin < ini) throw new Error('La fecha de fin es anterior a la de inicio.');
    const porEd = new Map(); for (const c of $$('[data-a]', el)) if (c.checked) { const [ce, ca] = c.dataset.a.split('|'); if (!porEd.has(ce)) porEd.set(ce, []); porEd.get(ce).push(ca); }
    if (!porEd.size) throw new Error('Marque al menos un ambiente.');
    const ambitos = [...porEd].map(([ce, cas]) => ({ cod_edif: ce, ambs: cas.length === S.ambientes.filter((x) => x.cod_edif === ce).length ? '*' : cas }));
    const prueba = { ...t, nombre, cod_inv: cod, ambitos }; const cruces = revisarPlan([...S.plan.tareas.filter((o) => o.id !== t.id), prueba]).dup;
    if (cruces.length && !(await confirmar(`Estos ambientes ya están asignados a otro inventariador: ${cruces.slice(0, 6).join('; ')}. Si dos personas codifican el mismo ambiente pueden repetirse códigos al consolidar. ¿Guardar de todos modos?`, 'Guardar'))) return false;
    Object.assign(t, { nombre, cod_inv: cod, usuario: val('p_usr', el), ini, fin, instr: val('p_ins', el), ambitos });
    if (nuevo) S.plan.tareas.push(t);
    await guardarPlan(); toast('Asignación guardada'); ctx.redibujar();
  } }]);
  // casillas de edificio ↔ ambientes
  const sync = (ce) => { const hijos = $$(`[data-a^="${ce}|"]`, m.el); const e = $(`[data-e="${ce}"]`, m.el); const n = hijos.filter((h) => h.checked).length; e.checked = n > 0 && n === hijos.length; e.indeterminate = n > 0 && n < hijos.length; };
  $$('[data-e]', m.el).forEach((e) => { sync(e.dataset.e); e.onclick = (ev) => ev.stopPropagation(); e.onchange = () => { $$(`[data-a^="${e.dataset.e}|"]`, m.el).forEach((h) => { h.checked = e.checked; }); }; });
  $$('[data-a]', m.el).forEach((h) => { h.onchange = () => sync(h.dataset.a.split('|')[0]); });
  $('#p_usr', m.el).onchange = (ev) => { const p = perf.find((x) => x.usuario === ev.target.value); if (p && !$('#p_nom', m.el).value) $('#p_nom', m.el).value = p.nombre || p.usuario; };
}

/** Tarjeta de la pantalla de Inicio: asignaciones propias (inventariador) o resumen del plan (coordinador). */
export function htmlAsignacion() {
  const tareas = S.plan.tareas; if (!tareas.length) return '';
  if (esAdmin()) {
    const por = {}; for (const t of tareas) por[t.estado] = (por[t.estado] || 0) + 1;
    return `<div class="card"><div class="fila"><h3 style="flex:1;margin:0">Plan de trabajo de campo</h3><a href="#/plan" class="auto">Abrir planificación</a></div><p class="mini">${tareas.length} asignación(es): ${ESTADOS_TAREA.filter(([k]) => por[k]).map(([k]) => `${por[k]} ${nombreEstado(k).toLowerCase()}`).join(' · ')}</p></div>`;
  }
  const yo = (S.ses.usuario || '').toLowerCase(), nom = (S.ses.nombre || '').toLowerCase();
  const mias = tareas.filter((t) => (t.usuario || '').toLowerCase() === yo || (t.nombre || '').toLowerCase() === nom);
  if (!mias.length) return '';
  return `<div class="card"><h3>Mi asignación de trabajo</h3>${mias.map((t) => { const av = avanceTarea(t); return `<p><b>${esc(t.nombre)}</b> (${esc(t.cod_inv)}) · ${fch(t.ini)} → ${fch(t.fin)} · <span class="badge">${esc(nombreEstado(t.estado))}</span><br><span class="mini">${esc(resumenAmbito(t))}</span><br>${av.conActivos}/${av.ambientes} ambientes con activos · ${av.activos} activos · fichas ${pctFichas(av)}%${t.instr ? `<br><i>${esc(t.instr)}</i>` : ''}</p>`; }).join('')}</div>`;
}
void edificio;
