'use strict';
// Modelo neutro de documento -> PDF (jsPDF) y Word (docx). Un solo contenido, dos formatos.
const DOCS = {
  modelo(d, cfg) {
    const T = R.TIPOS[d.tipo], v = d.datos, r = R.resumen(d, cfg), ent = cfg.entidad, B = [];
    const lugar = [ent.ciudad, ent.depto].filter(Boolean).join(', ');
    const th = ['N°', 'Fecha', 'Tipo', 'Proveedor / Detalle', 'NIT', 'N° doc.', 'Monto (Bs)'];
    const filas = d.comp.map((c, i) => [String(i + 1), U.fecha(c.fecha), R.TIPODOC[c.tipoDoc].replace(/ \(.*\)/, ''), [c.proveedor, c.concepto].filter(Boolean).join(' - '), c.nit || '', c.nro || '', (c.tipoDoc === 'deposito' ? '-' : '') + U.bs(c.monto)]);
    const firmaResp = [v.nombre || '________________', v.cargo || '', 'C.I. ' + (v.ci || '')];
    const firma = (rol, p) => [p.nombre || '________________', p.cargo || '', rol];
    // ---------- 1. FORMULARIO ----------
    B.push({ t: 'head' }, { t: 'title', text: T.doc, sub: 'N° ' + d.nro });
    const kv = [['Responsable', v.nombre], ['Cargo', v.cargo], ['C.I.', v.ci], ['Unidad', v.unidad]];
    if (d.tipo === 'viaticos') kv.push(['Destino', v.destino], ['Medio de transporte', v.medio], ['Salida', U.fecha(v.fSalida) + ' ' + (v.hSalida || '')], ['Retorno', U.fecha(v.fRetorno) + ' ' + (v.hRetorno || '')], ['Autorización / Orden de viaje', v.nroAut], ['Objetivo del viaje', v.objeto]);
    else if (d.tipo === 'avance') kv.push(['Autorización / Resolución', v.nroAut], ['Fecha de recepción', U.fecha(v.fRecepcion)], ['Destino del fondo', v.objeto], ['', '']);
    else kv.push(['Resolución de creación', v.nroAut], ['N° de reposición', v.nroReposicion], ['Periodo rendido', U.fecha(v.desde) + ' al ' + U.fecha(v.hasta)], ['Destino del fondo', v.objeto]);
    const par = []; for (let i = 0; i < kv.length; i += 2) par.push([kv[i][0], kv[i][1] || '', (kv[i + 1] || ['', ''])[0], (kv[i + 1] || ['', ''])[1] || '']);
    B.push({ t: 'table', widths: [.19, .31, .19, .31], rows: par, boldCols: [0, 2], shadeCols: [0, 2] });
    B.push({ t: 'p', text: 'DETALLE DE COMPROBANTES', bold: true, gap: 3 });
    B.push({ t: 'table', widths: [.05, .1, .12, .31, .12, .1, .2], head: th, rows: filas.length ? filas : [['', '', '', 'Sin comprobantes', '', '', '']], align: ['c', 'c', 'l', 'l', 'l', 'l', 'r'], small: true });
    const res = [];
    res.push(['Monto recibido', U.bs(r.recibido)]);
    if (d.tipo === 'viaticos') { res.push(['Viático liquidado (' + (r.viat.ok ? r.viat.noches + ' noche(s)' : 's/d') + ')', U.bs(r.viatico)]); res.push(['Gastos con comprobantes', U.bs(r.gastos)]); }
    else res.push(['Total gastos justificados', U.bs(r.gastos)]);
    res.push(['TOTAL JUSTIFICADO', U.bs(r.justificado)]);
    if (d.tipo === 'rotativo') { res.push(['Monto a reponer', U.bs(r.gastos)]); res.push(['Efectivo en caja', U.bs(Math.max(0, r.saldo))]); }
    else if (r.saldo > 0.005) { res.push(['SALDO A DEVOLVER A LA ENTIDAD', U.bs(r.saldo)]); if (r.depositos) res.push(['Depositado (boleta)', U.bs(r.depositos)]); if (r.pendiente > 0.005) res.push(['Pendiente de depósito', U.bs(r.pendiente)]); }
    else if (r.saldo < -0.005) res.push(['SALDO A FAVOR DEL RESPONSABLE (reembolso)', U.bs(-r.saldo)]);
    else res.push(['SALDO', '0,00']);
    B.push({ t: 'table', widths: [.7, .3], rows: res, boldCols: [0], align: ['l', 'r'], narrow: true, boldLast: true });
    B.push({ t: 'p', text: 'Son: ' + U.literal(d.tipo === 'rotativo' ? r.gastos : r.justificado) + ' (total justificado)', size: 9, gap: 2 });
    B.push({ t: 'p', text: (lugar ? lugar + ', ' : '') + U.fechaLarga(U.hoy()), gap: 4, align: 'r', size: 9 });
    B.push({ t: 'sign', cols: [firma('Responsable del descargo', { nombre: v.nombre, cargo: v.cargo }), firma('Jefe inmediato superior / Autoridad', cfg.autoridad), firma('Responsable Administrativo - Financiero', cfg.financiero)] });
    B.push({ t: 'pb' });
    // ---------- 2. INFORME ----------
    B.push({ t: 'head' }, { t: 'title', text: 'INFORME DE DESCARGO', sub: 'N° ' + d.nro });
    B.push({ t: 'table', widths: [.14, .86], boldCols: [0], shadeCols: [0], rows: [
      ['A:', [cfg.autoridad.nombre, cfg.autoridad.cargo].filter(Boolean).join(' - ')],
      ['DE:', [v.nombre, v.cargo].filter(Boolean).join(' - ')],
      ['REF.:', T.doc.replace('RENDICIÓN', 'Rendición').replace('DESCARGO', 'Descargo').replace('DE VIÁTICOS', 'de viáticos').replace('DE FONDO EN AVANCE', 'de fondo en avance').replace('DE FONDO ROTATIVO', 'de fondo rotativo') + (v.objeto ? ': ' + v.objeto : '')],
      ['FECHA:', (lugar ? lugar + ', ' : '') + U.fechaLarga(U.hoy())]] });
    const bsTxt = x => `Bs ${U.bs(x)} (${U.literal(x)})`;
    let ant;
    if (d.tipo === 'viaticos') ant = `En cumplimiento de ${v.nroAut ? 'la autorización de viaje ' + v.nroAut : 'la autorización de viaje correspondiente'}, me trasladé a ${v.destino || '____'} desde el ${U.fechaLarga(v.fSalida)} hasta el ${U.fechaLarga(v.fRetorno)}, con el siguiente objetivo: ${v.objeto || '____'}. Para el efecto se me asignó la suma de ${bsTxt(r.recibido)}.`;
    else if (d.tipo === 'avance') ant = `Mediante ${v.nroAut ? v.nroAut : 'la autorización correspondiente'}, recibí el ${U.fechaLarga(v.fRecepcion)} la suma de ${bsTxt(r.recibido)} en calidad de Fondo en Avance, destinado a: ${v.objeto || '____'}.`;
    else ant = `Como responsable del Fondo Rotativo${v.nroAut ? ' (' + v.nroAut + ')' : ''}, por un monto de ${bsTxt(r.recibido)}, presento la rendición ${v.nroReposicion ? 'N° ' + v.nroReposicion + ' ' : ''}correspondiente al periodo del ${U.fecha(v.desde)} al ${U.fecha(v.hasta)}, destinada a: ${v.objeto || '____'}.`;
    B.push({ t: 'p', text: '1. ANTECEDENTES', bold: true, gap: 4 }, { t: 'p', text: ant, just: true });
    B.push({ t: 'p', text: d.tipo === 'viaticos' ? '2. ACTIVIDADES REALIZADAS Y RESULTADOS' : '2. DESCRIPCIÓN DEL USO DE LOS FONDOS', bold: true, gap: 3 }, { t: 'p', text: d.informe.actividades || '____', just: true });
    const porRubro = {}; d.comp.filter(c => c.tipoDoc !== 'deposito').forEach(c => { const k = c.rubro || 'Otros gastos'; porRubro[k] = (porRubro[k] || 0) + U.num(c.monto); });
    const rubros = Object.entries(porRubro).map(([k, m]) => [k, U.bs(m)]);
    if (d.tipo === 'viaticos' && r.viatico) rubros.unshift(['Viático (' + (r.viat.noches ? r.viat.noches + ' noche(s) + día de retorno' : 'viaje sin pernocte') + ')', U.bs(r.viatico)]);
    rubros.push(['TOTAL', U.bs(r.justificado)]);
    B.push({ t: 'p', text: '3. DETALLE DEL DESCARGO', bold: true, gap: 3 }, { t: 'p', text: `Se presentan ${d.comp.filter(c => c.tipoDoc !== 'deposito').length} comprobante(s) de respaldo, cuyas fotografías se adjuntan como anexo, por los siguientes conceptos:`, just: true });
    B.push({ t: 'table', widths: [.75, .25], head: ['Concepto', 'Monto (Bs)'], rows: rubros, align: ['l', 'r'], boldLast: true, narrow: true });
    let con;
    if (d.tipo === 'rotativo') con = `Los gastos rendidos ascienden a ${bsTxt(r.gastos)}, por lo que solicito la reposición de dicho monto. El efectivo en caja es de Bs ${U.bs(Math.max(0, r.saldo))}.`;
    else if (r.saldo > 0.005) { const dep = d.comp.find(c => c.tipoDoc === 'deposito'); con = `Los gastos justificados ascienden a ${bsTxt(r.justificado)}, resultando un saldo no utilizado de ${bsTxt(r.saldo)}` + (r.depositos > 0.005 ? `, que fue depositado mediante boleta${dep && dep.nro ? ' N° ' + dep.nro : ''} por Bs ${U.bs(r.depositos)}.` : ', que será devuelto a la entidad.'); }
    else if (r.saldo < -0.005) con = `Los gastos justificados ascienden a ${bsTxt(r.justificado)}, superando en ${bsTxt(-r.saldo)} el monto recibido, por lo que solicito el reembolso correspondiente.`;
    else con = `Los gastos justificados ascienden a ${bsTxt(r.justificado)}, monto que coincide con lo recibido, sin saldos pendientes.`;
    B.push({ t: 'p', text: '4. CONCLUSIÓN', bold: true, gap: 3 }, { t: 'p', text: con + (d.informe.conclusion ? ' ' + d.informe.conclusion : '') + ' Es cuanto informo para los fines consiguientes.', just: true });
    B.push({ t: 'sign', cols: [firmaResp], gap: 14 });
    // ---------- 3. ANEXO ----------
    const imgs = d.comp.filter(c => c.foto).map((c, i) => ({ src: c.foto, w: c.w, h: c.h, caption: `Comprobante ${d.comp.indexOf(c) + 1}: ${R.TIPODOC[c.tipoDoc].replace(/ \(.*\)/, '')} - ${c.proveedor || ''} - Bs ${U.bs(c.monto)}` }));
    if (imgs.length) { B.push({ t: 'pb' }, { t: 'head' }, { t: 'title', text: 'ANEXO: RESPALDOS FOTOGRÁFICOS', sub: 'N° ' + d.nro }, { t: 'images', items: imgs }); }
    return B;
  },
  nombreArchivo(d, ext) { return `${d.nro}_${R.TIPOS[d.tipo].nombre.replace(/\s+/g, '-')}.${ext}`; },

  // ====================== PDF ======================
  pdf(d, cfg) {
    const { jsPDF } = window.jspdf, doc = new jsPDF({ unit: 'mm', format: 'letter' });
    const PW = 215.9, PH = 279.4, M = 18, W = PW - 2 * M, BOT = PH - 18; let y = M;
    const B = this.modelo(d, cfg);
    const nueva = () => { doc.addPage(); y = M; };
    const need = h => { if (y + h > BOT) nueva(); };
    const txt = (s, w, size, bold) => { doc.setFont('helvetica', bold ? 'bold' : 'normal'); doc.setFontSize(size); return doc.splitTextToSize(String(s ?? ''), w); };
    for (const b of B) {
      if (b.t === 'pb') { nueva(); continue; }
      if (b.t === 'head') {
        let x = M; if (cfg.logo) { const hh = 17, ww = Math.min(34, hh * (cfg.logoRel || 1)); try { doc.addImage(cfg.logo, /png/i.test(cfg.logo.slice(0, 20)) ? 'PNG' : 'JPEG', M, y, ww, hh); x = M + ww + 4; } catch (e) { } }
        doc.setFont('helvetica', 'bold'); doc.setFontSize(12); doc.text(cfg.entidad.nombre || 'GOBIERNO AUTÓNOMO MUNICIPAL', x, y + 6);
        doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.text([cfg.entidad.nit ? 'NIT: ' + cfg.entidad.nit : '', [cfg.entidad.ciudad, cfg.entidad.depto].filter(Boolean).join(' - ')].filter(Boolean), x, y + 11);
        y += 21; doc.setDrawColor(11, 93, 107); doc.setLineWidth(.6); doc.line(M, y - 2, PW - M, y - 2); y += 3; continue;
      }
      if (b.t === 'title') { doc.setFont('helvetica', 'bold'); doc.setFontSize(14); doc.text(b.text, PW / 2, y, { align: 'center' }); y += 6; if (b.sub) { doc.setFontSize(10); doc.text(b.sub, PW / 2, y, { align: 'center' }); y += 6; } y += 2; continue; }
      if (b.t === 'p') {
        const size = b.size || 10, L = txt(b.text, W, size, b.bold), lh = size * 0.4 + 0.9; y += b.gap || 0; need(lh * Math.min(L.length, 3) + 1);
        for (const l of L) { need(lh); doc.setFont('helvetica', b.bold ? 'bold' : 'normal'); doc.setFontSize(size);
          if (b.align === 'r') doc.text(l, PW - M, y + 3, { align: 'right' }); else doc.text(l, M, y + 3, b.just && l !== L[L.length - 1] ? { align: 'justify', maxWidth: W } : undefined); y += lh; }
        y += 1.5; continue;
      }
      if (b.t === 'table') {
        const size = b.small ? 7.6 : 9, lh = size * 0.4 + 0.8, widths = b.widths.map(f => f * W * (b.narrow ? 1 : 1)); const tw = b.narrow ? W * 0.7 : W; const cw = b.widths.map(f => f * tw);
        const x0 = b.narrow ? PW - M - tw : M;
        const fila = (cells, opt) => {
          const Ls = cells.map((c, i) => txt(c, cw[i] - 3, size, opt.bold || (b.boldCols || []).includes(i))), n = Math.max(...Ls.map(l => l.length)), h = n * lh + 2.4;
          need(h); let x = x0;
          cells.forEach((c, i) => {
            if (opt.head || (b.shadeCols || []).includes(i)) { doc.setFillColor(226, 238, 240); doc.rect(x, y, cw[i], h, 'F'); }
            doc.setDrawColor(150); doc.setLineWidth(.2); doc.rect(x, y, cw[i], h);
            doc.setFont('helvetica', opt.bold || (b.boldCols || []).includes(i) ? 'bold' : 'normal'); doc.setFontSize(size);
            const al = (b.align || [])[i] || 'l', tx = al === 'r' ? x + cw[i] - 1.5 : al === 'c' ? x + cw[i] / 2 : x + 1.5;
            Ls[i].forEach((l, k) => doc.text(l, tx, y + 3.4 + k * lh, { align: al === 'r' ? 'right' : al === 'c' ? 'center' : 'left' })); x += cw[i];
          }); y += h;
        };
        if (b.head) fila(b.head, { head: true, bold: true });
        b.rows.forEach((r, i) => { const h0 = y; if (y + 12 > BOT && b.head) { nueva(); fila(b.head, { head: true, bold: true }); } fila(r, { bold: b.boldLast && i === b.rows.length - 1 }); });
        y += 3; continue;
      }
      if (b.t === 'sign') {
        const n = b.cols.length, cw = W / n; y += b.gap ?? 20; need(24);
        b.cols.forEach((c, i) => { const cx = M + cw * i + cw / 2; doc.setDrawColor(0); doc.setLineWidth(.3); doc.line(cx - cw / 2 + 5, y, cx + cw / 2 - 5, y);
          doc.setFont('helvetica', 'bold'); doc.setFontSize(8.5); const l1 = doc.splitTextToSize(c[0], cw - 8); doc.text(l1, cx, y + 4, { align: 'center' });
          doc.setFont('helvetica', 'normal'); doc.setFontSize(8); let yy = y + 4 + l1.length * 3.6; c.slice(1).filter(Boolean).forEach(s => { const L = doc.splitTextToSize(s, cw - 8); doc.text(L, cx, yy, { align: 'center' }); yy += L.length * 3.4; }); });
        y += 24; continue;
      }
      if (b.t === 'images') {
        const cw = (W - 6) / 2, ch = 100;
        for (let i = 0; i < b.items.length; i += 2) {
          need(ch + 12);
          [b.items[i], b.items[i + 1]].forEach((it, k) => { if (!it) return; const s = Math.min(cw / it.w, ch / it.h), w = it.w * s, h = it.h * s, x = M + k * (cw + 6);
            doc.setDrawColor(180); doc.rect(x, y, cw, ch); doc.addImage(it.src, 'JPEG', x + (cw - w) / 2, y + (ch - h) / 2, w, h);
            doc.setFont('helvetica', 'normal'); doc.setFontSize(7.5); doc.text(doc.splitTextToSize(it.caption, cw), x, y + ch + 3.5); });
          y += ch + 12;
        }
      }
    }
    const n = doc.getNumberOfPages(); for (let i = 1; i <= n; i++) { doc.setPage(i); doc.setFont('helvetica', 'normal'); doc.setFontSize(7.5); doc.setTextColor(120);
      doc.text(`${d.nro} - Página ${i} de ${n}`, PW - M, PH - 9, { align: 'right' }); doc.text('Generado con Descargos Municipales', M, PH - 9); doc.setTextColor(0); }
    return doc.output('blob');
  },

  // ====================== WORD ======================
  async word(d, cfg) {
    const X = window.docx, B = this.modelo(d, cfg), CW = 10240, out = [];
    const run = (t, o = {}) => new X.TextRun({ text: String(t ?? ''), font: 'Arial', size: o.size || 20, bold: !!o.bold, color: o.color });
    const par = (t, o = {}) => new X.Paragraph({ alignment: o.align || (o.just ? X.AlignmentType.JUSTIFIED : X.AlignmentType.LEFT), spacing: { before: (o.gap || 0) * 56, after: 80 }, children: [run(t, o)] });
    const bor = { style: X.BorderStyle.SINGLE, size: 4, color: '999999' }, borders = { top: bor, bottom: bor, left: bor, right: bor };
    for (const b of B) {
      if (b.t === 'pb') { out.push(new X.Paragraph({ children: [new X.PageBreak()] })); continue; }
      if (b.t === 'head') {
        const cells = []; const kids = [];
        if (cfg.logo) { const hh = 56, ww = Math.min(110, Math.round(hh * (cfg.logoRel || 1))); kids.push(new X.ImageRun({ type: /png/i.test(cfg.logo.slice(0, 20)) ? 'png' : 'jpg', data: U.dataURLaBytes(cfg.logo), transformation: { width: ww, height: hh } })); }
        const left = new X.TableCell({ width: { size: 1800, type: X.WidthType.DXA }, borders: { top: {}, bottom: {}, left: {}, right: {} }, children: [new X.Paragraph({ children: kids })] });
        const right = new X.TableCell({ width: { size: CW - 1800, type: X.WidthType.DXA }, borders: { top: {}, bottom: {}, left: {}, right: {} }, children: [par(cfg.entidad.nombre || 'GOBIERNO AUTÓNOMO MUNICIPAL', { bold: true, size: 26 }), par([cfg.entidad.nit ? 'NIT: ' + cfg.entidad.nit : '', [cfg.entidad.ciudad, cfg.entidad.depto].filter(Boolean).join(' - ')].filter(Boolean).join('   '), { size: 18 })] });
        const nb = { style: X.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
        out.push(new X.Table({ width: { size: CW, type: X.WidthType.DXA }, columnWidths: [1800, CW - 1800], borders: { top: nb, bottom: { style: X.BorderStyle.SINGLE, size: 12, color: '0B5D6B' }, left: nb, right: nb, insideHorizontal: nb, insideVertical: nb }, rows: [new X.TableRow({ children: [left, right] })] }), par('')); continue;
      }
      if (b.t === 'title') { out.push(par(b.text, { bold: true, size: 28, align: X.AlignmentType.CENTER })); if (b.sub) out.push(par(b.sub, { bold: true, align: X.AlignmentType.CENTER })); continue; }
      if (b.t === 'p') { out.push(par(b.text, { bold: b.bold, size: (b.size || 10) * 2, gap: b.gap, just: b.just, align: b.align === 'r' ? X.AlignmentType.RIGHT : undefined })); continue; }
      if (b.t === 'table') {
        const tw = b.narrow ? Math.round(CW * .7) : CW, cw = b.widths.map(f => Math.round(f * tw)), size = b.small ? 15 : 18;
        const mk = (cells, o) => new X.TableRow({ cantSplit: true, tableHeader: !!o.head, children: cells.map((c, i) => new X.TableCell({ width: { size: cw[i], type: X.WidthType.DXA }, borders, margins: { top: 40, bottom: 40, left: 80, right: 80 },
          shading: (o.head || (b.shadeCols || []).includes(i)) ? { type: X.ShadingType.CLEAR, fill: 'E2EEF0', color: 'auto' } : undefined,
          children: [new X.Paragraph({ alignment: ((b.align || [])[i] === 'r') ? X.AlignmentType.RIGHT : ((b.align || [])[i] === 'c') ? X.AlignmentType.CENTER : X.AlignmentType.LEFT, children: [run(c, { size, bold: o.bold || (b.boldCols || []).includes(i) })] })] })) });
        const rows = []; if (b.head) rows.push(mk(b.head, { head: true, bold: true })); b.rows.forEach((r, i) => rows.push(mk(r, { bold: b.boldLast && i === b.rows.length - 1 })));
        out.push(new X.Table({ width: { size: tw, type: X.WidthType.DXA }, columnWidths: cw, alignment: b.narrow ? X.AlignmentType.RIGHT : X.AlignmentType.LEFT, rows }), par('')); continue;
      }
      if (b.t === 'sign') {
        const n = b.cols.length, w = Math.floor(CW / n), nb = { style: X.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
        const line = { style: X.BorderStyle.SINGLE, size: 6, color: '000000' };
        out.push(par('', { gap: (b.gap ?? 20) / 3 }), new X.Table({ width: { size: w * n, type: X.WidthType.DXA }, columnWidths: Array(n).fill(w),
          borders: { top: nb, bottom: nb, left: nb, right: nb, insideHorizontal: nb, insideVertical: nb },
          rows: [new X.TableRow({ cantSplit: true, children: b.cols.map(c => new X.TableCell({ width: { size: w, type: X.WidthType.DXA }, borders: { top: line, bottom: nb, left: nb, right: nb }, margins: { left: 120, right: 120 },
            children: [new X.Paragraph({ alignment: X.AlignmentType.CENTER, children: [run(c[0], { bold: true, size: 17 })] }), ...c.slice(1).filter(Boolean).map(s => new X.Paragraph({ alignment: X.AlignmentType.CENTER, children: [run(s, { size: 16 })] }))] })) })] }), par(''));
        continue;
      }
      if (b.t === 'images') {
        const cw = Math.floor(CW / 2), mx = 300, my = 290, rows = [];
        const nb = { style: X.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
        for (let i = 0; i < b.items.length; i += 2) rows.push(new X.TableRow({ cantSplit: true, children: [b.items[i], b.items[i + 1]].map(it => new X.TableCell({ width: { size: cw, type: X.WidthType.DXA }, borders: { top: nb, bottom: nb, left: nb, right: nb }, margins: { top: 60, bottom: 160, left: 60, right: 60 },
          children: it ? [new X.Paragraph({ alignment: X.AlignmentType.CENTER, children: [new X.ImageRun({ type: 'jpg', data: U.dataURLaBytes(it.src), transformation: { width: Math.round(it.w * Math.min(mx / it.w, my / it.h)), height: Math.round(it.h * Math.min(mx / it.w, my / it.h)) } })] }), par(it.caption, { size: 15 })] : [new X.Paragraph('')] })) }));
        out.push(new X.Table({ width: { size: cw * 2, type: X.WidthType.DXA }, columnWidths: [cw, cw], rows }));
      }
    }
    const pie = new X.Footer({ children: [new X.Paragraph({ alignment: X.AlignmentType.RIGHT, children: [new X.TextRun({ font: 'Arial', size: 15, color: '777777', children: [d.nro + ' - Página ', X.PageNumber.CURRENT, ' de ', X.PageNumber.TOTAL_PAGES] })] })] });
    const docum = new X.Document({ creator: 'Descargos Municipales', title: R.TIPOS[d.tipo].doc + ' ' + d.nro, sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1000, bottom: 1000, left: 1000, right: 1000 } } }, footers: { default: pie }, children: out }] });
    return X.Packer.toBlob(docum);
  }
};
