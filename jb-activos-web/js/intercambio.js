// Intercambio con la aplicación móvil: Excel + ZIP (inventario.xlsx + fotos/) con el MISMO formato.
import { S, cfg, fmtCodigo, numCodigo, enriquecer, edificio, ambiente, cuenta, auxiliar, padTxt, L, leerFilas, upsertLocal, insertarCodificado, tipoFicha, siguienteCorrelativo, resumenAmbito, ambientesDe, guardarPlan } from './dominio.js';
import { pdfOrdenTrabajo } from './pdf.js';
import { uuid } from './datos.js';

export const COLS_ACTIVOS = ['CODIGO_AF', 'CODIGO_NUM', 'COD_EDIF', 'EDIFICIO', 'COD_AMB', 'AMBIENTE', 'COD_CTA', 'CUENTA', 'COD_AUX', 'AUXILIAR', 'CORRELATIVO', 'CODIGO_ANT', 'DESCRIPCION', 'CANTIDAD', 'ESTADO',
  'MATERIAL', 'COLOR', 'MARCA', 'SERIE', 'ALTO', 'ANCHO', 'LARGO', 'COSTO_UNIT', 'COSTO_TOTAL', 'DONACION', 'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_2', 'FOTO_3', 'FOTO_SERIE', 'OBSERVACION',
  'FECHA_REGISTRO', 'FECHA_MODIFICACION', 'INVENTARIADOR', 'FICHA_COMPLETA', 'STICKER_IMPRESO', 'UID', 'ANULADO', 'MOTIVO_ANULACION', 'FECHA_ANULACION', 'ANULADO_POR', 'FOTO_4', 'TIPO_FICHA', 'DATOS_TEC', 'SITUACION'];
const sn = (v) => (v ? 'SI' : 'NO');
const t = (v) => (v == null ? '' : String(v));

export function descargar(blob, nombre) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre; document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
}
const sello = () => new Date().toISOString().slice(0, 16).replace(/[-:T]/g, '').replace(/^(\d{8})/, '$1_');
const hoja = (filas) => XLSX.utils.aoa_to_sheet(filas);

/** Libro con el mismo formato que la app móvil. */
export function construirLibro({ codEdif = null, ambs = null, incluirActivos = true, ambitos = null, extraCfg = {} } = {}) {
  const wb = XLSX.utils.book_new(); const rutas = new Set();
  const okE = (ce) => (ambitos ? ambitos.some((o) => o.cod_edif === ce) : !codEdif || ce === codEdif);
  const okM = (ce, ca) => (ambitos ? ambitos.some((o) => o.cod_edif === ce && (o.ambs === '*' || (o.ambs || []).includes(ca))) : (!codEdif || ce === codEdif) && (!ambs || ambs.has(ca)));
  const c = { ...cfg(), ...extraCfg };
  const cf = [['clave', 'valor']];
  for (const [k, v] of Object.entries(c)) cf.push([k, t(v)]);
  for (const r of [c.logo, c.logo_ejecutora]) if (r) rutas.add(r);
  XLSX.utils.book_append_sheet(wb, hoja(cf), 'CONFIG');
  const eds = S.edificios.filter((e) => okE(e.cod_edif));
  const sE = [['COD_EDIF', 'DESCRIPCION', 'SECTOR', 'UBICACION_GPS', 'DIRECCION', 'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_ACTA', 'OBSERVACION']];
  const sM = [['COD_EDIF', 'COD_AMB', 'DES_AMBIENTE', 'RESPONSABLE', 'OBSERVACION']];
  for (const e of eds) {
    sE.push([e.cod_edif, e.descripcion, e.sector, e.ubicacion_gps, e.direccion, e.responsable, e.cargo, e.foto_1, e.foto_acta, e.observacion].map(t));
    for (const k of ['foto_1', 'foto_acta']) if (e[k]) rutas.add(e[k]);
    for (const m of S.ambientes.filter((x) => x.cod_edif === e.cod_edif && okM(x.cod_edif, x.cod_amb))) sM.push([e.cod_edif, m.cod_amb, m.des_ambiente, m.responsable, m.observacion].map(t));
  }
  XLSX.utils.book_append_sheet(wb, hoja(sE), 'EDIFICIOS'); XLSX.utils.book_append_sheet(wb, hoja(sM), 'AMBIENTES');
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA'], ...S.cuentas.map((x) => [x.cod_cta, x.partida, x.descripcion_partida, x.cuenta, x.descripcion_cuenta, x.tipo_ficha].map(t))]), 'CUENTAS');
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA'], ...S.aux_cta.map((x) => [x.cod_cta, x.cod_aux, x.des_auxiliar, x.tipo_ficha].map(t))]), 'AUX_CTA');
  const sA = [COLS_ACTIVOS];
  if (incluirActivos) {
    for (const a0 of S.activos.filter((a) => okM(a.cod_edif, a.cod_amb))) {
      const a = enriquecer(a0); const cant = Number(a.cantidad) || 1; const cu = Number(a.costo_unit) || 0;
      sA.push([a.codigo_fmt, a.codigo_num, a.cod_edif, a.des_edificio, a.cod_amb, a.des_ambiente, a.cod_cta, a.des_cuenta, a.cod_aux, a.des_aux, a.correlativo, a.codigo_ant, a.descripcion, a.cantidad, a.estado,
        a.material, a.color, a.marca, a.serie, a.alto, a.ancho, a.largo, a.costo_unit, cant * cu, sn(a.donacion), a.responsable, a.cargo, a.foto_1, a.foto_2, a.foto_3, a.foto_serie, a.observacion,
        a.fecha_registro, a.fecha_modificacion, a.inventariador, sn(a.ficha_completa), sn(a.sticker_impreso), a.id, sn(a.anulado), a.motivo_anulacion, a.fecha_anulacion, a.anulado_por, a.foto_4, a.tipo_ficha, a.datos_tec, a.situacion].map(t));
      for (const k of ['foto_1', 'foto_2', 'foto_3', 'foto_4', 'foto_serie']) if (a0[k]) rutas.add(a0[k]);
    }
  }
  XLSX.utils.book_append_sheet(wb, hoja(sA), 'AUXILIAR');
  return { wb, rutas };
}
/** Genera el .xlsx y quita el formato numérico personalizado que SheetJS añade (la app móvil no lo admite). */
export async function libroBytes(wb) {
  const z = await JSZip.loadAsync(XLSX.write(wb, { bookType: 'xlsx', type: 'array', bookSST: true }));
  const est = z.file('xl/styles.xml');
  if (est) z.file('xl/styles.xml', (await est.async('string')).replace(/<numFmts[^>]*>[\s\S]*?<\/numFmts>/, ''));
  return z.generateAsync({ type: 'uint8array', compression: 'DEFLATE' });
}
export const libroBlob = async (wb) => new Blob([await libroBytes(wb)], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });

export async function exportarExcel() { descargar(await libroBlob(construirLibro().wb), `JB-Activos_Web_inventario_${sello()}.xlsx`); }

export async function exportarZip({ codEdif = null, ambs = null, incluirActivos = true, incluirFotos = true, prefijo = 'inventario' } = {}, progreso = () => {}) {
  const { wb, rutas } = construirLibro({ codEdif, ambs, incluirActivos });
  const zip = new JSZip(); zip.file('inventario.xlsx', await libroBytes(wb));
  let i = 0; const lista = [...rutas];
  for (const r of lista) {
    progreso(`Fotos ${++i}/${lista.length}`);
    if (r.startsWith('fotos/') && !incluirFotos) continue;
    const b = await S.be.blobFoto(r); if (b) zip.file(r, b);
  }
  const blob = await zip.generateAsync({ type: 'blob', compression: 'DEFLATE' });
  descargar(blob, `JB-Activos_${prefijo}${codEdif ? '_' + codEdif : ''}_${sello()}.zip`);
}


// ───────────── Carpeta de trabajo para un inventariador móvil ─────────────
const limpio = (v) => String(v || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 30);
export const planCfg = (t) => ({
  plan_id: t.id, plan_cod_inv: t.cod_inv || '', plan_inventariador: t.nombre || '', plan_coordinador: S.ses ? S.ses.nombre || S.ses.usuario : '',
  plan_fecha_ini: t.ini || '', plan_fecha_fin: t.fin || '', plan_edificios: resumenAmbito(t), plan_instrucciones: t.instr || '',
});
function textoLeeme(t) {
  const c = cfg();
  return `JB-ACTIVOS · CARPETA DE TRABAJO DEL INVENTARIADOR
=====================================================
Entidad: ${c.nombre || ''}
Inventariador: ${t.nombre || ''}   Código de inventariador: ${t.cod_inv || ''}
Periodo: ${t.ini || '—'}  al  ${t.fin || '—'}
Alcance: ${resumenAmbito(t) || '—'}
${t.instr ? '\nIndicaciones del coordinador:\n' + t.instr + '\n' : ''}
QUÉ CONTIENE ESTA CARPETA
  inventario.xlsx ........ datos de la entidad, formato del código, catálogo de cuentas y
                           auxiliares, y SUS edificios y ambientes (más lo ya registrado, si hubiera).
  config/ ................ logos de la entidad (los instala la aplicación).
  fotos/ ................. fotos de edificios o activos ya registrados (si el coordinador las incluyó).
  ORDEN_DE_TRABAJO_*.pdf . hoja de asignación para imprimir o llevar en el celular.
  LEEME_INVENTARIADOR.txt  este archivo.

CÓMO INSTALARLA EN SU CELULAR (una sola vez, ANTES de salir a campo; con internet o sin él)
  1. Copie ESTE archivo .zip al celular (WhatsApp, correo, cable o Bluetooth). NO lo descomprima.
  2. Abra JB-Activos > menú «7 · Paquetes y consolidación» > «Importar paquetes…» y elija el .zip.
  3. Abra «8 · Mi carpeta de trabajo»: todos los puntos deben aparecer en verde.
  4. Si el código de inventariador del plan no coincide con el de su equipo, corríjalo en Configuración > Equipo.

EN CAMPO
  · Por cada ambiente: «Codificar ambiente», fotografíe, complete las fichas e imprima stickers.
  · Trabaje SOLO en los ambientes asignados: así los códigos no se repetirán con los de otros inventariadores.
  · Si crea un auxiliar nuevo, avise al coordinador para incorporarlo al catálogo general.

AL TERMINAR
  1. «8 · Mi carpeta de trabajo» > revise fichas, fotos y stickers pendientes.
  2. Pulse «Crear carpeta de entrega (ZIP)» y envíela al coordinador (WhatsApp, correo, Bluetooth, cable).
  3. Pulse «Respaldo completo» y conserve ese archivo hasta que el coordinador confirme la consolidación.
`;
}
/** ZIP de trabajo (Excel + logos + orden de trabajo + léame) para instalar en la app móvil. */
export async function crearCarpetaTrabajo(t, opc = {}, progreso = () => {}) {
  const conActivos = opc.conActivos !== false, conFotos = !!opc.conFotos;
  const { wb, rutas } = construirLibro({ ambitos: t.ambitos, incluirActivos: conActivos, extraCfg: planCfg(t) });
  const zip = new JSZip(); zip.file('inventario.xlsx', await libroBytes(wb));
  let i = 0; const lista = [...rutas];
  for (const r of lista) {
    progreso(`Archivos ${++i}/${lista.length}`);
    if (r.startsWith('fotos/') && !conFotos) continue;
    const b = await S.be.blobFoto(r); if (b) zip.file(r, b);
  }
  zip.file('LEEME_INVENTARIADOR.txt', textoLeeme(t));
  zip.file(`ORDEN_DE_TRABAJO_${limpio(t.cod_inv)}.pdf`, await pdfOrdenTrabajo(t, true));
  zip.file('plan.json', JSON.stringify({ ...planCfg(t), generado: new Date().toISOString(), ambientes: ambientesDe(t) }, null, 1));
  progreso('Comprimiendo…');
  const blob = await zip.generateAsync({ type: 'blob', compression: 'DEFLATE' });
  descargar(blob, `JB-Activos_CARPETA_${limpio(t.cod_inv)}_${limpio(t.nombre)}_${sello()}.zip`);
  if (t.estado === 'PLANIFICADA') { t.estado = 'CARPETA_ENTREGADA'; await guardarPlan(); }
}

export async function descargarPlantillaCatalogo() {
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA'],
    ['01', '43100', 'MUEBLES Y ENSERES', '1.2.3.01', 'MUEBLES Y ENSERES DE OFICINA', 'GENERAL'],
    ['02', '43200', 'EQUIPO DE OFICINA', '1.2.3.02', 'EQUIPO DE OFICINA Y MUEBLES', 'GENERAL'],
    ['05', '43500', 'EQUIPO DE TRANSPORTE', '1.2.3.05', 'EQUIPO DE TRANSPORTE, TRACCION Y ELEVACION', 'VEHICULO'],
    ['06', '41100', 'EDIFICACIONES', '1.2.1.01', 'EDIFICACIONES', 'INMUEBLE']]), 'PLAN_DE_CUENTAS');
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA'],
    ['01', '01', 'ESCRITORIOS', ''], ['01', '02', 'SILLAS', ''], ['01', '', 'MESAS ESCOLARES (el código se asigna solo)', ''],
    ['05', '01', 'VEHICULOS PESADOS (VOLQUETAS, CAMIONES, MAQUINARIA)', 'VEHICULO'], ['05', '02', 'VEHICULOS LIVIANOS (VAGONETAS, MINIBUSES)', 'VEHICULO'],
    ['06', '01', 'UNIDADES EDUCATIVAS', 'INMUEBLE']]), 'AUXILIARES');
  descargar(await libroBlob(wb), 'plantilla_catalogo_contable.xlsx');
}
export async function exportarCatalogo() {
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA'], ...S.cuentas.map((x) => [x.cod_cta, x.partida, x.descripcion_partida, x.cuenta, x.descripcion_cuenta, x.tipo_ficha].map(t))]), 'PLAN_DE_CUENTAS');
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA'], ...S.aux_cta.map((x) => [x.cod_cta, x.cod_aux, x.des_auxiliar, x.tipo_ficha].map(t))]), 'AUXILIARES');
  descargar(await libroBlob(wb), 'catalogo_contable.xlsx');
}

// ───────────── Importar paquetes de la app móvil (o de otra instancia web) ─────────────
const bool = (v) => String(v).toUpperCase() === 'SI' || v === '1' || v === true;
const num = (v) => (v === '' || v == null ? null : Number(String(v).replace(',', '.')) || 0);
const sinTilde = (v) => String(v || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').trim().toUpperCase();
const FOTOS = ['foto_1', 'foto_2', 'foto_3', 'foto_4', 'foto_serie'];

/** Importa el paquete (ZIP con inventario.xlsx + fotos/ + config/, aunque venga dentro de una carpeta) o un .xlsx suelto.
 *  Devuelve el resumen de la consolidación; r.resolver() recodifica los conflictos de código si el coordinador lo decide. */
export async function importarPaquete(archivo, progreso = () => {}) {
  const buf = await archivo.arrayBuffer(); let wb, zip = null, base = '';
  if (/\.zip$/i.test(archivo.name)) {
    zip = await JSZip.loadAsync(buf);
    const nombres = Object.keys(zip.files).filter((n) => !zip.files[n].dir && !/(^|\/)__MACOSX\//.test(n));
    const nx = nombres.find((n) => /(^|\/)inventario\.xlsx$/i.test(n)) || nombres.find((n) => /\.xlsx$/i.test(n));
    if (!nx) throw new Error(`«${archivo.name}» no contiene un archivo .xlsx de inventario de JB-Activos.`);
    base = nx.includes('/') ? nx.slice(0, nx.lastIndexOf('/') + 1) : '';
    wb = XLSX.read(await zip.file(nx).async('uint8array'), { type: 'array' });
  } else wb = XLSX.read(buf, { type: 'array' });
  const hojas = wb.SheetNames.map((n) => n.toUpperCase());
  if (!['AUXILIAR', 'EDIFICIOS', 'CUENTAS'].some((h) => hojas.includes(h))) throw new Error(`«${archivo.name}» no parece un paquete de JB-Activos (faltan las hojas EDIFICIOS / AUXILIAR / CUENTAS).`);
  const entradaZip = (ruta) => (zip && ruta ? zip.file(base + ruta) || zip.file(ruta) : null);
  const r = { edificios: 0, ambientes: 0, cuentas: 0, auxiliares: 0, nuevos: 0, sinCambios: 0, actualizados: 0, conflictos: [], errores: [], avisos: [], fotos: 0, meta: {}, pend: [], resolver: null };

  // Configuración: solo si este sistema aún no tiene entidad configurada
  const rawCfg = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames.find((s) => s.toUpperCase() === 'CONFIG')] || {}, { defval: '', raw: false });
  const cm = {}; for (const f of rawCfg) { const k = f.clave ?? f.CLAVE; if (k) cm[k] = f.valor ?? f.VALOR ?? ''; }
  r.meta = { codInv: cm.cod_inventariador || '', nombreInv: cm.nombre_inventariador || '', planId: cm.plan_id || '', planCod: cm.plan_cod_inv || '' };
  if (!S.cfg.nombre && rawCfg.length) {
    const nuevo = { ...S.cfg }; for (const [k, v] of Object.entries(cm)) if (!k.startsWith('plan_')) nuevo[k] = v;
    await S.be.setConfig(nuevo); S.cfg = nuevo;
  }
  const subir = [];
  if (zip) for (const k of ['logo', 'logo_ejecutora']) { const z = entradaZip(S.cfg[k]); if (z) subir.push([S.cfg[k], z]); }
  const lotes = { edificios: [], ambientes: [], cuentas: [], aux_cta: [] };
  for (const f of leerFilas(wb, ['EDIFICIOS']) || []) {
    const cod = padTxt(f.COD_EDIF, L('len_edif')); if (!f.COD_EDIF || edificio(cod)) continue;
    const e = { id: uuid(), cod_edif: cod, descripcion: f.DESCRIPCION, sector: f.SECTOR, ubicacion_gps: f.UBICACION_GPS, direccion: f.DIRECCION, responsable: f.RESPONSABLE, cargo: f.CARGO, observacion: f.OBSERVACION, foto_1: f.FOTO_1, foto_acta: f.FOTO_ACTA };
    lotes.edificios.push(e); upsertLocal('edificios', e); r.edificios++;
    for (const k of ['foto_1', 'foto_acta']) { const z = entradaZip(e[k]); if (z) subir.push([e[k], z]); }
  }
  for (const f of leerFilas(wb, ['AMBIENTES']) || []) {
    const ce = padTxt(f.COD_EDIF, L('len_edif')), ca = padTxt(f.COD_AMB, L('len_amb')); if (!f.COD_AMB || ambiente(ce, ca)) continue;
    const m = { id: uuid(), cod_edif: ce, cod_amb: ca, des_ambiente: f.DES_AMBIENTE, responsable: f.RESPONSABLE, observacion: f.OBSERVACION };
    lotes.ambientes.push(m); upsertLocal('ambientes', m); r.ambientes++;
  }
  for (const f of leerFilas(wb, ['CUENTAS']) || []) {
    const cc = padTxt(f.COD_CTA, L('len_cta')); if (!f.COD_CTA) continue;
    const ex = cuenta(cc);
    if (ex) { if (f.DESCRIPCION_CUENTA && sinTilde(ex.descripcion_cuenta) !== sinTilde(f.DESCRIPCION_CUENTA)) r.avisos.push(`Cuenta ${cc}: aquí es «${ex.descripcion_cuenta}» y en el paquete «${f.DESCRIPCION_CUENTA}». Se conservó la de este sistema.`); continue; }
    const c = { id: uuid(), cod_cta: cc, partida: f.PARTIDA, descripcion_partida: f.DESCRIPCION_PARTIDA, cuenta: f.CUENTA, descripcion_cuenta: f.DESCRIPCION_CUENTA, tipo_ficha: f.TIPO_FICHA || 'GENERAL' };
    lotes.cuentas.push(c); upsertLocal('cuentas', c); r.cuentas++;
  }
  for (const f of leerFilas(wb, ['AUX_CTA']) || []) {
    const cc = padTxt(f.COD_CTA, L('len_cta')), cx = padTxt(f.COD_AUX, L('len_aux')); if (!f.COD_AUX) continue;
    const ex = auxiliar(cc, cx);
    if (ex) { if (f.DES_AUXILIAR && sinTilde(ex.des_auxiliar) !== sinTilde(f.DES_AUXILIAR)) r.avisos.push(`Auxiliar ${cc}.${cx}: aquí es «${ex.des_auxiliar}» y en el paquete «${f.DES_AUXILIAR}» (posible auxiliar nuevo creado en el celular con el mismo código). Revise los activos de ese auxiliar.`); continue; }
    const x = { id: uuid(), cod_cta: cc, cod_aux: cx, des_auxiliar: f.DES_AUXILIAR, tipo_ficha: f.TIPO_FICHA || '' };
    lotes.aux_cta.push(x); upsertLocal('aux_cta', x); r.auxiliares++;
  }
  for (const [t, filas] of Object.entries(lotes)) if (filas.length) await S.be.guardarVarios(t, filas);

  // Activos
  const filas = leerFilas(wb, ['AUXILIAR']) || []; let n = 0;
  const porCod = new Map(S.activos.map((x) => [x.codigo_num, x.id])), porId = new Map(S.activos.map((x) => [x.id, x]));
  const nuevos = [], cambios = [], sinCat = new Set();
  const fotosDe = (a) => { for (const k of FOTOS) { const z = entradaZip(a[k]); if (z) subir.push([a[k], z]); } };
  for (const f of filas) {
    n++; if (n % 50 === 0) progreso(`Leyendo activos ${n}/${filas.length}`);
    try {
      const a = {
        id: f.UID || uuid(), cod_edif: padTxt(f.COD_EDIF, L('len_edif')), cod_amb: padTxt(f.COD_AMB, L('len_amb')), cod_cta: padTxt(f.COD_CTA, L('len_cta')), cod_aux: padTxt(f.COD_AUX, L('len_aux')),
        correlativo: parseInt(f.CORRELATIVO, 10) || 0, codigo_ant: f.CODIGO_ANT, descripcion: f.DESCRIPCION, cantidad: num(f.CANTIDAD) || 1, estado: f.ESTADO, material: f.MATERIAL, color: f.COLOR, marca: f.MARCA,
        serie: f.SERIE, alto: num(f.ALTO), ancho: num(f.ANCHO), largo: num(f.LARGO), costo_unit: num(f.COSTO_UNIT), donacion: bool(f.DONACION), responsable: f.RESPONSABLE, cargo: f.CARGO,
        foto_1: f.FOTO_1, foto_2: f.FOTO_2, foto_3: f.FOTO_3, foto_4: f.FOTO_4, foto_serie: f.FOTO_SERIE, observacion: f.OBSERVACION, fecha_registro: f.FECHA_REGISTRO || new Date().toISOString(),
        fecha_modificacion: f.FECHA_MODIFICACION || new Date().toISOString(), inventariador: f.INVENTARIADOR, ficha_completa: bool(f.FICHA_COMPLETA), sticker_impreso: bool(f.STICKER_IMPRESO),
        anulado: bool(f.ANULADO), motivo_anulacion: f.MOTIVO_ANULACION, fecha_anulacion: f.FECHA_ANULACION || null, anulado_por: f.ANULADO_POR, tipo_ficha: f.TIPO_FICHA || 'GENERAL', datos_tec: f.DATOS_TEC, situacion: f.SITUACION || 'EN_USO',
      };
      if (!f.COD_EDIF || !f.COD_AMB || !f.COD_CTA || !f.COD_AUX || !a.correlativo) { r.errores.push(`Fila ${n + 1}: faltan datos del código`); continue; }
      a.codigo_num = numCodigo(a);
      if (f.CODIGO_NUM && String(f.CODIGO_NUM).replace(/\D/g, '').padStart(a.codigo_num.length, '0') !== a.codigo_num) { r.errores.push(`Fila ${n + 1}: el código ${f.CODIGO_AF} no coincide con la codificación configurada aquí (revise las longitudes en Configuración)`); continue; }
      if (!cuenta(a.cod_cta) || !auxiliar(a.cod_cta, a.cod_aux)) sinCat.add(`${a.cod_cta}.${a.cod_aux}`);
      const mismo = porId.get(a.id);
      if (mismo) {
        if (String(a.fecha_modificacion) > String(mismo.fecha_modificacion)) { cambios.push(a); porId.set(a.id, a); fotosDe(a); r.actualizados++; } else r.sinCambios++;
      } else if (porCod.has(a.codigo_num)) { r.conflictos.push(`${fmtCodigo(a)} «${a.descripcion || ''}» (el código ya lo usa otro activo)`); r.pend.push(a); }
      else { nuevos.push(a); porCod.set(a.codigo_num, a.id); porId.set(a.id, a); fotosDe(a); r.nuevos++; }
    } catch (e) { r.errores.push(`Fila ${n + 1}: ${e.message}`); }
  }
  if (sinCat.size) r.avisos.push(`Hay activos con cuenta/auxiliar que NO existen en el catálogo de este sistema: ${[...sinCat].slice(0, 12).join(', ')}. Agréguelos en Catálogo.`);
  progreso(`Guardando ${nuevos.length + cambios.length} activos…`);
  if (nuevos.length || cambios.length) {
    await S.be.guardarVarios('activos', [...cambios, ...nuevos]);
    for (const a of cambios) upsertLocal('activos', a);
    for (const a of nuevos) S.activos.push(a);
  }
  // Fotos (4 a la vez)
  let hechas = 0; const cola = [...subir];
  const worker = async () => { while (cola.length) { const [ruta, z] = cola.shift(); try { await S.be.subirFoto(ruta, await z.async('blob')); r.fotos++; } catch (e) { r.errores.push(`Foto ${ruta}: ${e.message}`); } progreso(`Fotos ${++hechas}/${subir.length}`); } };
  await Promise.all([worker(), worker(), worker(), worker()]);

  /** Conflictos: cada activo en choque recibe el siguiente correlativo libre y su sticker queda pendiente de reimpresión. */
  r.resolver = async () => {
    const hechos = [], extra = [];
    for (const a of r.pend) {
      const antes = fmtCodigo(a);
      a.correlativo = siguienteCorrelativo(a.cod_edif, a.cod_amb, a.cod_cta, a.cod_aux); a.codigo_num = numCodigo(a);
      a.sticker_impreso = false; a.fecha_modificacion = new Date().toISOString();
      a.observacion = [a.observacion, `Recodificado al consolidar (antes ${antes}). Reimprimir sticker.`].filter(Boolean).join(' · ');
      await S.be.guardar('activos', a); S.activos.push(a); hechos.push(`${antes} → ${fmtCodigo(a)}`);
      for (const k of FOTOS) { const z = entradaZip(a[k]); if (z) extra.push([a[k], z]); }
    }
    r.pend = []; r.conflictos = []; r.nuevos += hechos.length;
    for (const [ruta, z] of extra) { try { await S.be.subirFoto(ruta, await z.async('blob')); } catch { /* se informa en el resumen */ } }
    return hechos;
  };
  return r;
}
void insertarCodificado; void tipoFicha;
