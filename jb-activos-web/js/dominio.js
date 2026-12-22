// Reglas de negocio de JB-Activos (idénticas a la aplicación móvil).
import { uuid, TABLAS } from './datos.js';

export const KMAX = 15, SEP = 3, MAXDIG = KMAX - SEP;
export const ESTADOS = ['BUENO', 'REGULAR', 'MALO', 'DE BAJA', 'NUEVO'];
export const S = { be: null, ses: null, cfg: {}, plan: { tareas: [] }, edificios: [], ambientes: [], cuentas: [], aux_cta: [], activos: [], docs_almacen: [] };

export const CFG_DEF = { len_edif: 3, len_amb: 2, len_cta: 2, len_aux: 3, len_corr: 2, etiqueta_cols: 3, etiqueta_filas: 8, modulo_almacen: '0', cod_inventariador: 'INV1' };
export const cfg = () => ({ ...CFG_DEF, ...S.cfg });
export const L = (k) => Number(cfg()[k]);
export const pad = (v, n) => String(v ?? '').replace(/\D/g, '').padStart(n, '0').slice(-n);
export const padTxt = (v, n) => { const d = String(v ?? '').replace(/\D/g, ''); return d.padStart(n, '0'); };

export function validarLongitudes(c) {
  const p = [c.len_edif, c.len_amb, c.len_cta, c.len_aux, c.len_corr].map(Number);
  if (p.some((x) => !(x >= 1))) return 'Cada segmento debe tener al menos 1 dígito.';
  const tot = p.reduce((a, b) => a + b, 0);
  if (tot + SEP > KMAX) return `El código impreso tendría ${tot + SEP} caracteres (${tot} dígitos + ${SEP} separadores); el máximo es ${KMAX} (${MAXDIG} dígitos).`;
  return null;
}
export const corr2 = (n) => pad(n, L('len_corr'));
export const fmtCodigo = (a) => `${a.cod_edif}-${a.cod_amb}-${a.cod_cta}${a.cod_aux}-${corr2(a.correlativo)}`;
export const numCodigo = (a) => `${a.cod_edif}${a.cod_amb}${a.cod_cta}${a.cod_aux}${corr2(a.correlativo)}`;

export async function cargar() {
  const r = await Promise.all([...TABLAS.map((t) => S.be.todo(t)), S.be.getConfig(), S.be.getKv('plan').catch(() => null)]);
  TABLAS.forEach((t, i) => { S[t] = r[i]; });
  S.cfg = r[TABLAS.length] || {};
  S.plan = r[TABLAS.length + 1] && Array.isArray(r[TABLAS.length + 1].tareas) ? r[TABLAS.length + 1] : { tareas: [] };
  S.edificios.sort((a, b) => a.cod_edif.localeCompare(b.cod_edif));
  S.ambientes.sort((a, b) => (a.cod_edif + a.cod_amb).localeCompare(b.cod_edif + b.cod_amb));
  S.cuentas.sort((a, b) => a.cod_cta.localeCompare(b.cod_cta));
  S.aux_cta.sort((a, b) => (a.cod_cta + a.cod_aux).localeCompare(b.cod_cta + b.cod_aux));
}
export const edificio = (cod) => S.edificios.find((e) => e.cod_edif === cod);
export const ambiente = (ce, ca) => S.ambientes.find((m) => m.cod_edif === ce && m.cod_amb === ca);
export const cuenta = (cod) => S.cuentas.find((c) => c.cod_cta === cod);
export const auxiliar = (cc, ca) => S.aux_cta.find((x) => x.cod_cta === cc && x.cod_aux === ca);
export const tipoFicha = (a) => { const x = auxiliar(a.cod_cta, a.cod_aux); const c = cuenta(a.cod_cta); return (x && x.tipo_ficha) || (c && c.tipo_ficha) || 'GENERAL'; };
export const siguienteCod = (lista, key, len) => String(Math.max(0, ...lista.map((x) => parseInt(x[key], 10) || 0)) + 1).padStart(len, '0');

export function enriquecer(a) {
  const e = edificio(a.cod_edif), m = ambiente(a.cod_edif, a.cod_amb), c = cuenta(a.cod_cta), x = auxiliar(a.cod_cta, a.cod_aux);
  return { ...a, codigo_fmt: fmtCodigo(a), des_edificio: e ? e.descripcion : '', des_ambiente: m ? m.des_ambiente : '', des_cuenta: c ? c.descripcion_cuenta : '', des_aux: x ? x.des_auxiliar : '' };
}

// ───────────── Roles ─────────────
export const rol = () => (S.ses ? S.ses.rol : 'PENDIENTE');
export const esAdmin = () => rol() === 'ADMIN';
export const puedeInventariar = () => ['ADMIN', 'INVENTARIADOR'].includes(rol());
export const puedeAlmacen = () => ['ADMIN', 'ALMACEN'].includes(rol()) && cfg().modulo_almacen === '1';

// ───────────── Catálogo ─────────────
export async function guardarCuenta(c) { c.id = c.id || uuid(); c.cod_cta = padTxt(c.cod_cta, L('len_cta')); await S.be.guardar('cuentas', c); upsertLocal('cuentas', c); }
export async function guardarAuxiliar(x) {
  x.id = x.id || uuid();
  if (!x.cod_aux) x.cod_aux = siguienteCod(S.aux_cta.filter((y) => y.cod_cta === x.cod_cta), 'cod_aux', L('len_aux'));
  x.cod_aux = padTxt(x.cod_aux, L('len_aux'));
  if (x.cod_aux.length > L('len_aux')) throw new Error(`Se superó la capacidad del código de auxiliar (${L('len_aux')} dígitos).`);
  if (S.aux_cta.some((y) => y.id !== x.id && y.cod_cta === x.cod_cta && y.cod_aux === x.cod_aux)) throw new Error('Ya existe ese código de auxiliar en la cuenta.');
  await S.be.guardar('aux_cta', x); upsertLocal('aux_cta', x); return x;
}
export function upsertLocal(t, fila) { const i = S[t].findIndex((r) => r.id === fila.id); if (i >= 0) S[t][i] = fila; else S[t].push(fila); }

const norm = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [String(k).trim().toUpperCase(), String(v ?? '').trim()]));
export function leerFilas(wb, hojas) {
  for (const h of hojas) { const n = wb.SheetNames.find((s) => s.toUpperCase() === h); if (n) return XLSX.utils.sheet_to_json(wb.Sheets[n], { defval: '', raw: false }).map(norm); }
  return null;
}
const ficha = (v) => (['VEHICULO', 'INMUEBLE'].includes(String(v).toUpperCase()) ? String(v).toUpperCase() : 'GENERAL');

/** Importa el Excel del catálogo (PLAN_DE_CUENTAS + AUXILIARES). Devuelve {cuentas, auxiliares, errores}. */
export async function importarCatalogo(wb) {
  const pc = leerFilas(wb, ['PLAN_DE_CUENTAS', 'CUENTAS']);
  const ax = leerFilas(wb, ['AUXILIARES', 'AUX_CTA']);
  if (!pc && !ax) throw new Error('El libro no tiene las hojas PLAN_DE_CUENTAS y AUXILIARES.');
  const r = { cuentas: 0, auxiliares: 0, errores: [] };
  (pc || []).forEach((f, i) => { f._n = i + 2; });
  for (const f of pc || []) {
    const cod = (f.COD_CTA || '').replace(/\D/g, '');
    if (!cod || !f.DESCRIPCION_CUENTA) { r.errores.push(`PLAN_DE_CUENTAS fila ${f._n}: falta COD_CTA o DESCRIPCION_CUENTA`); continue; }
    const c = padTxt(cod, L('len_cta')); const ex = cuenta(c);
    await guardarCuenta({ ...(ex || {}), cod_cta: c, partida: f.PARTIDA || '', descripcion_partida: f.DESCRIPCION_PARTIDA || '', cuenta: f.CUENTA || '', descripcion_cuenta: f.DESCRIPCION_CUENTA, tipo_ficha: ficha(f.TIPO_FICHA) });
    r.cuentas++;
  }
  let n = 1;
  for (const f of ax || []) {
    n++;
    const cc = padTxt((f.COD_CTA || '').replace(/\D/g, ''), L('len_cta'));
    if (!f.COD_CTA || !f.DES_AUXILIAR) { r.errores.push(`AUXILIARES fila ${n}: falta COD_CTA o DES_AUXILIAR`); continue; }
    if (!cuenta(cc)) { r.errores.push(`AUXILIARES fila ${n}: la cuenta ${cc} no existe`); continue; }
    const ca = (f.COD_AUX || '').replace(/\D/g, '');
    const ex = ca ? auxiliar(cc, padTxt(ca, L('len_aux'))) : null;
    try {
      await guardarAuxiliar({ ...(ex || {}), cod_cta: cc, cod_aux: ca ? padTxt(ca, L('len_aux')) : '', des_auxiliar: f.DES_AUXILIAR, tipo_ficha: f.TIPO_FICHA ? ficha(f.TIPO_FICHA) : '' });
      r.auxiliares++;
    } catch (e) { r.errores.push(`AUXILIARES fila ${n}: ${e.message}`); }
  }
  return r;
}

// ───────────── Codificación ─────────────
const grupo = (a, ce, cm, cc, cx) => a.cod_edif === ce && a.cod_amb === cm && a.cod_cta === cc && a.cod_aux === cx;
export function siguienteCorrelativo(ce, cm, cc, cx) {
  return Math.max(0, ...S.activos.filter((a) => grupo(a, ce, cm, cc, cx)).map((a) => Number(a.correlativo))) + 1;
}
const usuarioAct = () => (S.ses ? S.ses.usuario : '');
export function nuevoActivoBase(ce, cm, cc, cx) {
  return {
    id: uuid(), cod_edif: ce, cod_amb: cm, cod_cta: cc, cod_aux: cx, correlativo: 0, codigo_num: '', codigo_ant: '', descripcion: '', cantidad: 1, estado: '',
    material: '', color: '', marca: '', serie: '', alto: null, ancho: null, largo: null, costo_unit: null, donacion: false, responsable: '', cargo: '',
    foto_1: '', foto_2: '', foto_3: '', foto_4: '', foto_serie: '', observacion: '', fecha_registro: new Date().toISOString(), fecha_modificacion: new Date().toISOString(),
    inventariador: cfg().cod_inventariador + (S.ses ? ':' + S.ses.usuario : ''), ficha_completa: false, sticker_impreso: false, anulado: false, motivo_anulacion: '', fecha_anulacion: null,
    anulado_por: '', tipo_ficha: 'GENERAL', datos_tec: '', situacion: 'EN_USO',
  };
}
/** Inserta un activo con el siguiente correlativo libre; reintenta si otro usuario tomó el mismo código a la vez. */
export async function insertarCodificado(base) {
  const max = Math.pow(10, L('len_corr')) - 1;
  for (let intento = 0; intento < 6; intento++) {
    const corr = siguienteCorrelativo(base.cod_edif, base.cod_amb, base.cod_cta, base.cod_aux);
    if (corr > max) throw new Error(`Se agotaron los correlativos (máximo ${max}) para ese ambiente y auxiliar.`);
    const a = { ...base, correlativo: corr };
    a.codigo_num = numCodigo(a); a.tipo_ficha = tipoFicha(a);
    if (S.activos.some((x) => x.codigo_num === a.codigo_num && x.id !== a.id)) { await recargarActivos(); continue; }
    try { await S.be.guardar('activos', a); S.activos.push(a); return a; }
    catch (e) { if (/duplicate|23505|unique/i.test(String(e.message) + String(e.code))) { await recargarActivos(); continue; } throw e; }
  }
  throw new Error('No se pudo asignar un correlativo libre; intente nuevamente.');
}
export async function recargarActivos() { S.activos = await S.be.todo('activos'); S.docs_almacen = await S.be.todo('docs_almacen'); }

export async function codificarLote(ce, cm, items, extra = {}) {
  const creados = [];
  for (const it of items) for (let i = 0; i < it.cantidad; i++) {
    const x = auxiliar(it.cod_cta, it.cod_aux);
    creados.push(await insertarCodificado({ ...nuevoActivoBase(ce, cm, it.cod_cta, it.cod_aux), descripcion: x ? x.des_auxiliar : '', ...extra, ...(it.extra || {}) }));
  }
  return creados;
}

/** Elimina activos NO impresos y renumera los que quedan para no dejar huecos. */
export async function eliminarActivos(ids) {
  const sel = S.activos.filter((a) => ids.includes(a.id));
  if (sel.some((a) => a.sticker_impreso || a.anulado)) throw new Error('Algún activo ya tiene el sticker impreso o está anulado: debe ANULARSE, no eliminarse.');
  const grupos = new Map();
  for (const a of sel) { await S.be.borrar('activos', a.id); S.activos = S.activos.filter((x) => x.id !== a.id); grupos.set(`${a.cod_edif}|${a.cod_amb}|${a.cod_cta}|${a.cod_aux}`, a); }
  for (const g of grupos.values()) {
    const todos = S.activos.filter((a) => grupo(a, g.cod_edif, g.cod_amb, g.cod_cta, g.cod_aux));
    const ocupados = new Set(todos.filter((a) => a.sticker_impreso || a.anulado).map((a) => Number(a.correlativo)));
    const libres = todos.filter((a) => !a.sticker_impreso && !a.anulado).sort((p, q) => p.correlativo - q.correlativo);
    let n = 0;
    for (const a of libres) {
      do { n++; } while (ocupados.has(n));
      if (a.correlativo !== n) { a.correlativo = n; a.codigo_num = numCodigo(a); a.fecha_modificacion = new Date().toISOString(); await S.be.guardar('activos', a); }
    }
  }
}
export async function anularActivo(id, motivo, reemplazo) {
  const a = S.activos.find((x) => x.id === id);
  Object.assign(a, { anulado: true, motivo_anulacion: motivo, fecha_anulacion: new Date().toISOString(), anulado_por: usuarioAct(), fecha_modificacion: new Date().toISOString() });
  await S.be.guardar('activos', a);
  if (reemplazo) return insertarCodificado({ ...nuevoActivoBase(a.cod_edif, a.cod_amb, a.cod_cta, a.cod_aux), descripcion: a.descripcion, tipo_ficha: a.tipo_ficha });
  return null;
}
export async function guardarActivo(a) {
  a.fecha_modificacion = new Date().toISOString();
  a.ficha_completa = !!a.estado;
  await S.be.guardar('activos', a); upsertLocal('activos', a);
}

// ───────────── Fotos ─────────────
export function comprimirFoto(file, max = 1200) {
  return new Promise((ok, err) => {
    const img = new Image(); const u = URL.createObjectURL(file);
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.width, img.height));
      const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      c.toBlob((b) => { URL.revokeObjectURL(u); b ? ok(b) : err(new Error('No se pudo comprimir la foto')); }, 'image/jpeg', 0.8);
    };
    img.onerror = () => err(new Error('Archivo de imagen no válido'));
    img.src = u;
  });
}
export async function subirFotoActivo(a, campo, file) {
  const blob = await comprimirFoto(file);
  const ruta = `fotos/${cfg().cod_inventariador}_${a.id.slice(0, 8)}_${campo}_${Date.now().toString(36)}.jpg`;
  await S.be.subirFoto(ruta, blob); a[campo] = ruta; return ruta;
}

// ───────────── Almacén ─────────────
export const PREFIJO = { ACTA_PROV: 'ACP', INGRESO: 'IAF', SALIDA: 'SAF', ACTA_UNIDAD: 'ACE' };
export const NOMBRE_DOC = { ACTA_PROV: 'Acta de Conformidad (proveedor)', INGRESO: 'Formulario de Ingreso a Almacenes de Activos Fijos', SALIDA: 'Formulario de Salida de Almacenes de Activos Fijos', ACTA_UNIDAD: 'Acta de Conformidad de Entrega a la Unidad Solicitante' };
export const numeroDoc = (d) => `${PREFIJO[d.tipo]}-${String(d.numero).padStart(4, '0')}/${d.anio}`;
export async function crearDoc(tipo, datos, items) {
  const anio = new Date().getFullYear();
  for (let i = 0; i < 6; i++) {
    const numero = Math.max(0, ...S.docs_almacen.filter((d) => d.tipo === tipo && d.anio === anio).map((d) => d.numero)) + 1;
    const d = { id: uuid(), tipo, numero, anio, fecha: new Date().toISOString(), datos, items };
    try { await S.be.guardar('docs_almacen', d); S.docs_almacen.push(d); return d; }
    catch (e) { if (/duplicate|23505|unique/i.test(String(e.message) + String(e.code))) { S.docs_almacen = await S.be.todo('docs_almacen'); continue; } throw e; }
  }
  throw new Error('No se pudo numerar el documento.');
}
export async function registrarIngreso(acta, ce, cm) {
  const creados = [];
  for (const it of acta.items) {
    for (let i = 0; i < Number(it.cantidad); i++) {
      creados.push(await insertarCodificado({ ...nuevoActivoBase(ce, cm, it.cod_cta, it.cod_aux), descripcion: it.descripcion, marca: it.marca || '', observacion: `Acta ${numeroDoc(acta)}`, costo_unit: Number(it.costo) || 0, estado: 'NUEVO', ficha_completa: true, situacion: 'EN_ALMACEN' }));
    }
  }
  const e = edificio(ce), m = ambiente(ce, cm);
  const doc = await crearDoc('INGRESO', { acta: acta.id, acta_num: numeroDoc(acta), proveedor: acta.datos.proveedor, almacen: `${ce} ${e ? e.descripcion : ''} / ${cm} ${m ? m.des_ambiente : ''}` },
    creados.map((a) => ({ id_activo: a.id, cod_cta: a.cod_cta, cod_aux: a.cod_aux, cantidad: 1, codigo: fmtCodigo(a), descripcion: a.descripcion, marca: a.marca, costo: a.costo_unit })));
  acta.datos = { ...acta.datos, ingresada: true, ingreso_num: numeroDoc(doc) };
  await S.be.guardar('docs_almacen', acta);
  return { doc, creados };
}
export async function registrarSalida(ids, d) {
  const lista = [];
  for (const id of ids) {
    const a = S.activos.find((x) => x.id === id); const antes = fmtCodigo(a);
    if (a.cod_edif !== d.cod_edif || a.cod_amb !== d.cod_amb) {
      for (let i = 0; i < 6; i++) {
        const nuevo = { ...a, cod_edif: d.cod_edif, cod_amb: d.cod_amb, correlativo: siguienteCorrelativo(d.cod_edif, d.cod_amb, a.cod_cta, a.cod_aux) };
        nuevo.codigo_num = numCodigo(nuevo);
        if (S.activos.some((x) => x.codigo_num === nuevo.codigo_num)) { await recargarActivos(); continue; }
        Object.assign(a, nuevo, { codigo_ant: antes, sticker_impreso: false }); break;
      }
    }
    a.situacion = 'EN_USO'; a.fecha_modificacion = new Date().toISOString();
    await S.be.guardar('activos', a);
    lista.push({ id_activo: a.id, cod_cta: a.cod_cta, cod_aux: a.cod_aux, cantidad: 1, codigo: fmtCodigo(a), codigo_anterior: antes, descripcion: a.descripcion, marca: a.marca, costo: a.costo_unit });
  }
  const e = edificio(d.cod_edif), m = ambiente(d.cod_edif, d.cod_amb);
  const datos = { unidad: d.unidad, solicitud: d.solicitud, recibe: d.recibe, cargo: d.cargo, obs: d.obs, destino: `${d.cod_edif} ${e ? e.descripcion : ''} / ${d.cod_amb} ${m ? m.des_ambiente : ''}` };
  const s = await crearDoc('SALIDA', datos, lista);
  const a = await crearDoc('ACTA_UNIDAD', { ...datos, salida_num: numeroDoc(s) }, lista);
  return { salida: s, acta: a };
}


// ───────────── Recepción de activos ya codificados + Kardex ─────────────
export const SIT_POR = 'POR_INGRESAR';
/** Un activo nuevo está listo para la conformidad cuando su ficha está completa y tiene al menos una foto. */
export const faltanteRecepcion = (a) => { const f = []; if (!a.ficha_completa) f.push('ficha técnica'); if (!a.foto_1) f.push('fotografías'); return f.length ? 'Falta: ' + f.join(' y ') : null; };
export const porRecepcionar = () => S.activos.filter((a) => !a.anulado && a.situacion === SIT_POR).sort((a, b) => a.codigo_num.localeCompare(b.codigo_num));
/** Genera en un paso el Acta de Conformidad del proveedor y el Formulario de Ingreso a Almacén con el código ya asignado. */
export async function recepcionarActivos(ids, d) {
  if (!ids.length) throw new Error('Seleccione al menos un activo para recepcionar.');
  if (!String(d.proveedor || '').trim()) throw new Error('Escriba el proveedor.');
  const lista = ids.map((id) => S.activos.find((x) => x.id === id));
  for (const a of lista) {
    if (!a || a.situacion !== SIT_POR) throw new Error(`El activo ${a ? fmtCodigo(a) : ''} no está pendiente de recepción.`);
    const f = faltanteRecepcion(a); if (f) throw new Error(`El activo ${fmtCodigo(a)} no está listo. ${f}.`);
  }
  const items = lista.map((a) => ({ id_activo: a.id, cod_cta: a.cod_cta, cod_aux: a.cod_aux, cantidad: 1, codigo: fmtCodigo(a), descripcion: a.descripcion, marca: a.marca || '', modelo: '', costo: Number(a.costo_unit) || 0 }));
  const acta = await crearDoc('ACTA_PROV', { ...d, activos_codificados: true }, items);
  const e = edificio(lista[0].cod_edif), m = ambiente(lista[0].cod_edif, lista[0].cod_amb);
  const ing = await crearDoc('INGRESO', { acta: acta.id, acta_num: numeroDoc(acta), proveedor: d.proveedor, almacen: `${lista[0].cod_edif} ${e ? e.descripcion : ''} / ${lista[0].cod_amb} ${m ? m.des_ambiente : ''}` }, items);
  for (const a of lista) { a.situacion = 'EN_ALMACEN'; a.fecha_modificacion = new Date().toISOString(); await S.be.guardar('activos', a); }
  acta.datos = { ...acta.datos, ingresada: true, ingreso_num: numeroDoc(ing) };
  await S.be.guardar('docs_almacen', acta);
  return { acta, ingreso: ing, n: lista.length };
}
/** Kardex por auxiliar contable (derivado de los formularios de ingreso y salida). */
export function calcularKardex(docs = S.docs_almacen, activos = S.activos) {
  const porAux = new Map(); const porCodigo = new Map(activos.map((a) => [fmtCodigo(a), a])); const porId = new Map(activos.map((a) => [a.id, a]));
  const mov = docs.filter((d) => d.tipo === 'INGRESO' || d.tipo === 'SALIDA').sort((a, b) => a.fecha.localeCompare(b.fecha) || a.numero - b.numero);
  for (const d of mov) {
    const en = d.tipo === 'INGRESO'; const grupos = new Map();
    for (const it of d.items || []) {
      let cc = it.cod_cta, cx = it.cod_aux;
      if (!cc) { const a = porId.get(it.id_activo) || porCodigo.get(it.codigo); if (a) { cc = a.cod_cta; cx = a.cod_aux; } }
      if (!cc) continue;
      const k = cc + '|' + cx; const g = grupos.get(k) || { cc, cx, cant: 0, valor: 0, codigos: [] };
      const q = Number(it.cantidad) || 1; g.cant += q; g.valor += q * (Number(it.costo) || 0); if (it.codigo) g.codigos.push(it.codigo); grupos.set(k, g);
    }
    for (const [k, g] of grupos) {
      const x = porAux.get(k) || { cod_cta: g.cc, cod_aux: g.cx, codigo: g.cc + g.cx, des_aux: (auxiliar(g.cc, g.cx) || {}).des_auxiliar || '', des_cta: (cuenta(g.cc) || {}).descripcion_cuenta || '', movs: [] };
      x.movs.push({ fecha: d.fecha, documento: numeroDoc(d), detalle: en ? `Ingreso · ${d.datos.proveedor || ''}` : `Salida · ${d.datos.unidad || ''}`, ingreso: en, cantidad: g.cant, valor: g.valor, codigos: g.codigos });
      porAux.set(k, x);
    }
  }
  const out = [...porAux.values()].sort((a, b) => a.codigo.localeCompare(b.codigo));
  for (const x of out) { let q = 0, v = 0; for (const m of x.movs) { q += m.ingreso ? m.cantidad : -m.cantidad; v += m.ingreso ? m.valor : -m.valor; m.saldo = q; m.saldoValor = v; } x.entradas = x.movs.filter((m) => m.ingreso).reduce((s, m) => s + m.cantidad, 0); x.salidas = x.movs.filter((m) => !m.ingreso).reduce((s, m) => s + m.cantidad, 0); x.saldo = x.entradas - x.salidas; x.saldoValor = x.movs.length ? x.movs[x.movs.length - 1].saldoValor : 0; }
  return out;
}

// ───────────── Estadísticas ─────────────
export function resumen() {
  const vivos = S.activos.filter((a) => !a.anulado);
  const por = {};
  for (const a of vivos) { const k = (a.inventariador || '—').split(':').pop(); por[k] = por[k] || { total: 0, pend: 0 }; por[k].total++; if (!a.ficha_completa) por[k].pend++; }
  return { total: vivos.length, pendientes: vivos.filter((a) => !a.ficha_completa).length, anulados: S.activos.length - vivos.length, sinSticker: vivos.filter((a) => !a.sticker_impreso).length, enAlmacen: vivos.filter((a) => a.situacion === 'EN_ALMACEN').length, por };
}

// ───────────── Eliminación en el catálogo ─────────────
/** Elimina cuentas y/o auxiliares que NO tengan activos. Devuelve {eliminadas, auxEliminados, bloqueados[]}. */
export async function eliminarCatalogo({ cuentas = [], aux = [] }) {
  const usoCta = (cc) => S.activos.filter((a) => a.cod_cta === cc).length;
  const usoAux = (cc, cx) => S.activos.filter((a) => a.cod_cta === cc && a.cod_aux === cx).length;
  const r = { eliminadas: 0, auxEliminados: 0, bloqueados: [] };
  const hechos = new Set();
  for (const cc of cuentas) {
    const c = cuenta(cc); if (!c) continue;
    const n = usoCta(cc);
    if (n) { r.bloqueados.push(`Cuenta ${cc} «${c.descripcion_cuenta}»: tiene ${n} activo(s) codificado(s).`); continue; }
    for (const x of S.aux_cta.filter((y) => y.cod_cta === cc)) { await S.be.borrar('aux_cta', x.id); hechos.add(x.id); r.auxEliminados++; }
    await S.be.borrar('cuentas', c.id); S.cuentas = S.cuentas.filter((y) => y.id !== c.id); r.eliminadas++;
  }
  for (const { cod_cta: cc, cod_aux: cx } of aux) {
    const x = auxiliar(cc, cx); if (!x || hechos.has(x.id)) continue;
    const n = usoAux(cc, cx);
    if (n) { r.bloqueados.push(`Auxiliar ${cc}.${cx} «${x.des_auxiliar}»: tiene ${n} activo(s) codificado(s).`); continue; }
    await S.be.borrar('aux_cta', x.id); hechos.add(x.id); r.auxEliminados++;
  }
  S.aux_cta = S.aux_cta.filter((y) => !hechos.has(y.id));
  return r;
}

// ───────────── Planificación del trabajo de campo ─────────────
export async function guardarPlan() { await S.be.setKv('plan', S.plan); }
export const ESTADOS_TAREA = [['PLANIFICADA', 'Planificada'], ['CARPETA_ENTREGADA', 'Carpeta entregada'], ['EN_CAMPO', 'En campo'], ['ENTREGADA', 'Resultados recibidos'], ['CONSOLIDADA', 'Consolidada']];
/** Pares edificio/ambiente de una tarea (ambs '*' = todos los ambientes del edificio). */
export function ambientesDe(t) {
  const out = [];
  for (const o of t.ambitos || []) for (const m of S.ambientes.filter((x) => x.cod_edif === o.cod_edif && (o.ambs === '*' || (o.ambs || []).includes(x.cod_amb)))) out.push(`${m.cod_edif}|${m.cod_amb}`);
  return out;
}
export function avanceTarea(t) {
  const amb = new Set(ambientesDe(t)); const act = S.activos.filter((a) => amb.has(`${a.cod_edif}|${a.cod_amb}`) && !a.anulado);
  const conAct = new Set(act.map((a) => `${a.cod_edif}|${a.cod_amb}`));
  return { ambientes: amb.size, conActivos: conAct.size, activos: act.length, fichas: act.filter((a) => a.ficha_completa).length, sinSticker: act.filter((a) => !a.sticker_impreso).length };
}
/** Ambientes asignados a más de una tarea (riesgo de códigos repetidos) y ambientes sin asignar. */
export function revisarPlan(tareas = S.plan.tareas, excepto = null) {
  const dueño = new Map(); const dup = [];
  for (const t of tareas) { if (t.id === excepto) continue; for (const k of ambientesDe(t)) { if (dueño.has(k)) dup.push(`${k.replace('|', '-')} (${dueño.get(k)} y ${t.nombre || t.cod_inv})`); else dueño.set(k, t.nombre || t.cod_inv); } }
  const sin = S.ambientes.filter((m) => !dueño.has(`${m.cod_edif}|${m.cod_amb}`));
  return { dup, sin, asignados: dueño.size };
}
export const resumenAmbito = (t) => (t.ambitos || []).map((o) => { const e = edificio(o.cod_edif); const n = S.ambientes.filter((m) => m.cod_edif === o.cod_edif).length; return `${o.cod_edif} ${e ? e.descripcion : ''} (${o.ambs === '*' ? 'todos los ambientes' : (o.ambs || []).length + ' de ' + n + ' ambientes'})`; }).join('; ');

/** Cuando llega el paquete de un inventariador, la asignación correspondiente pasa a «Resultados recibidos». */
export async function marcarEntrega(meta, r, archivo) {
  const porCod = (x) => x.cod_inv && [meta.planCod, meta.codInv].filter(Boolean).includes(x.cod_inv);
  const t = S.plan.tareas.find((x) => meta.planId && x.id === meta.planId) || S.plan.tareas.find(porCod);
  if (!t) return null;
  t.estado = 'ENTREGADA'; t.entregado = new Date().toISOString();
  t.ultimo = { archivo, nuevos: r.nuevos, actualizados: r.actualizados, conflictos: r.conflictos.length };
  try { await guardarPlan(); } catch { /* solo el coordinador puede guardar el plan */ }
  return t;
}
