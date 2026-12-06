'use strict';
const U = {
  esc: s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])),
  num: v => { const n = parseFloat(String(v ?? '').replace(',', '.')); return isFinite(n) ? n : 0; },
  bs: n => (Math.round((Number(n) || 0) * 100) / 100).toLocaleString('es-BO', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
  hoy: () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); },
  fecha: iso => { if (!iso) return ''; const [y, m, d] = iso.split('-'); return `${d}/${m}/${y}`; },
  MESES: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
  fechaLarga(iso) { if (!iso) return ''; const [y, m, d] = iso.split('-').map(Number); return `${d} de ${this.MESES[m - 1]} de ${y}`; },
  toDate: iso => { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d); },
  diasEntre(a, b) { return Math.round((this.toDate(b) - this.toDate(a)) / 86400000); },
  sumarHabiles(iso, n) { const d = this.toDate(iso); let k = 0; while (k < n) { d.setDate(d.getDate() + 1); if (d.getDay() % 6) k++; } return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); },
  habilesEntre(a, b) { // a<b: dias habiles transcurridos de a hasta b
    let d = this.toDate(a); const f = this.toDate(b); let k = 0; const s = d <= f ? 1 : -1;
    while (s > 0 ? d < f : d > f) { d.setDate(d.getDate() + s); if (d.getDay() % 6) k += s; } return k;
  },
  uid: () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2)),
  literal(n) {
    n = Math.round((+n || 0) * 100) / 100; const ent = Math.floor(n), cen = Math.round((n - ent) * 100);
    const t = this._txt(ent); return t.charAt(0).toUpperCase() + t.slice(1) + ' ' + String(cen).padStart(2, '0') + '/100 Bolivianos';
  },
  _u: ['', 'uno', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve', 'diez', 'once', 'doce', 'trece', 'catorce', 'quince', 'dieciséis', 'diecisiete', 'dieciocho', 'diecinueve', 'veinte', 'veintiuno', 'veintidós', 'veintitrés', 'veinticuatro', 'veinticinco', 'veintiséis', 'veintisiete', 'veintiocho', 'veintinueve'],
  _t: ['', '', '', 'treinta', 'cuarenta', 'cincuenta', 'sesenta', 'setenta', 'ochenta', 'noventa'],
  _c: ['', 'ciento', 'doscientos', 'trescientos', 'cuatrocientos', 'quinientos', 'seiscientos', 'setecientos', 'ochocientos', 'novecientos'],
  _m1000(n) {
    if (n === 100) return 'cien'; const c = Math.floor(n / 100), r = n % 100; let s = c ? this._c[c] + ' ' : '';
    if (r < 30) s += this._u[r]; else { s += this._t[Math.floor(r / 10)]; if (r % 10) s += ' y ' + this._u[r % 10]; } return s.trim();
  },
  _ap: s => s.replace(/veintiuno$/, 'veintiún').replace(/uno$/, 'un'),
  _txt(n) {
    if (n === 0) return 'cero'; let s = '';
    const mi = Math.floor(n / 1e6); n %= 1e6; const k = Math.floor(n / 1000); n %= 1000;
    if (mi) s += (mi === 1 ? 'un millón' : this._ap(this._m1000(mi)) + ' millones') + ' ';
    if (k) s += (k === 1 ? 'mil' : this._ap(this._m1000(k)) + ' mil') + ' ';
    if (n) s += this._m1000(n); return s.trim();
  },
  // Lee la imagen respetando la orientacion EXIF; devuelve foto reducida (para guardar) y lienzo para OCR
  async cargarImagen(file) {
    let bmp;
    try { bmp = await createImageBitmap(file, { imageOrientation: 'from-image' }); }
    catch (e) { bmp = await new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = URL.createObjectURL(file); }); }
    const W = bmp.width || bmp.naturalWidth, H = bmp.height || bmp.naturalHeight;
    const dib = (max, filtro) => {
      const k = Math.min(1, max / Math.max(W, H)); const c = document.createElement('canvas');
      c.width = Math.round(W * k); c.height = Math.round(H * k); const x = c.getContext('2d', { willReadFrequently: true });
      x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(bmp, 0, 0, c.width, c.height);
      if (filtro) { const im = x.getImageData(0, 0, c.width, c.height), p = im.data; let lo = 255, hi = 0;
        for (let i = 0; i < p.length; i += 4) { const g = (p[i] * .3 + p[i + 1] * .59 + p[i + 2] * .11) | 0; p[i] = g; if (g < lo) lo = g; if (g > hi) hi = g; }
        const r = Math.max(40, hi - lo);
        for (let i = 0; i < p.length; i += 4) { const g = Math.max(0, Math.min(255, (p[i] - lo) * 255 / r)); p[i] = p[i + 1] = p[i + 2] = g; }
        x.putImageData(im, 0, 0); }
      return c;
    };
    const guardar = dib(1280, false), ocr = dib(2200, true);
    return { foto: guardar.toDataURL('image/jpeg', 0.78), w: guardar.width, h: guardar.height, ocr, original: bmp };
  },
  descargar(blob, nombre) {
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
  },
  dataURLaBytes(u) { const b = atob(u.split(',')[1]); const a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; }
};
