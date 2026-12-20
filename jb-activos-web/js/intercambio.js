// Intercambio con la aplicación móvil: Excel + ZIP (inventario.xlsx + fotos/) con el MISMO formato.
import { S, cfg, fmtCodigo, numCodigo, enriquecer, edificio, ambiente, cuenta, auxiliar, padTxt, L, leerFilas, upsertLocal, insertarCodificado, tipoFicha } from './dominio.js';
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
export function construirLibro({ codEdif = null, ambs = null, incluirActivos = true } = {}) {
  const wb = XLSX.utils.book_new(); const rutas = new Set();
  const c = cfg();
  const cf = [['clave', 'valor']];
  for (const [k, v] of Object.entries(c)) cf.push([k, t(v)]);
  for (const r of [c.logo, c.logo_ejecutora]) if (r) rutas.add(r);
  XLSX.utils.book_append_sheet(wb, hoja(cf), 'CONFIG');
  const eds = S.edificios.filter((e) => !codEdif || e.cod_edif === codEdif);
  const sE = [['COD_EDIF', 'DESCRIPCION', 'SECTOR', 'UBICACION_GPS', 'DIRECCION', 'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_ACTA', 'OBSERVACION']];
  const sM = [['COD_EDIF', 'COD_AMB', 'DES_AMBIENTE', 'RESPONSABLE', 'OBSERVACION']];
  for (const e of eds) {
    sE.push([e.cod_edif, e.descripcion, e.sector, e.ubicacion_gps, e.direccion, e.responsable, e.cargo, e.foto_1, e.foto_acta, e.observacion].map(t));
    for (const k of ['foto_1', 'foto_acta']) if (e[k]) rutas.add(e[k]);
    for (const m of S.ambientes.filter((x) => x.cod_edif === e.cod_edif && (!ambs || ambs.has(x.cod_amb)))) sM.push([e.cod_edif, m.cod_amb, m.des_ambiente, m.responsable, m.observacion].map(t));
  }
  XLSX.utils.book_append_sheet(wb, hoja(sE), 'EDIFICIOS'); XLSX.utils.book_append_sheet(wb, hoja(sM), 'AMBIENTES');
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA'], ...S.cuentas.map((x) => [x.cod_cta, x.partida, x.descripcion_partida, x.cuenta, x.descripcion_cuenta, x.tipo_ficha].map(t))]), 'CUENTAS');
  XLSX.utils.book_append_sheet(wb, hoja([['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA'], ...S.aux_cta.map((x) => [x.cod_cta, x.cod_aux, x.des_auxiliar, x.tipo_ficha].map(t))]), 'AUX_CTA');
  const sA = [COLS_ACTIVOS];
  if (incluirActivos) {
    for (const a0 of S.activos.filter((a) => (!codEdif || a.cod_edif === codEdif) && (!ambs || ambs.has(a.cod_amb)))) {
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

/** Importa un ZIP (inventario.xlsx + fotos/) o un .xlsx suelto. Devuelve el resumen de la consolidación. */
export async function importarPaquete(archivo, progreso = () => {}) {
  const buf = await archivo.arrayBuffer(); let wb, zip = null;
  if (/\.zip$/i.test(archivo.name)) {
    zip = await JSZip.loadAsync(buf);
    const x = zip.file('inventario.xlsx'); if (!x) throw new Error('El ZIP no contiene inventario.xlsx.');
    wb = XLSX.read(await x.async('uint8array'), { type: 'array' });
  } else wb = XLSX.read(buf, { type: 'array' });
  const r = { edificios: 0, ambientes: 0, cuentas: 0, auxiliares: 0, nuevos: 0, sinCambios: 0, actualizados: 0, conflictos: [], errores: [], fotos: 0 };

  // Configuración: solo si este sistema aún no tiene entidad configurada
  const cfgFilas = leerFilas(wb, ['CONFIG']) || [];
  const rawCfg = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames.find((s) => s.toUpperCase() === 'CONFIG')] || {}, { defval: '', raw: false });
  if (!S.cfg.nombre && rawCfg.length) {
    const nuevo = { ...S.cfg }; for (const f of rawCfg) { const k = f.clave ?? f.CLAVE; if (k) nuevo[k] = f.valor ?? f.VALOR ?? ''; }
    await S.be.setConfig(nuevo); S.cfg = nuevo;
  }
  void cfgFilas;
  if (zip) for (const k of ['logo', 'logo_ejecutora']) { const z = S.cfg[k] && zip.file(S.cfg[k]); if (z) await S.be.subirFoto(S.cfg[k], await z.async('blob')); }
  for (const f of leerFilas(wb, ['EDIFICIOS']) || []) {
    const cod = padTxt(f.COD_EDIF, L('len_edif')); if (!f.COD_EDIF || edificio(cod)) continue;
    const e = { id: uuid(), cod_edif: cod, descripcion: f.DESCRIPCION, sector: f.SECTOR, ubicacion_gps: f.UBICACION_GPS, direccion: f.DIRECCION, responsable: f.RESPONSABLE, cargo: f.CARGO, observacion: f.OBSERVACION, foto_1: f.FOTO_1, foto_acta: f.FOTO_ACTA };
    await S.be.guardar('edificios', e); upsertLocal('edificios', e); r.edificios++;
    if (zip) for (const k of ['foto_1', 'foto_acta']) { const z = e[k] && zip.file(e[k]); if (z) await S.be.subirFoto(e[k], await z.async('blob')); }
  }
  for (const f of leerFilas(wb, ['AMBIENTES']) || []) {
    const ce = padTxt(f.COD_EDIF, L('len_edif')), ca = padTxt(f.COD_AMB, L('len_amb')); if (!f.COD_AMB || ambiente(ce, ca)) continue;
    const m = { id: uuid(), cod_edif: ce, cod_amb: ca, des_ambiente: f.DES_AMBIENTE, responsable: f.RESPONSABLE, observacion: f.OBSERVACION };
    await S.be.guardar('ambientes', m); upsertLocal('ambientes', m); r.ambientes++;
  }
  for (const f of leerFilas(wb, ['CUENTAS']) || []) {
    const cc = padTxt(f.COD_CTA, L('len_cta')); if (!f.COD_CTA || cuenta(cc)) continue;
    const c = { id: uuid(), cod_cta: cc, partida: f.PARTIDA, descripcion_partida: f.DESCRIPCION_PARTIDA, cuenta: f.CUENTA, descripcion_cuenta: f.DESCRIPCION_CUENTA, tipo_ficha: f.TIPO_FICHA || 'GENERAL' };
    await S.be.guardar('cuentas', c); upsertLocal('cuentas', c); r.cuentas++;
  }
  for (const f of leerFilas(wb, ['AUX_CTA']) || []) {
    const cc = padTxt(f.COD_CTA, L('len_cta')), cx = padTxt(f.COD_AUX, L('len_aux')); if (!f.COD_AUX || auxiliar(cc, cx)) continue;
    const x = { id: uuid(), cod_cta: cc, cod_aux: cx, des_auxiliar: f.DES_AUXILIAR, tipo_ficha: f.TIPO_FICHA || '' };
    await S.be.guardar('aux_cta', x); upsertLocal('aux_cta', x); r.auxiliares++;
  }
  const filas = leerFilas(wb, ['AUXILIAR']) || []; let n = 0;
  for (const f of filas) {
    n++; if (n % 20 === 0) progreso(`Activos ${n}/${filas.length}`);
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
      if (f.CODIGO_NUM && String(f.CODIGO_NUM).replace(/\D/g, '').padStart(a.codigo_num.length, '0') !== a.codigo_num) { r.errores.push(`Fila ${n + 1}: el código ${f.CODIGO_AF} no coincide con la codificación configurada aquí`); continue; }
      const mismoId = S.activos.find((x) => x.id === a.id), mismoCod = S.activos.find((x) => x.codigo_num === a.codigo_num);
      if (mismoId) {
        if (String(a.fecha_modificacion) > String(mismoId.fecha_modificacion)) { await S.be.guardar('activos', a); upsertLocal('activos', a); r.actualizados++; await fotosDe(a); } else r.sinCambios++;
      } else if (mismoCod) { r.conflictos.push(`${fmtCodigo(a)} (ya existe otro activo con ese código)`); }
      else { await S.be.guardar('activos', a); S.activos.push(a); r.nuevos++; await fotosDe(a); }
    } catch (e) { r.errores.push(`Fila ${n + 1}: ${e.message}`); }
  }
  async function fotosDe(a) {
    if (!zip) return;
    for (const k of ['foto_1', 'foto_2', 'foto_3', 'foto_4', 'foto_serie']) {
      const z = a[k] && zip.file(a[k]); if (z) { await S.be.subirFoto(a[k], await z.async('blob')); r.fotos++; }
    }
  }
  return r;
}
void insertarCodificado; void tipoFicha;
