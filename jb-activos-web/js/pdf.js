// Generación de PDF en el navegador (jsPDF + autoTable). Sin servidor, funciona sin conexión.
import { S, cfg, L, fmtCodigo, enriquecer, edificio, ambiente, auxiliar, tipoFicha, numeroDoc, NOMBRE_DOC, ambientesDe } from './dominio.js';
import { CAMPOS, FOTOS, SLOTS, TITULO_FICHA } from './fichas.js';
import { descargar } from './intercambio.js';

const VERDE = [27, 94, 32], GRIS = [90, 90, 90];
const nuevo = (orient = 'p') => new window.jspdf.jsPDF({ orientation: orient, unit: 'mm', format: 'a4' });
const f2 = (v) => (v == null || v === '' ? '' : Number(v).toLocaleString('es-BO', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const fecha = (iso) => { const d = iso ? new Date(iso) : new Date(); return d.toLocaleDateString('es-BO'); };

const cacheImg = new Map();
export async function imagen(ruta) {
  if (!ruta) return null;
  if (cacheImg.has(ruta)) return cacheImg.get(ruta);
  try {
    const blob = await S.be.blobFoto(ruta); if (!blob) return null;
    const data = await new Promise((ok) => { const fr = new FileReader(); fr.onload = () => ok(fr.result); fr.readAsDataURL(blob); });
    const dim = await new Promise((ok) => { const i = new Image(); i.onload = () => ok({ w: i.width, h: i.height }); i.onerror = () => ok({ w: 1, h: 1 }); i.src = data; });
    const r = { data, ...dim, fmt: /png/.test(blob.type) ? 'PNG' : 'JPEG' }; cacheImg.set(ruta, r); return r;
  } catch { return null; }
}
function poner(doc, img, x, y, w, h) {
  if (!img) return;
  const k = Math.min(w / img.w, h / img.h); const iw = img.w * k, ih = img.h * k;
  doc.addImage(img.data, img.fmt, x + (w - iw) / 2, y + (h - ih) / 2, iw, ih);
}
async function cabecera(doc, titulo, sub) {
  const c = cfg(); const W = doc.internal.pageSize.getWidth();
  doc.setFillColor(...VERDE); doc.rect(0, 0, W, 24, 'F');
  const lg = await imagen(c.logo);
  if (lg) { doc.setFillColor(255, 255, 255); doc.roundedRect(8, 4, 28, 16, 2, 2, 'F'); poner(doc, lg, 9, 5, 26, 14); }
  // El nombre COMPLETO de la entidad se ajusta (letra menor y hasta 2 líneas) para que nunca se corte.
  const x0 = lg ? 40 : 10, ancho = W - x0 - 8; const nom = (c.nombre || 'ENTIDAD').toUpperCase(); let fz = 12, ln = [nom];
  doc.setTextColor(255, 255, 255); doc.setFont('helvetica', 'bold');
  for (; fz >= 7; fz -= 0.5) { doc.setFontSize(fz); ln = doc.splitTextToSize(nom, ancho); if (ln.length <= 2) break; }
  doc.setFontSize(fz); doc.text(ln.slice(0, 3), x0, ln.length > 1 ? 7.5 : 10, { lineHeightFactor: 1.05 });
  const sub2 = c.titulo_servicio || 'Inventario de Activos Fijos'; let fs2 = 9;
  doc.setFont('helvetica', 'normal'); for (; fs2 > 5.5; fs2 -= 0.5) { doc.setFontSize(fs2); if (doc.getTextWidth(sub2) <= ancho) break; }
  doc.text(sub2, x0, ln.length > 1 ? 19.5 : 16);
  doc.setTextColor(0, 0, 0); doc.setFont('helvetica', 'bold'); doc.setFontSize(13); doc.text(titulo, W / 2, 33, { align: 'center' });
  if (sub) { doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.setTextColor(...GRIS); doc.text(sub, W / 2, 38.5, { align: 'center' }); doc.setTextColor(0, 0, 0); }
  return 43;
}
function pies(doc) {
  const c = cfg(); const n = doc.internal.getNumberOfPages(); const W = doc.internal.pageSize.getWidth(), H = doc.internal.pageSize.getHeight();
  for (let i = 1; i <= n; i++) {
    doc.setPage(i); doc.setFontSize(8); doc.setTextColor(...GRIS);
    doc.text([c.pie_direccion, c.pie_email, c.pie_celular].filter(Boolean).join('  ·  '), 10, H - 8);
    doc.text(`JB-Activos Web  ·  ${fecha()}  ·  Pág. ${i}/${n}`, W - 10, H - 8, { align: 'right' });
  }
}
const salida = (doc, nombre, devolver) => { pies(doc); if (devolver) return doc.output('blob'); descargar(doc.output('blob'), nombre); return null; };
const tbl = (doc, y, head, body, extra = {}) => {
  doc.autoTable({ startY: y, head: [head], body, theme: 'grid', styles: { fontSize: 8, cellPadding: 1.6 }, headStyles: { fillColor: VERDE, textColor: 255 }, margin: { left: 10, right: 10, bottom: 16 }, ...extra });
  return doc.lastAutoTable.finalY + 6;
};
function firmas(doc, y, nombres) {
  const W = doc.internal.pageSize.getWidth(); if (y > 250) { doc.addPage(); y = 40; }
  const n = nombres.length, ancho = (W - 20) / n; y += 18;
  nombres.forEach((t, i) => { const x = 10 + i * ancho; doc.line(x + 6, y, x + ancho - 6, y); doc.setFontSize(8); doc.text(t.rotulo, x + ancho / 2, y + 4, { align: 'center' }); if (t.nombre) doc.text(t.nombre, x + ancho / 2, y + 8, { align: 'center' }); if (t.cargo) doc.text(t.cargo, x + ancho / 2, y + 12, { align: 'center' }); });
  return y + 16;
}


// ───────────── Orden de trabajo del inventariador móvil ─────────────
export async function pdfOrdenTrabajo(t, devolver = false) {
  const doc = nuevo(); const c = cfg(); const W = doc.internal.pageSize.getWidth();
  const fd = (v) => (v ? fecha(v + 'T12:00:00') : '____ / ____ / ________');
  let y = await cabecera(doc, 'ORDEN DE TRABAJO DE CAMPO', `Inventariación y codificación de activos fijos · Inventariador ${t.cod_inv || ''}`);
  y = tbl(doc, y, ['Dato', 'Detalle'], [
    ['Inventariador', `${t.nombre || ''}  (código de inventariador: ${t.cod_inv || ''})`],
    ['Coordinador', S.ses ? S.ses.nombre || S.ses.usuario : ''],
    ['Periodo de trabajo', `${fd(t.ini)}   al   ${fd(t.fin)}`],
    ['Formato del código', `${L('len_edif')}-${L('len_amb')}-${L('len_cta')}+${L('len_aux')}-${L('len_corr')}  (edificio-ambiente-auxiliar contable [cuenta+auxiliar, sin punto]-correlativo; máx. 15 caracteres impresos)`],
    ['Indicaciones', t.instr || '—'],
  ], { columnStyles: { 0: { cellWidth: 38, fontStyle: 'bold' } } });
  const amb = ambientesDe(t); const filas = [];
  for (const k of amb) {
    const [ce, ca] = k.split('|'); const e = edificio(ce), m = ambiente(ce, ca);
    filas.push([`${ce} ${e ? e.descripcion : ''}`, `${ca} ${m ? m.des_ambiente : ''}`, (m && m.responsable) || (e && e.responsable) || '', S.activos.filter((a) => a.cod_edif === ce && a.cod_amb === ca && !a.anulado).length]);
  }
  doc.setFont('helvetica', 'bold'); doc.setFontSize(10); doc.text('Edificios y ambientes asignados', 10, y); y += 2;
  y = tbl(doc, y, ['Edificio', 'Ambiente', 'Responsable', 'Activos ya registrados'], filas.length ? filas : [['(sin ambientes asignados)', '', '', '']]);
  const lista = (titulo, items) => {
    if (y > 245) { doc.addPage(); y = 20; }
    doc.setFont('helvetica', 'bold'); doc.setFontSize(10); doc.text(titulo, 10, y); y += 5; doc.setFont('helvetica', 'normal'); doc.setFontSize(9);
    for (const i of items) { doc.text(`[    ]  ${i}`, 14, y); y += 5.2; }
    y += 3;
  };
  lista('Antes de salir a campo', ['Instalé la carpeta de trabajo en la app (Paquetes y consolidación > Importar)', 'En «Mi carpeta de trabajo» todos los puntos están en verde', 'Mi código de inventariador coincide con el de esta orden', 'Cámara con permiso, batería cargada, hojas adhesivas para stickers']);
  lista('Al terminar (entrega al coordinador)', ['Revisé fichas completas, fotos y stickers pendientes', 'Creé la carpeta de entrega (ZIP) y la envié al coordinador', 'Hice un respaldo completo y lo conservo hasta la confirmación']);
  firmas(doc, y, [{ rotulo: 'Coordinador', nombre: S.ses ? S.ses.nombre || S.ses.usuario : '' }, { rotulo: 'Inventariador', nombre: t.nombre || '' }]);
  void c; void W;
  return salida(doc, `ORDEN_DE_TRABAJO_${t.cod_inv || ''}.pdf`, devolver);
}

// ───────────── Stickers ─────────────
export async function pdfStickers(activos, posInicial = 0, devolver = false) {
  const c = cfg(); const cols = Number(c.etiqueta_cols) || 3, filas = Number(c.etiqueta_filas) || 8;
  const doc = nuevo(); const m = 6, W = 210 - 2 * m, H = 297 - 2 * m, cw = W / cols, ch = H / filas; const por = cols * filas;
  const lg = await imagen(c.logo);
  const lista = [...Array(posInicial).fill(null), ...activos];
  for (let i = 0; i < lista.length; i++) {
    if (i > 0 && i % por === 0) doc.addPage();
    const a0 = lista[i]; if (!a0) continue;
    const a = enriquecer(a0); const k = i % por; const x = m + (k % cols) * cw, y = m + Math.floor(k / cols) * ch;
    doc.setDrawColor(150); doc.rect(x + 0.5, y + 0.5, cw - 1, ch - 1);
    doc.setFillColor(...VERDE); doc.rect(x + 0.5, y + 0.5, 5, ch - 1, 'F');
    doc.setTextColor(255); doc.setFontSize(7); doc.setFont('helvetica', 'bold'); doc.text(c.sigla || '', x + 4, y + ch - 3, { angle: 90 });
    // Nombre COMPLETO de la entidad: se reduce la letra (hasta 4.6 pt) y se usan hasta 2 líneas.
    const nom = (c.nombre || '').toUpperCase(); let fz = 6.5, ln = [];
    doc.setTextColor(0); doc.setFont('helvetica', 'bold');
    for (; fz >= 4.6; fz -= 0.3) { doc.setFontSize(fz); ln = doc.splitTextToSize(nom, lg ? cw - 30 : cw - 10); if (ln.length <= 2) break; }
    doc.setFontSize(fz); doc.text(ln.slice(0, 3), x + 7, y + 3.8, { lineHeightFactor: 1.05 });
    const dy = ln.length > 1 ? 2.4 : 0; const maxL = ln.length > 1 ? 1 : 2;
    doc.setFontSize(Math.min(11, cw / 5.6)); doc.text(a.codigo_fmt, x + 7, y + 10.5 + dy);
    const qr = window.qrcode(0, 'M'); qr.addData(a.codigo_fmt); qr.make();
    const qs = Math.min(ch - 10, 20); doc.addImage(qr.createDataURL(4, 0), 'GIF', x + cw - qs - 2, y + ch - qs - 2, qs, qs);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(6.3);
    const t1 = doc.splitTextToSize(`Edif.: ${a.des_edificio}`, cw - qs - 12).slice(0, maxL); doc.text(t1, x + 7, y + 15 + dy);
    const t2 = doc.splitTextToSize(`Amb.: ${a.des_ambiente}`, cw - qs - 12).slice(0, maxL); doc.text(t2, x + 7, y + 15 + dy + 3 * t1.length + 0.5);
    const t3 = doc.splitTextToSize(a.des_aux, cw - qs - 12); doc.text(t3.slice(0, 2), x + 7, y + ch - 2 - 3 * Math.min(2, t3.length) + 1.5);
    if (lg) poner(doc, lg, x + cw - 20, y + 1, 18, 7);
  }
  if (!activos.length) doc.text('Sin etiquetas', 20, 20);
  return salida(doc, 'JB-Activos_stickers.pdf', devolver);
}

// ───────────── Reporte de asignación ─────────────
export async function pdfAsignacion(codEdif, devolver = false) {
  const doc = nuevo(); const e = codEdif ? edificio(codEdif) : null;
  let y = await cabecera(doc, 'REPORTE DE ASIGNACIÓN DE ACTIVOS FIJOS', e ? `${e.cod_edif} · ${e.descripcion}` : 'Todos los edificios');
  const vivos = S.activos.filter((a) => !a.anulado && (!codEdif || a.cod_edif === codEdif));
  const ests = ['BUENO', 'REGULAR', 'MALO', 'DE BAJA', 'NUEVO']; const usa = ests.filter((s) => vivos.some((a) => a.estado === s)); const hayPend = vivos.some((a) => !a.estado);
  const cabeza = ['Auxiliar', ...usa, ...(hayPend ? ['PENDIENTE'] : []), 'Total'];
  const grupos = [...new Set(vivos.map((a) => a.cod_edif + '|' + a.cod_amb))].sort(); let totalG = 0;
  const tot = Object.fromEntries(cabeza.slice(1).map((k) => [k, 0]));
  for (const g of grupos) {
    const [ce, cm] = g.split('|'); const m = ambiente(ce, cm); const eg = edificio(ce);
    const del = vivos.filter((a) => a.cod_edif === ce && a.cod_amb === cm); const auxs = [...new Set(del.map((a) => a.cod_cta + '|' + a.cod_aux))].sort();
    const cuerpo = auxs.map((k) => { const [cc, cx] = k.split('|'); const da = del.filter((a) => a.cod_cta === cc && a.cod_aux === cx); const x = auxiliar(cc, cx);
      return [x ? x.des_auxiliar : cx, ...usa.map((s) => da.filter((a) => a.estado === s).length || ''), ...(hayPend ? [da.filter((a) => !a.estado).length || ''] : []), da.length]; });
    cuerpo.push(['SUBTOTAL AMBIENTE', ...usa.map((s) => del.filter((a) => a.estado === s).length), ...(hayPend ? [del.filter((a) => !a.estado).length] : []), del.length]);
    usa.forEach((s) => { tot[s] += del.filter((a) => a.estado === s).length; }); if (hayPend) tot.PENDIENTE += del.filter((a) => !a.estado).length; tot.Total += del.length; totalG += del.length;
    doc.setFont('helvetica', 'bold'); doc.setFontSize(9); if (y > 255) { doc.addPage(); y = 20; }
    doc.text(`${eg ? eg.descripcion : ce}  ·  Ambiente ${cm} ${m ? m.des_ambiente : ''}${m && m.responsable ? '  ·  Resp.: ' + m.responsable : ''}`, 10, y); y += 2;
    y = tbl(doc, y, cabeza, cuerpo, { columnStyles: { 0: { cellWidth: 70 } }, didParseCell: (d) => { if (d.row.index === cuerpo.length - 1 && d.section === 'body') { d.cell.styles.fontStyle = 'bold'; d.cell.styles.fillColor = [232, 245, 233]; } } });
  }
  y = tbl(doc, y, ['TOTAL GENERAL', ...cabeza.slice(1)], [[`${totalG} activos`, ...cabeza.slice(1).map((k) => tot[k])]], { headStyles: { fillColor: [13, 71, 161], textColor: 255 } });
  return salida(doc, 'JB-Activos_reporte_asignacion.pdf', devolver);
}

// ───────────── Reporte de anulados ─────────────
export async function pdfAnulados(codEdif, devolver = false) {
  const doc = nuevo('l'); const e = codEdif ? edificio(codEdif) : null;
  let y = await cabecera(doc, 'REPORTE DE CÓDIGOS ANULADOS', e ? `${e.cod_edif} · ${e.descripcion}` : 'Por edificio y ambiente');
  const an = S.activos.filter((a) => a.anulado && (!codEdif || a.cod_edif === codEdif)).map(enriquecer).sort((p, q) => p.codigo_fmt.localeCompare(q.codigo_fmt));
  if (!an.length) { doc.setFontSize(10); doc.text('No hay códigos anulados.', 10, y + 4); return salida(doc, 'JB-Activos_anulados.pdf', devolver); }
  for (const g of [...new Set(an.map((a) => a.cod_edif + '|' + a.cod_amb))]) {
    const [ce, cm] = g.split('|'); const l = an.filter((a) => a.cod_edif === ce && a.cod_amb === cm);
    doc.setFont('helvetica', 'bold'); doc.setFontSize(9); if (y > 170) { doc.addPage(); y = 20; }
    doc.text(`${edificio(ce) ? edificio(ce).descripcion : ce} · Ambiente ${cm} ${l[0].des_ambiente}`, 10, y); y += 2;
    y = tbl(doc, y, ['Código', 'Auxiliar', 'Descripción', 'Motivo', 'Fecha', 'Anulado por'], l.map((a) => [a.codigo_fmt, a.des_aux, a.descripcion, a.motivo_anulacion, fecha(a.fecha_anulacion), a.anulado_por]));
  }
  doc.setFontSize(9); doc.text(`Total anulados: ${an.length}`, 10, y);
  return salida(doc, 'JB-Activos_anulados.pdf', devolver);
}

// ───────────── Ficha individual (general, vehículo, inmueble) ─────────────
export async function pdfFicha(a0, devolver = false) {
  const doc = nuevo(); const a = enriquecer(a0); const tf = tipoFicha(a0);
  let y = await cabecera(doc, TITULO_FICHA[tf] || TITULO_FICHA.GENERAL, a.anulado ? 'CÓDIGO ANULADO — ' + a.motivo_anulacion : `Código ${a.codigo_fmt}`);
  const qr = window.qrcode(0, 'M'); qr.addData(a.codigo_fmt); qr.make(); doc.addImage(qr.createDataURL(4, 0), 'GIF', 172, 46, 28, 28);
  y = tbl(doc, y + 1, ['Dato', 'Valor'], [['Código', a.codigo_fmt], ['Edificio', `${a.cod_edif} ${a.des_edificio}`], ['Ambiente', `${a.cod_amb} ${a.des_ambiente}`], ['Cuenta', `${a.cod_cta} ${a.des_cuenta}`], ['Auxiliar', `${a.cod_aux} ${a.des_aux}`],
    ['Descripción', a.descripcion], ['Estado', a.estado], ['Marca / serie', [a.marca, a.serie].filter(Boolean).join(' / ')], ['Material / color', [a.material, a.color].filter(Boolean).join(' / ')],
    ['Dimensiones (m)', [a.alto, a.ancho, a.largo].some((v) => v != null) ? `alto ${a.alto ?? '-'} · ancho ${a.ancho ?? '-'} · largo ${a.largo ?? '-'}` : ''], ['Costo unitario (Bs)', f2(a.costo_unit)],
    ['Responsable', [a.responsable, a.cargo].filter(Boolean).join(' — ')], ['Situación', a.situacion === 'EN_ALMACEN' ? 'En almacén' : 'En uso'], ['Observación', a.observacion], ['Registrado por', a.inventariador]].filter((r) => r[1] !== ''),
  { columnStyles: { 0: { cellWidth: 45, fontStyle: 'bold' } }, tableWidth: 158 });
  const dt = (() => { try { return JSON.parse(a.datos_tec || '{}'); } catch { return {}; } })();
  const campos = CAMPOS[tf] || [];
  for (const sec of [...new Set(campos.map((c) => c.seccion))]) {
    const filas = campos.filter((c) => c.seccion === sec && dt[c.clave]).map((c) => [c.etiqueta, dt[c.clave] + (c.unidad ? ' ' + c.unidad : '')]);
    if (filas.length) y = tbl(doc, y, [sec, 'Valor'], filas, { columnStyles: { 0: { cellWidth: 70 } } });
  }
  const rutas = [a.foto_1, a.foto_2, a.foto_3, a.foto_4, a.foto_serie].filter(Boolean); const et = FOTOS[tf] || FOTOS.GENERAL;
  if (rutas.length) {
    doc.addPage(); doc.setFont('helvetica', 'bold'); doc.setFontSize(11); doc.text('REGISTRO FOTOGRÁFICO — ' + a.codigo_fmt, 10, 16);
    const cel = [[10, 22], [108, 22], [10, 150], [108, 150]]; const lista = (SLOTS[tf] || SLOTS.GENERAL).map((k) => a[k]);
    for (let i = 0; i < 4; i++) {
      if (!lista[i]) continue; const [x, yy] = cel[i]; doc.setDrawColor(150); doc.rect(x, yy, 92, 120);
      poner(doc, await imagen(lista[i]), x + 1, yy + 1, 90, 112); doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.text(et[i], x + 46, yy + 117, { align: 'center' });
    }
  }
  if (tf !== 'GENERAL') firmas(doc, 270, [{ rotulo: 'Evaluador técnico' }, { rotulo: 'Responsable del bien' }]);
  return salida(doc, `JB-Activos_ficha_${a.codigo_fmt}.pdf`, devolver);
}

// ───────────── Acta de visita ─────────────
export async function pdfActaVisita(codEdif, fechaTxt, firmantes, devolver = false) {
  const doc = nuevo(); const c = cfg(); const e = edificio(codEdif);
  let y = await cabecera(doc, 'ACTA DE VISITA', `${e.cod_edif} · ${e.descripcion}`);
  doc.setFont('helvetica', 'normal'); doc.setFontSize(10);
  const txt = `En ${e.sector || e.direccion || 'el lugar'}, a ${fechaTxt ? fecha(fechaTxt) : '____ / ____ / ________'}, personal de ${c.ejecutora || 'la empresa ejecutora'} realizó el inventario, codificación y registro fotográfico de los activos fijos de ${e.descripcion}, bajo el servicio «${c.titulo_servicio || 'Inventario de activos fijos'}». Los activos fueron identificados con stickers de código único. Se deja constancia de lo actuado y de la conformidad de los presentes.`;
  doc.text(doc.splitTextToSize(txt, 190), 10, y + 4); y += 34;
  const amb = S.ambientes.filter((m) => m.cod_edif === codEdif);
  y = tbl(doc, y, ['COD. AMBIENTE', 'AMBIENTE', 'CANTIDAD', 'RESPONSABLE'], amb.map((m) => [m.cod_amb, m.des_ambiente, S.activos.filter((a) => !a.anulado && a.cod_edif === codEdif && a.cod_amb === m.cod_amb).length, m.responsable || '']));
  const fl = (firmantes.length ? firmantes : [{}, {}]).slice(0, 6);
  for (let i = 0; i < fl.length; i += 3) y = firmas(doc, y, fl.slice(i, i + 3).map((f) => ({ rotulo: 'Firma', nombre: f.nombre, cargo: f.cargo })));
  return salida(doc, `JB-Activos_acta_visita_${codEdif}.pdf`, devolver);
}

// ───────────── Documentos de almacén ─────────────
export async function pdfDocAlmacen(d, devolver = false) {
  const doc = nuevo(); const c = cfg(); const dt = d.datos;
  let y = await cabecera(doc, NOMBRE_DOC[d.tipo].toUpperCase(), `N.º ${numeroDoc(d)}  ·  ${fecha(d.fecha)}`);
  const fil = (pares) => { y = tbl(doc, y - 3, ['Dato', 'Detalle'], pares.filter((p) => p[1]), { columnStyles: { 0: { cellWidth: 52, fontStyle: 'bold' } } }); };
  if (d.tipo === 'ACTA_PROV') {
    fil([['Proveedor', dt.proveedor], ['NIT', dt.nit], ['Documento de respaldo', `${dt.doc_tipo || ''} ${dt.doc_num || ''}`.trim()], ['Fecha de entrega', dt.fecha_entrega ? fecha(dt.fecha_entrega) : ''], ['Unidad solicitante', dt.unidad], ['Lugar de entrega', dt.lugar], ['Entrega (proveedor)', `${dt.entrega_nombre || ''} ${dt.entrega_ci ? 'C.I. ' + dt.entrega_ci : ''}`.trim()], ['Observaciones', dt.obs]]);
    let total = 0;
    y = tbl(doc, y, ['N.º', 'Cant.', 'Descripción / auxiliar', 'Marca / modelo', 'Costo unit. (Bs)', 'Total (Bs)'], d.items.map((it, i) => { const t = it.cantidad * it.costo; total += t; const x = auxiliar(it.cod_cta, it.cod_aux); return [i + 1, it.cantidad, `${it.codigo ? it.codigo + ' · ' : ''}${it.descripcion}${x && x.des_auxiliar !== it.descripcion ? ' [' + x.des_auxiliar + ']' : ''}`, [it.marca, it.modelo].filter(Boolean).join(' '), f2(it.costo), f2(t)]; }));
    doc.setFont('helvetica', 'bold'); doc.text(`TOTAL: Bs ${f2(total)}`, 200, y - 2, { align: 'right' });
    doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.text(doc.splitTextToSize('La comisión de recepción declara su CONFORMIDAD con los bienes descritos, los cuales cumplen con las especificaciones y cantidades del documento de respaldo.', 190), 10, y + 4); y += 12;
    const com = (dt.comision || []).slice(0, 3); y = firmas(doc, y, [{ rotulo: 'Entrega · Proveedor', nombre: dt.entrega_nombre }, ...com.map((m) => ({ rotulo: 'Comisión de recepción', nombre: m.nombre, cargo: m.cargo }))].slice(0, 4));
  } else if (d.tipo === 'INGRESO') {
    fil([['Acta de conformidad', dt.acta_num], ['Proveedor', dt.proveedor], ['Almacén de destino', dt.almacen]]);
    y = tbl(doc, y, ['N.º', 'Código asignado', 'Descripción', 'Marca', 'Costo (Bs)'], d.items.map((it, i) => [i + 1, it.codigo, it.descripcion, it.marca, f2(it.costo)]));
    y = firmas(doc, y, [{ rotulo: 'Responsable de almacén de activos fijos', nombre: c.jefe_unidad_af, cargo: c.cargo_jefe_unidad_af }, { rotulo: 'Encargado de recepción' }]);
  } else {
    fil([['Unidad solicitante', dt.unidad], ['Solicitud N.º / ref.', dt.solicitud], ['Destino (edificio / ambiente)', dt.destino], ['Recibe', `${dt.recibe || ''} ${dt.cargo ? '— ' + dt.cargo : ''}`.trim()], ['Observaciones', dt.obs], ...(d.tipo === 'ACTA_UNIDAD' ? [['Salida de almacén', dt.salida_num]] : [])]);
    y = tbl(doc, y, ['N.º', 'Código', 'Código anterior', 'Descripción', 'Marca', 'Costo (Bs)'], d.items.map((it, i) => [i + 1, it.codigo, it.codigo_anterior !== it.codigo ? it.codigo_anterior : '', it.descripcion, it.marca, f2(it.costo)]));
    if (d.tipo === 'ACTA_UNIDAD') { doc.setFontSize(9); doc.text(doc.splitTextToSize('La unidad solicitante recibe los activos fijos detallados, en buen estado y a su entera conformidad, y asume su custodia y responsabilidad conforme a la normativa vigente.', 190), 10, y); y += 10; }
    y = firmas(doc, y, [{ rotulo: 'Entrega · Unidad de Activos Fijos', nombre: c.jefe_unidad_af, cargo: c.cargo_jefe_unidad_af }, { rotulo: d.tipo === 'ACTA_UNIDAD' ? 'Recibe · Unidad solicitante' : 'Recibe conforme', nombre: dt.recibe, cargo: dt.cargo }]);
  }
  return salida(doc, `JB-Activos_${PREF(d)}.pdf`, devolver);
}
/** Kardex de activos fijos por auxiliar contable (ingresos, salidas y saldo en cantidad y valor). */
export async function pdfKardex(kardex, devolver = false) {
  const doc = nuevo('l'); const c = cfg();
  let y = await cabecera(doc, 'KARDEX DE ACTIVOS FIJOS POR AUXILIAR CONTABLE', `${c.unidad_af || 'Unidad de Activos Fijos'} · emitido el ${fecha()}`);
  if (!kardex.length) { doc.setFontSize(10); doc.text('Aún no hay movimientos de almacén (ingresos o salidas).', 10, y + 4); }
  for (const k of kardex) {
    if (y > 170) { doc.addPage(); y = 20; }
    doc.setFont('helvetica', 'bold'); doc.setFontSize(9.5); doc.text(`Auxiliar contable ${k.codigo} · ${k.des_aux}   (cuenta ${k.cod_cta} ${k.des_cta})`, 10, y + 2); doc.setFont('helvetica', 'normal');
    y = tbl(doc, y + 4, ['Fecha', 'Documento', 'Detalle', 'Códigos de activo', 'Entra', 'Sale', 'Saldo', 'Entrada Bs', 'Salida Bs', 'Saldo Bs'],
      [...k.movs.map((m) => [fecha(m.fecha), m.documento, m.detalle, m.codigos.join(', '), m.ingreso ? m.cantidad : '', m.ingreso ? '' : m.cantidad, m.saldo, m.ingreso ? f2(m.valor) : '', m.ingreso ? '' : f2(m.valor), f2(m.saldoValor)]),
        ['', '', 'TOTALES', '', k.entradas, k.salidas, k.saldo, '', '', f2(k.saldoValor)]],
      { styles: { fontSize: 7.5, cellPadding: 1.4 }, columnStyles: { 3: { cellWidth: 60 } } });
  }
  y = firmas(doc, y + 8, [{ rotulo: 'Responsable de almacén', nombre: c.jefe_unidad_af, cargo: c.cargo_jefe_unidad_af }, { rotulo: 'Vo.Bo. Jefe de la unidad' }]);
  return salida(doc, 'JB-Activos_KARDEX_AUXILIAR_CONTABLE.pdf', devolver);
}
const PREF = (d) => numeroDoc(d).replace('/', '-');
void fmtCodigo;
