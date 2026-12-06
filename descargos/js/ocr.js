'use strict';
// Lectura de comprobantes: OCR en el telefono (Tesseract, sin internet) + codigo QR de la factura boliviana.
const OCR = {
  worker: null, cargando: null, onProgreso: null,
  async iniciar() {
    if (this.worker) return this.worker;
    if (this.cargando) return this.cargando;
    const base = new URL('vendor/tess/', location.href).href;
    this.cargando = Tesseract.createWorker('spa', 1, {
      workerPath: base + 'worker.min.js', corePath: base, langPath: base, gzip: true, cacheMethod: 'none',
      logger: m => { if (this.onProgreso && m.status === 'recognizing text') this.onProgreso(m.progress); }
    }).then(async w => { await w.setParameters({ tessedit_pageseg_mode: '6', preserve_interword_spaces: '1' }); this.worker = w; return w; });
    return this.cargando;
  },
  async leer(canvas) { const w = await this.iniciar(); const r = await w.recognize(canvas); return r.data.text || ''; },
  async qr(bitmap) {
    try {
      if (!('BarcodeDetector' in window)) return null;
      const det = new BarcodeDetector({ formats: ['qr_code'] }); const r = await det.detect(bitmap);
      for (const b of r) {
        const t = b.rawValue || ''; let q; try { q = new URL(t).searchParams; } catch (e) { continue; }
        const g = k => q.get(k) || q.get(k.toUpperCase()) || '';
        if (g('nit') || g('cuf')) return { nit: g('nit'), cuf: g('cuf'), nro: g('numero') };
      }
    } catch (e) { /* sin QR: se usa solo el OCR */ }
    return null;
  },
  monto(s) {
    s = s.replace(/[^\d.,]/g, ''); if (!s) return 0;
    const dec = s.match(/[.,](\d{2})$/);
    if (dec) { const ent = s.slice(0, -3).replace(/[.,]/g, ''); return parseFloat(ent + '.' + dec[1]) || 0; }
    return parseFloat(s.replace(/[.,]/g, '')) || 0;
  },
  parse(texto, cfg) {
    const t = texto.replace(/\r/g, ''), lineas = t.split('\n').map(l => l.trim()).filter(Boolean), up = t.toUpperCase();
    const o = { tipoDoc: 'factura', proveedor: '', nit: '', nro: '', cuf: '', fecha: '', monto: '', entidadOk: null };
    // tipo
    if (/DEP[OÓ]SITO/.test(up) && !/FACTURA/.test(up)) o.tipoDoc = 'deposito';
    else if (/RECIBO/.test(up) && !/FACTURA/.test(up)) o.tipoDoc = 'recibo';
    else if (/(BOLETO|PASAJE)/.test(up) && !/FACTURA/.test(up)) o.tipoDoc = 'boleto';
    else if (!/FACTURA/.test(up) && !/\bNIT\b/.test(up)) o.tipoDoc = 'recibo';
    // NIT (el primero es el del emisor; el segundo suele ser el del cliente)
    const nits = [...up.matchAll(/N\s*\.?\s*I\s*\.?\s*T\s*\.?\s*(?:\/\s*(?:CI|C\.I\.|CEX)[^\d]{0,8})?[:.\s#-]*(\d{5,15})/g)].map(m => m[1]);
    if (nits.length) o.nit = nits[0];
    const enNits = cfg && cfg.entidad.nit ? (up.replace(/\D/g, ' ').includes(cfg.entidad.nit) || nits.includes(cfg.entidad.nit)) : null;
    o.entidadOk = enNits;
    // N° de factura
    let m = up.match(/FACTURA[ \t]*(?:N[^\dA-Z\s]{0,2}|NRO\.?|NO\.?|NUM\w*)?[ \t:.\-]*(\d{1,12})\b/) || up.match(/\bN[^\dA-Z\s]{1,2}[ \t.:-]*(\d{1,12})\b/);
    if (m) o.nro = m[1];
    // CUF / autorizacion
    m = up.match(/(?:C[OÓ]D(?:IGO|\.)?\s*(?:DE\s*)?AUTORIZACI[OÓ]N|CUF|AUTORIZACI[OÓ]N)[^A-Z0-9]{0,12}([A-F0-9 ]{12,})/);
    if (m) o.cuf = m[1].replace(/\s/g, '');
    // fecha
    m = t.match(/(\d{1,2})\s*[\/\-.]\s*(\d{1,2})\s*[\/\-.]\s*(\d{4})/) ;
    if (m) { const [_, d, mo, y] = m; if (+mo >= 1 && +mo <= 12 && +d >= 1 && +d <= 31) o.fecha = `${y}-${mo.padStart(2, '0')}-${d.padStart(2, '0')}`; }
    else if ((m = t.match(/(\d{4})-(\d{2})-(\d{2})/))) o.fecha = m[0];
    // monto: lineas con TOTAL (sin SUBTOTAL), el mayor
    let best = 0;
    lineas.forEach(l => { const u = l.toUpperCase(); if (/TOTAL/.test(u) && !/SUB\s*TOTAL|DESCUENTO|IVA|CR[EÉ]DITO/.test(u)) { const nums = u.match(/\d[\d.,]*\d/g) || []; nums.forEach(n => { const v = this.monto(n); if (v > best && v < 1e8) best = v; }); } });
    if (!best) { (t.match(/\d{1,3}(?:[.,]\d{3})*[.,]\d{2}\b/g) || []).forEach(n => { const v = this.monto(n); if (v > best && v < 1e7) best = v; }); }
    if (best) o.monto = best.toFixed(2);
    // proveedor: primera linea con letras (≥4) que no sea una palabra clave
    const mal = /^(FACTURA|NIT|ORIGINAL|COPIA|SUCURSAL|CASA MATRIZ|N[°º]|COD|FECHA|S\.?A\.?$)/i;
    o.proveedor = (lineas.find(l => /[A-ZÁÉÍÓÚÑa-z]{4,}/.test(l) && !mal.test(l) && l.length > 3) || '').replace(/[|_*]+/g, '').slice(0, 70);
    return o;
  }
};
