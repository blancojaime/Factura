(function () {
  'use strict';
  var $ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };

  // Vista previa del formato del CITE (Administración → Entidad)
  (function () {
    var f = document.getElementById('cite_formato'), d = document.getElementById('cite_digitos'), o = document.getElementById('cite_ejemplo');
    if (!f || !d || !o) return;
    function ver() { var n = '1'.padStart(Number(d.value), '0'); o.textContent = f.value.replace(/\{OFICINA\}/g, 'SMAF').replace(/\{TIPO\}/g, 'INF').replace(/\{N\}/g, n).replace(/\{(AÑO|ANIO)\}/g, String(new Date().getFullYear())).replace(/\{ENTIDAD\}/g, 'GAML'); }
    f.addEventListener('input', ver); d.addEventListener('change', ver);
  })();

  // Filtro instantáneo de listas/tablas
  $('[data-filtro]').forEach(function (inp) {
    inp.addEventListener('input', function () {
      var q = inp.value.toLowerCase();
      $(inp.getAttribute('data-filtro')).forEach(function (el) { el.style.display = el.textContent.toLowerCase().indexOf(q) >= 0 ? '' : 'none'; });
    });
  });

  // Seleccionar todo
  $('[data-todos]').forEach(function (cb) {
    cb.addEventListener('change', function () {
      $(cb.getAttribute('data-todos')).forEach(function (c) { var f = c.closest('.item, tr'); if (!f || f.style.display !== 'none') c.checked = cb.checked; });
    });
  });

  // Anti doble envío: un segundo clic mientras se envía se ignora (evita derivaciones duplicadas y bloqueos)
  $('form').forEach(function (f) {
    if ((f.getAttribute('method') || '').toLowerCase() !== 'post') return;
    f.addEventListener('submit', function (e) {
      if (e.defaultPrevented) return;
      var destino = (e.submitter && e.submitter.formTarget) || f.target;
      if (destino && destino !== '_self') return; // formularios que abren otra pestaña (p. ej. cuaderno PDF) no se bloquean
      if (f.getAttribute('data-enviando')) { e.preventDefault(); return; }
      f.setAttribute('data-enviando', '1');
      $('button', f).forEach(function (b) { b.style.opacity = '.6'; });
      setTimeout(function () { f.removeAttribute('data-enviando'); $('button', f).forEach(function (b) { b.style.opacity = ''; }); }, 20000);
    });
  });

  // Latido de sesión: mientras haya una pantalla abierta se mantiene viva la sesión y se avisa si ya venció
  if (window.URL_PING) {
    var avisar = function () {
      if (document.getElementById('aviso-sesion')) return;
      var d = document.createElement('div'); d.id = 'aviso-sesion'; d.className = 'flash warn noprint';
      d.innerHTML = '<b>Su sesión venció.</b> Si está escribiendo algo, copie su texto antes de salir de esta página y vuelva a <a href="' + window.URL_PING.replace(/\?.*$/, '') + '?r=auth/login">ingresar</a>.';
      document.body.insertBefore(d, document.body.firstChild);
    };
    setInterval(function () {
      if (document.hidden) return;
      fetch(window.URL_PING, { credentials: 'same-origin', cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) { if (!j.ok) avisar(); }).catch(function () {});
    }, 240000);
  }

  // Confirmaciones
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-confirm]');
    if (t && !window.confirm(t.getAttribute('data-confirm'))) e.preventDefault();
    var p = e.target.closest('[data-print]');
    if (p) { e.preventDefault(); window.print(); }
  });

  // Selector de funcionarios con buscador y colores por oficina
  (function () {
    function norm(t) { return (t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
    $('select[data-buscador]').forEach(function (sel) {
      var cont = document.createElement('div'); cont.className = 'buscador';
      var inp = document.createElement('input'); inp.type = 'search'; inp.className = 'bq-inp'; inp.placeholder = '🔍 Escriba para buscar: nombre, cargo u oficina…'; inp.setAttribute('autocomplete', 'off'); inp.setAttribute('aria-label', 'Buscar destinatario');
      var elegido = document.createElement('div'); elegido.className = 'bq-elegido'; elegido.setAttribute('aria-live', 'polite');
      var lista = document.createElement('div'); lista.className = 'bq-lista'; lista.setAttribute('role', 'listbox');
      var vacio = document.createElement('div'); vacio.className = 'bq-vacio'; vacio.textContent = 'No se encontró a nadie con ese texto.'; vacio.style.display = 'none';
      var ultimo = null, items = [];
      Array.prototype.forEach.call(sel.options, function (o) {
        if (!o.value) return;
        if (o.getAttribute('data-oficina') !== ultimo) {
          ultimo = o.getAttribute('data-oficina');
          var g = document.createElement('div'); g.className = 'bq-grupo c' + o.getAttribute('data-color'); g.textContent = ultimo; lista.appendChild(g); g._items = [];
          items.push(g);
        }
        var b = document.createElement('button'); b.type = 'button'; b.className = 'bq-item c' + o.getAttribute('data-color'); b.setAttribute('role', 'option'); b.setAttribute('data-v', o.value);
        b.innerHTML = '<b></b><small></small>'; b.firstChild.textContent = o.getAttribute('data-nombre') + (o.getAttribute('data-jefe') ? ' ★' : ''); b.lastChild.textContent = o.getAttribute('data-cargo');
        b._txt = norm([o.getAttribute('data-nombre'), o.getAttribute('data-cargo'), o.getAttribute('data-oficina'), o.getAttribute('data-login')].join(' '));
        lista.appendChild(b); items[items.length - 1]._items.push(b);
        b.addEventListener('click', function () { elegir(o.value); });
      });
      function mostrarElegido() {
        var o = sel.options[sel.selectedIndex];
        if (!o || !o.value) { elegido.className = 'bq-elegido vacio'; elegido.textContent = 'Todavía no eligió destinatario.'; return; }
        elegido.className = 'bq-elegido c' + o.getAttribute('data-color'); elegido.textContent = '✔ ' + o.getAttribute('data-nombre') + ' — ' + o.getAttribute('data-cargo') + ' (' + o.getAttribute('data-oficina') + ')';
      }
      function elegir(v) { sel.value = v; sel.dispatchEvent(new Event('change', { bubbles: true })); mostrarElegido(); lista.classList.remove('abierta'); }
      function filtrar() {
        var q = norm(inp.value).split(/\s+/).filter(Boolean), hay = false;
        items.forEach(function (g) {
          var n = 0;
          g._items.forEach(function (b) { var ok = q.every(function (t) { return b._txt.indexOf(t) >= 0; }); b.style.display = ok ? '' : 'none'; if (ok) n++; });
          g.style.display = n ? '' : 'none'; if (n) hay = true;
        });
        vacio.style.display = hay ? 'none' : '';
      }
      inp.addEventListener('input', function () { lista.classList.add('abierta'); filtrar(); });
      inp.addEventListener('focus', function () { lista.classList.add('abierta'); });
      inp.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); var p = lista.querySelector('.bq-item:not([style*="none"])'); if (p) elegir(p.getAttribute('data-v')); }
        if (e.key === 'Escape') lista.classList.remove('abierta');
      });
      document.addEventListener('click', function (e) { if (!cont.contains(e.target)) lista.classList.remove('abierta'); });
      lista.appendChild(vacio);
      cont.appendChild(inp); cont.appendChild(elegido); cont.appendChild(lista);
      sel.parentNode.insertBefore(cont, sel.nextSibling);
      sel.classList.add('bq-oculto'); sel.tabIndex = -1;
      // el campo "required" del select oculto sigue validando; se avisa sobre el buscador
      sel.addEventListener('invalid', function () { inp.focus(); inp.setCustomValidity('Elija un destinatario de la lista.'); inp.reportValidity(); setTimeout(function () { inp.setCustomValidity(''); }, 1500); });
      mostrarElegido();
    });
  })();

  // Rellenar destinatario / vía desde el selector de funcionarios
  $('select[data-fill]').forEach(function (sel) {
    sel.addEventListener('change', function () {
      var o = sel.options[sel.selectedIndex], f = sel.getAttribute('data-fill'), form = sel.form;
      if (!o || !o.getAttribute('data-nombre')) return;
      form.elements[f + '_nombre'].value = o.getAttribute('data-nombre');
      form.elements[f + '_cargo'].value = o.getAttribute('data-cargo');
    });
  });

  // Autocompletado de NUR propios
  $('[data-nur]').forEach(function (inp) {
    var dl = document.getElementById('nurs'), t;
    inp.addEventListener('input', function () {
      clearTimeout(t);
      t = setTimeout(function () {
        if (inp.value.length < 2) return;
        fetch(window.URL_HOJAS + '&q=' + encodeURIComponent(inp.value) + (inp.getAttribute('data-todas') ? '&todas=1' : ''), { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (rows) {
          dl.innerHTML = '';
          rows.forEach(function (r) { var o = document.createElement('option'); o.value = r.nur; o.label = r.referencia; dl.appendChild(o); });
        }).catch(function () {});
      }, 250);
    });
  });

  // Códigos QR (se dibujan en el navegador, sin internet)
  if (window.qrcode) {
    $('[data-qr]').forEach(function (el) {
      try { var q = qrcode(0, 'M'); q.addData(el.getAttribute('data-qr')); q.make(); el.innerHTML = q.createSvgTag({ scalable: true, margin: 0 }); }
      catch (e) { el.textContent = 'QR no disponible'; }
    });
  }

  // Editor enriquecido (si Quill carga; si no, queda el textarea)
  window.addEventListener('load', function () {
    var form = document.querySelector('[data-editor-form]');
    if (form && window.Quill) {
      var ta = document.getElementById('contenido'), ed = document.getElementById('editor');
      ed.style.display = 'block'; ta.style.display = 'none';
      var q = new Quill(ed, { theme: 'snow', modules: { toolbar: [[{ header: [1, 2, 3, false] }], ['bold', 'italic', 'underline'], [{ list: 'ordered' }, { list: 'bullet' }], [{ align: [] }], ['link'], ['clean']] } });
      q.clipboard.dangerouslyPasteHTML(ta.value);
      form.addEventListener('submit', function () { ta.value = q.getText().trim() === '' ? '' : q.root.innerHTML; });
    }
    // Gráficos (Chart.js si está disponible; si no, un dibujo propio sin internet)
    function barras(c, d) {
      var H = Math.max(parseInt(c.getAttribute('height'), 10) || 200, 230), W = c.parentNode.clientWidth || 600;
      c.width = W; c.height = H; c.style.width = '100%';
      var x = c.getContext('2d'), col = ['#2b6cb0', '#c0392b', '#2f9e44'], n = d.labels.length, m = d.datasets.length, top = 10, bot = 70, left = 30;
      var max = 1; d.datasets.forEach(function (s) { s.data.forEach(function (v) { if (v > max) max = v; }); });
      var gw = (W - left - 10) / Math.max(n, 1), bw = Math.min(26, (gw - 8) / m);
      x.font = '11px sans-serif'; x.fillStyle = '#6b7785'; x.strokeStyle = '#d5dce6';
      var st = Math.min(4, max); for (var g = 0; g <= st; g++) { var yy = top + (H - top - bot) * (1 - g / st); x.beginPath(); x.moveTo(left, yy); x.lineTo(W - 5, yy); x.stroke(); x.fillText(String(Math.round(max * g / st)), 4, yy + 4); }
      d.labels.forEach(function (lb, i) {
        d.datasets.forEach(function (s, j) {
          var h = (H - top - bot) * (s.data[i] / max), bx = left + i * gw + (gw - bw * m) / 2 + j * bw;
          x.fillStyle = col[j % 3]; x.fillRect(bx, H - bot - h, bw - 2, h);
        });
        x.save(); x.translate(left + i * gw + gw / 2, H - bot + 8); x.rotate(-0.6); x.fillStyle = '#1d2733'; x.textAlign = 'right'; x.fillText(String(lb).slice(0, 14), 0, 4); x.restore();
      });
      d.datasets.forEach(function (s, j) { var lx = left + j * Math.max(95, (W - left) / m); x.fillStyle = col[j % 3]; x.fillRect(lx, H - 14, 10, 10); x.fillStyle = '#1d2733'; x.font = '10px sans-serif'; x.fillText(s.label.replace('Pendientes oficiales', 'Pend. oficiales').replace('Copias pendientes', 'Copias pend.'), lx + 14, H - 5); });
    }
    if (!window.Chart) { $('canvas[data-chart]').forEach(function (c) { barras(c, JSON.parse(c.getAttribute('data-chart'))); }); }
    if (window.Chart) {
      var colores = ['#2b6cb0', '#c0392b', '#2f9e44'];
      $('canvas[data-chart]').forEach(function (c) {
        var d = JSON.parse(c.getAttribute('data-chart'));
        d.datasets.forEach(function (s, i) { s.backgroundColor = colores[i % 3]; });
        new Chart(c, { type: 'bar', data: d, options: { responsive: true, plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } } });
      });
    }
  });
})();
