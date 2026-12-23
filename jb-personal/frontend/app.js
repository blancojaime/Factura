/* JB-Personal — Gestión de Personal y Asistencia Municipal — SPA sin dependencias externas (funciona sin Internet).
   Todo el contenido dinámico se inserta con textContent (sin innerHTML) para evitar XSS. */
"use strict";

const MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"];
const MOD = { PERMANENTE: "Permanente", EVENTUAL: "Eventual", CONSULTOR_LINEA: "Consultor en Línea" };
const ESTADO = { NORMAL: "Asistencia normal", RETRASO_LEVE: "Retraso leve", RETRASO_GRAVE: "Retraso grave", FALTA_INJUSTIFICADA: "Falta injustificada",
  FALTA_JUSTIFICADA: "Falta justificada", OMISION_MARCACION: "Omisión de marcación", NO_LABORABLE: "No laborable", FERIADO: "Feriado" };
const CAUSALES = { RENUNCIA: "Renuncia", CONCLUSION_CONTRATO: "Conclusión de contrato", DESTITUCION: "Destitución", JUBILACION: "Jubilación",
  FALLECIMIENTO: "Fallecimiento", RESCISION: "Rescisión de contrato", OTRO: "Otro" };

const S = { token: sessionStorage.getItem("tok"), user: null, view: "inicio",
  anio: +(localStorage.getItem("anio") || 0), mes: +(localStorage.getItem("mes") || 0) };
if (!S.anio) { const d = new Date(); d.setMonth(d.getMonth() - 1); S.anio = d.getFullYear(); S.mes = d.getMonth() + 1; }

/* ---------- utilidades DOM ---------- */
function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "class") e.className = v;
    else if (k === "value") e.value = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
const money = (x) => (x == null ? "" : Number(x).toLocaleString("es-BO", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const num = (x) => (x == null ? "" : String(+Number(x).toFixed(2)));
const fdate = (s) => (s ? s.slice(8, 10) + "/" + s.slice(5, 7) + "/" + s.slice(0, 4) : "");
function toast(msg, tipo) {
  const t = h("div", { class: tipo || "" }, msg);
  document.getElementById("toast").append(t);
  setTimeout(() => t.remove(), tipo === "err" ? 9000 : 4000);
}
function fmtErr(d) {
  if (!d) return "Error";
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => (x.loc ? x.loc.slice(1).join(".") + ": " : "") + x.msg).join("; ");
  return JSON.stringify(d);
}
async function api(path, opt = {}) {
  const o = { method: opt.method || "GET", headers: {} };
  if (S.token) o.headers.Authorization = "Bearer " + S.token;
  if (opt.json !== undefined) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(opt.json); }
  if (opt.form) o.body = opt.form;
  const r = await fetch(path, o);
  if (r.status === 401 && S.token) { logout(); throw new Error("Sesión vencida"); }
  if (!r.ok) {
    let d; try { d = (await r.json()).detail; } catch { d = r.statusText; }
    throw new Error(fmtErr(d));
  }
  if (opt.blob) return r;
  return r.headers.get("content-type")?.includes("json") ? r.json() : r;
}
async function accion(fn, okMsg) {
  try { const r = await fn(); if (okMsg) toast(okMsg, "ok"); return r; } catch (e) { toast(e.message, "err"); }
}
async function descargar(path, nombre) {
  const r = await accion(() => api(path, { blob: true }));
  if (!r) return;
  const b = await r.blob();
  const cd = r.headers.get("content-disposition") || "";
  const fn = (cd.match(/filename="([^"]+)"/) || [])[1] || nombre;
  const a = h("a", { href: URL.createObjectURL(b), download: fn });
  document.body.append(a); a.click(); a.remove();
}
async function verPdf(path) {
  const r = await accion(() => api(path, { blob: true }));
  if (r) window.open(URL.createObjectURL(await r.blob()), "_blank");
}
function campo(label, name, o = {}) {
  let el;
  if (o.opts) el = h("select", { name }, o.opts.map(([v, t]) => h("option", { value: v }, t)));
  else if (o.area) el = h("textarea", { name });
  else el = h("input", { name, type: o.type || "text", step: o.step, min: o.min, max: o.max, maxlength: o.maxlength, required: o.req, placeholder: o.ph, autocomplete: "off" });
  if (o.value !== undefined && o.value !== null) { if (el.type === "checkbox") el.checked = !!o.value; else el.value = o.value; }
  return h("label", { style: o.style }, label, el);
}
function leer(form) {
  const d = {};
  for (const el of form.elements) {
    if (!el.name) continue;
    d[el.name] = el.type === "checkbox" ? el.checked : el.type === "number" && el.value !== "" ? +el.value : el.value;
  }
  return d;
}
function dialogo(titulo, contenido) {
  const dlg = h("dialog", {}, h("h3", { style: "margin-top:0" }, titulo), contenido);
  document.body.append(dlg);
  dlg.addEventListener("close", () => dlg.remove());
  dlg.showModal();
  return dlg;
}
function tabla(cols, filas, opts = {}) {
  return h("div", { class: "scroll" }, h("table", {},
    h("thead", {}, h("tr", {}, cols.map((c) => h("th", { class: c.n ? "n" : "" }, c.t)))),
    h("tbody", {}, filas.length ? filas.map((f) => h("tr", { class: opts.cls ? opts.cls(f) : "" }, cols.map((c) => h("td", { class: c.n ? "n" : "" }, c.f(f)))))
      : h("tr", {}, h("td", { colspan: cols.length, class: "muted" }, "Sin registros")))));
}
function selPeriodo(onchange) {
  const m = h("select", { onchange: () => { S.mes = +m.value; localStorage.setItem("mes", S.mes); onchange(); } },
    MESES.map((n, i) => h("option", { value: i + 1 }, n)));
  m.value = S.mes;
  const a = h("input", { type: "number", min: 2020, max: 2100, value: S.anio, style: "width:90px", onchange: () => { S.anio = +a.value; localStorage.setItem("anio", S.anio); onchange(); } });
  return h("div", { class: "row" }, h("label", {}, "Mes", m), h("label", {}, "Año", a));
}
const puede = () => S.user && (S.user.rol === "ADMIN" || S.user.rol === "RRHH");

/* ---------- autenticación ---------- */
function logout() { sessionStorage.removeItem("tok"); S.token = null; S.user = null; render(); }
async function pantallaLogin() {
  const est = await api("/api/auth/estado").catch(() => ({ inicializado: true }));
  const primera = !est.inicializado;
  const f = h("form", { class: "card login", onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f);
    const r = await accion(() => api(primera ? "/api/auth/setup" : "/api/auth/login", { method: "POST", json: d }));
    if (r) { S.token = r.token; S.user = r.usuario; sessionStorage.setItem("tok", r.token); render(); }
  } },
    h("img", { src: "/static/img/logo.jpg", alt: "JB-Personal" }),
    h("h2", { style: "text-align:center" }, "JB-Personal"),
    h("p", { class: "muted" }, primera ? "Primer ingreso: cree la cuenta de administrador (mínimo 8 caracteres)." : "Ingrese con su usuario."),
    campo("Usuario", "username", { req: true, style: "margin-bottom:8px" }),
    campo("Contraseña", "password", { type: "password", req: true, style: "margin-bottom:8px" }),
    primera ? campo("Nombre completo", "nombre", { style: "margin-bottom:8px" }) : null,
    h("button", { type: "submit" }, primera ? "Crear administrador" : "Ingresar"));
  document.getElementById("app").replaceChildren(f);
}

/* ---------- vistas ---------- */
const VISTAS = [["inicio", "Inicio / Planilla"], ["personal", "Personal"], ["marcas", "Marcaciones"], ["asistencia", "Asistencia diaria"],
  ["permisos", "Permisos y boletas"], ["multas", "Multas y descuentos"], ["memos", "Memorándums"], ["contratos", "Contratos y adendas"], ["archivo", "Archivo de personal"], ["instructivos", "Instructivos"], ["reportes", "Reportes"], ["config", "Configuración"],
  ["respaldos", "Respaldos", "ADMIN"], ["auditoria", "Auditoría"], ["licencia", "Licencia"], ["usuarios", "Usuarios", "ADMIN"]];

async function render() {
  if (!S.token) return pantallaLogin();
  if (!S.user) { S.user = await api("/api/auth/yo").catch(() => null); if (!S.user) return logout(); }
  const main = h("main", {});
  const nav = h("nav", {}, h("div", { class: "marca" }, h("img", { src: "/static/img/logo.jpg", alt: "JB-Personal" })),
    VISTAS.filter((v) => !v[2] || v[2] === S.user.rol).map(([k, t]) => h("a", { tabindex: 0, class: S.view === k ? "on" : "", onclick: () => { S.view = k; render(); },
      onkeydown: (e) => { if (e.key === "Enter") { S.view = k; render(); } } }, t)),
    h("div", { class: "u" }, S.user.username + " · " + S.user.rol, h("br"), h("span", { id: "ver", style: "opacity:.7;font-size:11px" }, "JB-Personal"), h("br"), h("a", { style: "padding:0;display:inline;text-decoration:underline", onclick: logout }, "Cerrar sesión")));
  fetch("/api/salud").then((r) => r.json()).then((d) => { const e = document.getElementById("ver"); if (e) e.textContent = "JB-Personal v" + d.version; }).catch(() => {});
  document.getElementById("app").replaceChildren(h("div", { class: "layout" }, nav, main));
  const lic = await api("/api/licencia").catch(() => null);
  S.lic = lic;
  if (lic && lic.estado !== "ACTIVADA") main.append(h("div", { class: "banner" + (lic.bloqueado ? " mal" : "") }, lic.mensaje, " ",
    h("a", { style: "cursor:pointer;text-decoration:underline", onclick: () => { S.view = "licencia"; render(); } }, "Ir a Licencia")));
  try { main.append(await V[S.view]()); } catch (e) { main.append(h("div", { class: "card" }, "Error: " + e.message)); }
}
const refrescar = () => render();

const V = {};

V.inicio = async () => {
  const [periodos, liq] = await Promise.all([api("/api/periodos"), api(`/api/liquidacion/${S.anio}/${S.mes}`)]);
  const p = periodos.find((x) => x.anio === S.anio && x.mes === S.mes);
  const tot = (k) => liq.reduce((s, x) => s + x[k], 0);
  return h("div", {}, h("h2", {}, "Planilla y control del periodo"),
    h("div", { class: "card row" }, selPeriodo(refrescar),
      h("span", { class: "tag " + (p?.estado === "CERRADO" ? "mal" : p?.procesado_en ? "ok" : "av") }, p ? (p.estado === "CERRADO" ? "CERRADO" : p.procesado_en ? "Procesado" : "Sin procesar") : "Sin procesar"),
      puede() && p?.estado !== "CERRADO" ? h("button", { onclick: async () => { if (await accion(() => api(`/api/periodos/${S.anio}/${S.mes}/procesar`, { method: "POST" }), "Periodo procesado")) refrescar(); } }, "Procesar periodo") : null,
      puede() && p?.procesado_en && p.estado !== "CERRADO" ? h("button", { class: "sec", onclick: async () => { if (confirm("¿Cerrar el periodo? Se bloquearán importaciones, permisos y reproceso.") && await accion(() => api(`/api/periodos/${S.anio}/${S.mes}/cerrar`, { method: "POST" }), "Periodo cerrado")) refrescar(); } }, "Cerrar periodo") : null,
      S.user.rol === "ADMIN" && p?.estado === "CERRADO" ? h("button", { class: "mal", onclick: async () => { const m = prompt("Motivo de la reapertura (queda en la bitácora):"); if (m && await accion(() => api(`/api/periodos/${S.anio}/${S.mes}/reabrir`, { method: "POST", json: { motivo: m } }), "Periodo reabierto")) refrescar(); } }, "Reabrir") : null),
    h("div", { class: "kpis" }, [["Personal", liq.length], ["Faltas (días)", num(tot("faltas"))], ["Min. de retraso", tot("min_retraso")], ["Total ganado Bs", money(tot("total_ganado"))],
      ["Desc. asistencia Bs", money(tot("desc_asistencia"))], ["Multas Bs", money(tot("desc_multas"))], ["Líquido Bs", money(tot("liquido_pagable"))]].map(([t, v]) => h("div", { class: "kpi" }, t, h("b", {}, v)))),
    h("h3", {}, "Liquidación individual"),
    tabla([{ t: "Servidor", f: (x) => x.empleado }, { t: "C.I.", f: (x) => x.ci }, { t: "Modalidad", f: (x) => MOD[x.modalidad] },
      { t: "Días lab.", n: 1, f: (x) => num(x.dias_laborables) }, { t: "Faltas", n: 1, f: (x) => num(x.faltas) }, { t: "Min. retraso", n: 1, f: (x) => x.min_retraso },
      { t: "Justif.", n: 1, f: (x) => num(x.dias_justificados) }, { t: "Días desc.", n: 1, f: (x) => num(x.dias_descuento) },
      { t: "Total ganado", n: 1, f: (x) => money(x.total_ganado) }, { t: "Aporte lab.", n: 1, f: (x) => money(x.aporte_laboral) },
      { t: "Desc. asist.", n: 1, f: (x) => money(x.desc_asistencia) }, { t: "Multas", n: 1, f: (x) => money(x.desc_multas) }, { t: "Líquido", n: 1, f: (x) => h("b", {}, money(x.liquido_pagable)) },
      { t: "Sanción / obs.", f: (x) => [x.sancion, x.observacion].filter(Boolean).join(" · ") }], liq),
    h("p", { class: "muted" }, "El descuento por día = haber ÷ 30. Falta injustificada = factor configurable (por defecto ×2 planta/eventual, ×1 consultor). Permisos sin goce (también por horas), atrasos y multas se descuentan en todas las planillas e informes. Esta pantalla y los reportes se recalculan solos."));
};

V.personal = async () => {
  let q = "", gestion = "";
  const cont = h("div", {}), kp = h("div", { class: "kpis" });
  const cargar = async () => {
    const lista = await api("/api/empleados?q=" + encodeURIComponent(q) + (gestion ? "&gestion=" + gestion : ""));
    cont.replaceChildren(tabla([{ t: "Código", f: (e) => e.codigo }, { t: "C.I.", f: (e) => e.ci + (e.complemento ? "-" + e.complemento : "") },
      { t: "Apellidos y nombres", f: (e) => e.apellidos + " " + e.nombres }, { t: "Cargo", f: (e) => e.cargo }, { t: "Unidad", f: (e) => e.unidad },
      { t: "Tipo de personal", f: (e) => MOD[e.modalidad] || "" }, { t: "Haber/Honorario", n: 1, f: (e) => money(e.haber_basico) }, { t: "Inicio", f: (e) => fdate(e.fecha_inicio) },
      { t: "Estado", f: (e) => h("span", { class: "tag " + (e.activo ? "ok" : "mal") }, e.activo ? "Activo" : "Inactivo") },
      { t: "", f: (e) => h("button", { class: "sec", onclick: () => formEmpleado(e.id) }, "Ver / editar") }], lista));
  };
  const resumen = async () => {
    const gs = await api("/api/personal/gestiones");
    kp.replaceChildren(...gs.map((g) => h("div", { class: "kpi", style: "cursor:pointer;" + (String(g.gestion) === gestion ? "outline:2px solid var(--marron,#8b3a10)" : ""),
      onclick: () => { gestion = String(g.gestion) === gestion ? "" : String(g.gestion); resumen(); cargar(); } },
      "Gestión " + g.gestion, h("b", {}, g.personal), h("span", { class: "muted" }, `Perm. ${g.permanente} · Event. ${g.eventual} · Consult. ${g.consultor_linea}`))));
    if (!gs.length) kp.replaceChildren(h("span", { class: "muted" }, "Aún no hay personal con contratos. Importe el Reporte de Personal del SIGEP."));
  };
  const uni = h("details", { class: "card" });
  const cargarUnidades = async () => {
    const us = await api("/api/unidades");
    uni.replaceChildren(h("summary", {}, h("b", {}, `Nombres de las unidades (${us.length})`), " — el SIGEP solo entrega el código de la unidad: póngale su nombre aquí"),
      tabla([{ t: "Código SIGEP", f: (x) => x.codigo }, { t: "Nombre de la unidad", f: (x) => h("input", { value: x.nombre, style: "min-width:340px", id: "un" + x.id }) },
        { t: "", f: (x) => puede() ? h("button", { class: "sec", onclick: async () => { if (await accion(() => api("/api/unidades/" + x.id, { method: "PUT", json: { nombre: document.getElementById("un" + x.id).value } }), "Unidad actualizada")) { cargarUnidades(); cargar(); } } }, "Guardar") : "" }], us));
  };
  const file = h("input", { type: "file", accept: ".xlsx,.xlsm" });
  const claves = h("input", { value: "ALCALDE,CONCEJAL,SUB ALCALDE,SECRETARIO MUNICIPAL", style: "min-width:340px" });
  const prev = h("div", {}), out = h("pre", { class: "muted", style: "white-space:pre-wrap" });
  const fdSigep = () => { const fd = new FormData(); fd.append("archivo", file.files[0]); fd.append("claves_permanentes", claves.value); return fd; };
  const analizar = async () => {
    if (!file.files[0]) return toast("Seleccione el reporte del SIGEP (.xlsx)", "err");
    const r = await accion(() => api("/api/personal/sigep/analizar", { method: "POST", form: fdSigep() })); if (!r) return;
    const marcas = r.gestiones.map((g) => h("label", { style: "display:inline-flex;align-items:center;gap:4px;margin-right:16px" }, h("input", { type: "checkbox", checked: true, value: g.gestion, class: "gsel" }), " " + g.gestion));
    prev.replaceChildren(h("div", { class: "card" },
      h("b", {}, "Vista previa del reporte (aún no se guardó nada)"),
      h("p", {}, `${r.filas} filas · ${r.movimientos_validos} movimientos válidos · descartados: ${Object.entries(r.descartadas).map(([k, v]) => k + " " + v).join(", ") || "ninguno"}.`),
      h("p", {}, `${r.personas} personas · ${r.vigencias} contratos/vigencias (Permanente ${r.vigencias_por_tipo.permanente} · Eventual ${r.vigencias_por_tipo.eventual} · Consultor en línea ${r.vigencias_por_tipo.consultor_linea}).`),
      tabla([{ t: "Gestión", f: (g) => g.gestion }, { t: "Personal", n: 1, f: (g) => g.personal }, { t: "Permanente", n: 1, f: (g) => g.permanente },
        { t: "Eventual", n: 1, f: (g) => g.eventual }, { t: "Consultor en línea", n: 1, f: (g) => g.consultor_linea }], r.gestiones),
      r.avisos_total ? h("p", { class: "muted" }, `Avisos (${r.avisos_total}): ` + r.avisos.slice(0, 8).join(" · ")) : null,
      h("p", {}, "Gestiones a importar: ", ...marcas),
      h("button", { onclick: async () => {
        const gs = [...prev.querySelectorAll(".gsel")].filter((c) => c.checked).map((c) => c.value);
        if (!gs.length) return toast("Marque al menos una gestión", "err");
        const fd = fdSigep(); fd.append("gestiones", gs.join(","));
        const x = await accion(() => api("/api/personal/sigep/importar", { method: "POST", form: fd }), "Reporte SIGEP importado");
        if (x) { cargarUnidades(); out.textContent = `Personas nuevas: ${x.personas_creadas} · actualizadas: ${x.personas_actualizadas} · contratos creados: ${x.contratos_creados} · actualizados: ${x.contratos_actualizados} · omitidos: ${x.contratos_omitidos}` + (x.avisos.length ? "\n" + x.avisos.join("\n") : ""); prev.replaceChildren(); resumen(); cargar(); }
      } }, "Importar gestiones marcadas")));
  };
  const vista = h("div", {}, h("h2", {}, "Personal y contratos"),
    puede() ? h("div", { class: "card" },
      h("b", {}, "Importar el Reporte de Personal del SIGEP (Excel)"),
      h("p", { class: "muted", style: "margin:4px 0 8px" }, "Suba el reporte tal como lo descarga del SIGEP (con varias gestiones). El sistema lo separa por gestión y por tipo de personal (permanente, eventual y consultor en línea), crea a las personas y sus contratos, y la planilla de cada mes usa el contrato vigente en ese mes. Puede volver a importar un reporte más nuevo: se actualiza sin duplicar."),
      h("div", { class: "row" }, h("label", {}, "Reporte SIGEP (.xlsx)", file),
        h("label", {}, "Cargos que se tratan como PERMANENTES aunque tengan fecha de fin (separados por coma)", claves),
        h("button", { onclick: analizar }, "Analizar reporte"))) : null, prev, out,
    uni,
    h("h3", {}, "Personal por gestión (clic en una gestión para filtrar)"), kp,
    h("div", { class: "card row" },
      h("label", {}, "Buscar", h("input", { oninput: (e) => { q = e.target.value; clearTimeout(vista._t); vista._t = setTimeout(cargar, 250); } })),
      puede() ? h("button", { onclick: () => formEmpleado(null) }, "Nuevo servidor") : null,
      h("button", { class: "sec", onclick: () => descargar("/api/personal/gestiones/reporte" + (gestion ? "?gestion=" + gestion : ""), "personal_por_gestion.xlsx") }, "Descargar personal por gestión (.xlsx)")), cont);
  await Promise.all([resumen(), cargar(), cargarUnidades()]);
  return vista;
};

async function formEmpleado(id) {
  const [unidades, horarios] = await Promise.all([api("/api/unidades"), api("/api/horarios")]);
  const e = id ? await api("/api/empleados/" + id) : null;
  const c = e?.contratos?.slice(-1)[0] || {};
  const f = h("form", { onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f);
    const emp = { codigo: d.codigo, ci: d.ci, complemento: d.complemento, expedido: d.expedido, nombres: d.nombres, apellidos: d.apellidos, cargo: d.cargo,
      unidad: d.unidad, horario_id: d.horario_id ? +d.horario_id : null, nro_cua: d.nro_cua, activo: d.activo,
      domicilio: d.domicilio, profesion: d.profesion, telefono: d.telefono, correo: d.correo, nacionalidad: d.nacionalidad || "Boliviana", estado_civil: d.estado_civil };
    const con = { modalidad: d.modalidad, partida: d.partida, haber_basico: d.haber_basico, bono_antiguedad: d.bono_antiguedad || 0, rc_iva: d.rc_iva || 0,
      fecha_inicio: d.fecha_inicio, fecha_fin: d.fecha_fin || null, nro_documento: d.nro_documento };
    const r = await accion(async () => {
      if (!id) return api("/api/empleados", { method: "POST", json: { d: emp, c: con } });
      await api("/api/empleados/" + id, { method: "PUT", json: emp });
      if (c.id) await api("/api/contratos/" + c.id, { method: "PUT", json: con });
      else await api(`/api/empleados/${id}/contratos`, { method: "POST", json: con });
      return true;
    }, "Guardado");
    if (r) { dlg.close(); refrescar(); }
  } },
    h("div", { class: "row" },
      campo("Código reloj", "codigo", { req: true, value: e?.codigo }), campo("C.I.", "ci", { req: true, value: e?.ci }), campo("Compl.", "complemento", { value: e?.complemento, maxlength: 5, style: "width:70px" }),
      campo("Exp.", "expedido", { value: e?.expedido, maxlength: 4, style: "width:70px" }), campo("N° CUA", "nro_cua", { value: e?.nro_cua })),
    h("div", { class: "row" }, campo("Nombres", "nombres", { req: true, value: e?.nombres }), campo("Apellidos", "apellidos", { req: true, value: e?.apellidos }),
      campo("Cargo", "cargo", { value: e?.cargo, style: "min-width:260px" })),
    h("div", { class: "row" },
      h("label", {}, "Unidad organizacional", h("input", { name: "unidad", list: "uns", value: e?.unidad || "" }), h("datalist", { id: "uns" }, unidades.map((u) => h("option", { value: u.nombre })))),
      campo("Horario", "horario_id", { opts: [["", "(Por defecto)"], ...horarios.map((x) => [x.id, x.nombre])], value: e?.horario_id ?? "" }),
      campo("Activo", "activo", { type: "checkbox", value: e ? e.activo : true })),
    h("div", { class: "row" }, campo("Domicilio", "domicilio", { value: e?.domicilio, style: "min-width:300px" }), campo("Profesión", "profesion", { value: e?.profesion }),
      campo("Estado civil", "estado_civil", { value: e?.estado_civil }), campo("Teléfono", "telefono", { value: e?.telefono }), campo("Correo", "correo", { type: "email", value: e?.correo }),
      campo("Nacionalidad", "nacionalidad", { value: e?.nacionalidad || "Boliviana" })),
    h("h3", {}, "Contrato vigente"),
    h("div", { class: "row" },
      campo("Modalidad", "modalidad", { opts: Object.entries(MOD), value: c.modalidad || "PERMANENTE" }), campo("Partida", "partida", { value: c.partida, style: "width:90px" }),
      campo("Haber básico / Honorario Bs", "haber_basico", { type: "number", step: "0.01", min: 0.01, req: true, value: c.haber_basico }),
      campo("Bono antigüedad Bs", "bono_antiguedad", { type: "number", step: "0.01", min: 0, value: c.bono_antiguedad ?? 0 }),
      campo("RC-IVA Bs", "rc_iva", { type: "number", step: "0.01", min: 0, value: c.rc_iva ?? 0 })),
    h("div", { class: "row" }, campo("Fecha de ingreso", "fecha_inicio", { type: "date", req: true, value: c.fecha_inicio }), campo("Fecha fin pactada", "fecha_fin", { type: "date", value: c.fecha_fin }),
      campo("N° memorándum / contrato", "nro_documento", { value: c.nro_documento })),
    h("p", { class: "muted" }, c.fecha_baja ? `Baja: ${fdate(c.fecha_baja)} (${CAUSALES[c.causal_baja] || c.causal_baja})` : ""),
    h("div", { class: "row", style: "margin-top:12px" }, puede() ? h("button", { type: "submit" }, "Guardar") : null,
      puede() && c.id && !c.fecha_baja ? h("button", { type: "button", class: "mal", onclick: async () => {
        const fecha = prompt("Fecha efectiva de la baja (AAAA-MM-DD):"); if (!fecha) return;
        const causal = prompt("Causal: " + Object.keys(CAUSALES).join(", "), "RENUNCIA"); if (!causal) return;
        if (await accion(() => api(`/api/contratos/${c.id}/baja`, { method: "POST", json: { fecha, causal } }), "Baja registrada")) { dlg.close(); refrescar(); }
      } }, "Registrar baja") : null,
      h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cerrar")));
  const dlg = dialogo(e ? "Servidor: " + e.apellidos + " " + e.nombres : "Nuevo servidor", f);
}

V.marcas = async () => {
  const [lotes, nr, perfiles, conc] = await Promise.all([api("/api/biometrico/lotes"), api(`/api/biometrico/no-reconocidos/${S.anio}/${S.mes}`), api("/api/biometrico/perfiles"),
    api(`/api/biometrico/conciliacion/${S.anio}/${S.mes}`)]);
  const file = h("input", { type: "file", accept: ".xlsx,.csv,.txt,.dat" });
  const orden = h("select", {}, h("option", { value: "dmy" }, "día/mes/año (Bolivia)"), h("option", { value: "mdy" }, "mes/día/año"), h("option", { value: "ymd" }, "año/mes/día"));
  const perfil = h("select", {}, h("option", { value: "" }, "Automático (detectar estructura)"), perfiles.map((p) => h("option", { value: p.id }, p.nombre + (p.marca ? " · " + p.marca : ""))));
  const out = h("pre", { class: "muted", style: "white-space:pre-wrap" });
  const subir = async (fd) => {
    const r = await accion(() => api("/api/biometrico/importar", { method: "POST", form: fd }));
    if (r) { out.textContent = `Formato ${r.formato}: leídas ${r.leidas}, nuevas ${r.nuevas}, duplicadas ${r.duplicadas}, rechazadas ${r.rechazadas}\n` + r.detalle_rechazo.join("\n"); toast("Importación terminada", "ok"); setTimeout(refrescar, 3500); }
  };
  return h("div", {}, h("h2", {}, "Marcaciones biométricas"),
    puede() ? h("div", { class: "card" },
      h("p", { class: "muted", style: "margin-top:0" }, "Cada marca de reloj entrega sus datos con una estructura distinta. Pruebe primero «Automático»; si no reconoce el archivo (o lo interpreta mal) use «Analizar estructura» para indicar qué columna es cada dato y guarde un perfil para esa marca."),
      h("div", { class: "row" }, h("label", {}, "Archivo del reloj (.dat, .txt, .csv, .xlsx)", file), h("label", {}, "Perfil", perfil), h("label", {}, "Formato de fecha", orden),
        h("button", { onclick: () => {
          if (!file.files[0]) return toast("Seleccione un archivo", "err");
          const fd = new FormData(); fd.append("archivo", file.files[0]); fd.append("orden_fecha", orden.value); if (perfil.value) fd.append("perfil_id", perfil.value); subir(fd);
        } }, "Importar"),
        h("button", { class: "sec", onclick: () => { if (!file.files[0]) return toast("Seleccione un archivo", "err"); asistenteEstructura(file.files[0], orden.value, perfiles, subir); } }, "Analizar estructura…"))) : null, out,
    h("p", { class: "muted" }, "Las marcas se guardan tal como las entrega el reloj y NO pueden editarse (inalterabilidad). Archivos repetidos y marcas duplicadas se detectan automáticamente."),
    perfiles.length ? h("div", { class: "card" }, h("b", {}, "Perfiles guardados"), tabla([{ t: "Nombre", f: (p) => p.nombre }, { t: "Marca / modelo", f: (p) => p.marca }, { t: "Estructura", f: (p) => p.config.estructura }, { t: "Delimitador", f: (p) => p.config.delimitador },
      { t: "", f: (p) => (puede() ? h("button", { class: "sec", onclick: async () => { if (confirm("¿Eliminar el perfil?") && await accion(() => api("/api/biometrico/perfiles/" + p.id, { method: "DELETE" }), "Eliminado")) refrescar(); } }, "Eliminar") : "") }], perfiles)) : null,
    h("h3", {}, `Identificadores del reloj sin servidor asociado (${MESES[S.mes - 1]} ${S.anio})`), selPeriodo(refrescar),
    tabla([{ t: "ID en el reloj", f: (x) => x.identificador }, { t: "Marcas", n: 1, f: (x) => x.marcas }], nr),
    h("h3", {}, `Personal con contrato en el mes SIN marcas del reloj (${conc.sin_marcas.length} de ${conc.con_contrato})`),
    h("p", { class: "muted" }, "Compara el personal vigente según el SIGEP con el biométrico. Si alguien aparece aquí, revise que su «Código (ID reloj)» en la ficha sea el mismo número que usa el reloj; por defecto el sistema usa su C.I. (los consultores en línea no marcan y no se listan)."),
    tabla([{ t: "Código", f: (x) => x.codigo }, { t: "C.I.", f: (x) => x.ci }, { t: "Servidor", f: (x) => x.empleado }, { t: "Tipo", f: (x) => MOD[x.modalidad] },
      { t: "", f: (x) => h("button", { class: "sec", onclick: () => formEmpleado(x.id) }, "Corregir código") }], conc.sin_marcas),
    h("h3", {}, "Lotes importados"),
    tabla([{ t: "#", f: (l) => l.id }, { t: "Archivo", f: (l) => l.archivo }, { t: "Formato", f: (l) => l.formato }, { t: "Fecha", f: (l) => l.fecha.replace("T", " ") },
      { t: "Usuario", f: (l) => l.usuario }, { t: "Leídas", n: 1, f: (l) => l.leidas }, { t: "Nuevas", n: 1, f: (l) => l.nuevas }, { t: "Duplic.", n: 1, f: (l) => l.duplicadas },
      { t: "Rech.", n: 1, f: (l) => l.rechazadas }, { t: "SHA-256", f: (l) => l.sha256.slice(0, 12) + "…" }], lotes));
};

/* Asistente: el usuario indica qué columna es cada dato; se prueba, se guarda como perfil y se importa. */
async function asistenteEstructura(archivo, ordenInicial, perfiles, subir) {
  const pedir = async (delim, orden) => {
    const fd = new FormData(); fd.append("archivo", archivo); fd.append("orden_fecha", orden); fd.append("delimitador", delim);
    return accion(() => api("/api/biometrico/analizar", { method: "POST", form: fd }));
  };
  let an = await pedir("auto", ordenInicial); if (!an) return;
  const cfg = JSON.parse(JSON.stringify(an.perfil)); cfg.orden_fecha = ordenInicial;
  const cont = h("div", {}), prev = h("div", {});
  const CAMPOS = [["id", "ID / código del empleado *"], ["fecha", "Fecha"], ["hora", "Hora"], ["fechahora", "Fecha y hora (juntas)"], ["tipo", "Tipo de marcación (opcional)"], ["metodo", "Método (opcional)"], ["dispositivo", "Dispositivo (opcional)"]];
  const etiquetas = () => {
    const cab = cfg.fila_cabecera > 0 ? an.muestra[cfg.fila_cabecera - 1] : an.muestra[0];
    return Array.from({ length: an.n_columnas }, (_, i) => `Col ${i + 1}: ${(cab && cab[i] ? cab[i] : "").slice(0, 22)}`);
  };
  const pinta = () => {
    const et = etiquetas();
    const opciones = (valor, multi) => [h("option", { value: "" }, "— ninguna —"), et.map((e, i) => h("option", { value: i, selected: valor === i }, e))];
    const selCampo = (k, tit) => h("label", {}, tit, h("select", { onchange: (ev) => { if (ev.target.value === "") delete cfg.columnas[k]; else cfg.columnas[k] = +ev.target.value; } }, opciones(cfg.columnas[k])));
    const ancho = cfg.estructura === "ancho";
    cont.replaceChildren(
      h("div", { class: "row" },
        h("label", {}, "Estructura", h("select", { onchange: (e) => { cfg.estructura = e.target.value; pinta(); } }, h("option", { value: "largo", selected: !ancho }, "Una marca por fila"), h("option", { value: "ancho", selected: ancho }, "Varias horas por fila (Entrada/Salida…)"))),
        h("label", {}, "Delimitador", h("select", { onchange: async (e) => { cfg.delimitador = e.target.value; const n = await pedir(e.target.value, cfg.orden_fecha); if (n) { an = n; pinta(); } } },
          [["auto", "Automático"], [",", "Coma ,"], [";", "Punto y coma ;"], ["\\t", "Tabulador"], ["|", "Barra |"], ["espacio", "Espacios"]].map(([v, t]) => h("option", { value: v, selected: cfg.delimitador === v }, t)))),
        h("label", {}, "Fila de cabecera (0 = sin cabecera)", h("input", { type: "number", min: 0, max: 24, value: cfg.fila_cabecera, style: "width:90px", onchange: (e) => { cfg.fila_cabecera = +e.target.value; pinta(); } })),
        h("label", {}, "Orden de fecha", h("select", { onchange: (e) => (cfg.orden_fecha = e.target.value) }, [["dmy", "día/mes/año"], ["mdy", "mes/día/año"], ["ymd", "año/mes/día"]].map(([v, t]) => h("option", { value: v, selected: cfg.orden_fecha === v }, t)))),
        an.hojas.length > 1 ? h("label", {}, "Hoja de Excel", h("select", { onchange: (e) => (cfg.hoja = e.target.value) }, an.hojas.map((x) => h("option", { value: x, selected: cfg.hoja === x }, x)))) : null,
        h("label", {}, "Formato propio de fecha-hora (opcional)", h("input", { value: cfg.formato_fechahora || "", placeholder: "%d/%m/%Y %H:%M:%S", onchange: (e) => (cfg.formato_fechahora = e.target.value || null) }))),
      h("h3", {}, "¿Qué columna es cada dato?"),
      h("div", { class: "row" }, CAMPOS.filter(([k]) => !ancho || ["id", "fecha", "tipo", "dispositivo"].includes(k)).map(([k, t]) => selCampo(k, t))),
      ancho ? h("label", {}, "Columnas de hora (seleccione varias con Ctrl)", h("select", { multiple: true, size: 6, onchange: (e) => (cfg.horas = [...e.target.selectedOptions].map((o) => +o.value)) }, et.map((e, i) => h("option", { value: i, selected: cfg.horas.includes(i) }, e)))) : null);
    prev.replaceChildren(h("h3", {}, "Contenido del archivo (primeras filas)"), h("div", { class: "scroll", style: "max-height:220px" }, h("table", {}, h("tbody", {}, an.muestra.slice(0, 12).map((f, i) => h("tr", {}, h("td", { class: "muted" }, i + 1), f.slice(0, 14).map((c) => h("td", {}, c))))))));
  };
  pinta();
  const resultado = h("div", { class: "muted", style: "white-space:pre-wrap" });
  const nombre = h("input", { placeholder: "Ej.: Reloj Anviz oficina central" }), marca = h("input", { placeholder: "Marca / modelo (opcional)" });
  const probar = async () => {
    const fd = new FormData(); fd.append("archivo", archivo); fd.append("config", JSON.stringify(cfg));
    const r = await accion(() => api("/api/biometrico/probar", { method: "POST", form: fd }));
    if (r) resultado.replaceChildren(h("b", {}, `Se interpretaron ${r.total} marcas (${r.rechazadas} filas rechazadas).`), h("br"), r.ejemplo.map((e) => h("div", {}, `ID ${e.id} · ${e.fecha_hora} ${e.tipo}`)), r.detalle_rechazo.map((x) => h("div", { style: "color:#b3261e" }, x)));
    return r;
  };
  const dlg = dialogo("Analizar estructura del archivo · " + archivo.name + " (" + an.formato + ")", h("div", {}, h("p", { class: "muted" }, an.detectado ? "Se detectó una estructura; revise y ajuste si hace falta." : "No se reconoció la estructura automáticamente: indique las columnas."),
    cont, prev, h("div", { class: "row", style: "margin-top:10px" }, h("button", { type: "button", class: "sec", onclick: probar }, "Probar interpretación")), resultado,
    h("h3", {}, "Guardar como perfil (opcional) e importar"),
    h("div", { class: "row" }, h("label", {}, "Nombre del perfil", nombre), h("label", {}, "Marca", marca),
      h("button", { type: "button", class: "sec", onclick: async () => { if (!nombre.value.trim()) return toast("Escriba un nombre para el perfil", "err"); if (await accion(() => api("/api/biometrico/perfiles", { method: "POST", json: { nombre: nombre.value, marca: marca.value, config: cfg } }), "Perfil guardado")) { /* queda disponible al recargar */ } } }, "Guardar perfil"),
      h("button", { type: "button", onclick: async () => { const r = await probar(); if (!r) return; const fd = new FormData(); fd.append("archivo", archivo); fd.append("config", JSON.stringify(cfg)); dlg.close(); subir(fd); } }, "Importar con esta configuración"),
      h("button", { type: "button", class: "sec", onclick: () => { dlg.close(); refrescar(); } }, "Cerrar"))));
}

V.asistencia = async () => {
  const emps = await api("/api/empleados");
  const sel = h("select", {}, emps.map((e) => h("option", { value: e.id }, e.apellidos + " " + e.nombres)));
  const cont = h("div", {});
  const cargar = async () => {
    if (!sel.value) return cont.replaceChildren(h("p", { class: "muted" }, "No hay personal registrado"));
    const l = await api(`/api/asistencia/${S.anio}/${S.mes}?empleado_id=${sel.value}`);
    cont.replaceChildren(tabla([{ t: "Fecha", f: (a) => fdate(a.fecha) }, { t: "Marcas", f: (a) => a.marcas }, { t: "Estado", f: (a) => ESTADO[a.estado] || a.estado },
      { t: "Min. retraso", n: 1, f: (a) => a.min_retraso || "" }, { t: "Falta", n: 1, f: (a) => a.falta || "" }, { t: "Justif.", n: 1, f: (a) => a.justificado || "" }, { t: "Observaciones", f: (a) => a.observacion }], l, { cls: (a) => a.estado }));
    if (!l.length) cont.append(h("p", { class: "muted" }, "Periodo sin procesar para este servidor: use Inicio → Procesar periodo."));
  };
  sel.onchange = cargar;
  const v = h("div", {}, h("h2", {}, "Asistencia diaria"), h("div", { class: "card row" }, selPeriodo(() => cargar()), h("label", {}, "Servidor", sel)), cont);
  await cargar();
  return v;
};

V.permisos = async () => {
  const [lista, emps, tipos] = await Promise.all([api(`/api/permisos?anio=${S.anio}&mes=${S.mes}`), api("/api/empleados"), api("/api/permiso-tipos")]);
  return h("div", {}, h("h2", {}, "Permisos, licencias y boletas"),
    h("div", { class: "card row" }, selPeriodo(refrescar), puede() ? h("button", { onclick: () => formPermiso(emps, tipos) }, "Nueva solicitud") : null),
    tabla([{ t: "Boleta", f: (p) => p.nro_boleta }, { t: "Servidor", f: (p) => p.empleado }, { t: "Tipo", f: (p) => p.tipo }, { t: "Desde", f: (p) => fdate(p.fecha_desde) + (p.hora_desde ? " " + p.hora_desde : "") },
      { t: "Hasta", f: (p) => fdate(p.fecha_hasta) + (p.hora_hasta ? " " + p.hora_hasta : "") }, { t: "Goce", f: (p) => (p.con_goce ? "Sí" : "No") },
      { t: "Autoriza", f: (p) => p.autorizado_por }, { t: "Estado", f: (p) => h("span", { class: "tag " + (p.estado === "APROBADO" ? "ok" : p.estado === "PENDIENTE" ? "av" : "mal") }, p.estado) },
      { t: "", f: (p) => h("div", { class: "row" }, h("button", { class: "sec", onclick: () => verPdf(`/api/permisos/${p.id}/boleta.pdf`) }, "Boleta PDF"),
        puede() && p.estado === "PENDIENTE" ? h("button", { onclick: async () => { const a = p.autorizado_por || prompt("Autorizado por (inmediato superior / fiscal de servicio):") || ""; if (await accion(() => api(`/api/permisos/${p.id}/aprobar`, { method: "POST", json: { autorizado_por: a } }), "Aprobado")) refrescar(); } }, "Aprobar") : null,
        puede() && p.estado === "PENDIENTE" ? h("button", { class: "sec", onclick: async () => { if (await accion(() => api(`/api/permisos/${p.id}/rechazar`, { method: "POST" }), "Rechazado")) refrescar(); } }, "Rechazar") : null,
        puede() && p.estado === "APROBADO" ? h("button", { class: "mal", onclick: async () => { if (confirm("¿Anular el permiso?") && await accion(() => api(`/api/permisos/${p.id}/anular`, { method: "POST" }), "Anulado")) refrescar(); } }, "Anular") : null) }], lista));
};
function formPermiso(emps, tipos) {
  const f = h("form", { onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f);
    const body = { empleado_id: +d.empleado_id, tipo_codigo: d.tipo_codigo, fecha_desde: d.fecha_desde, fecha_hasta: d.fecha_hasta || d.fecha_desde, hora_desde: d.hora_desde || null,
      hora_hasta: d.hora_hasta || null, motivo: d.motivo, doc_respaldo: d.doc_respaldo, autorizado_por: d.autorizado_por, gestion_vacacion: d.gestion_vacacion, saldo_vacacion: d.saldo_vacacion, aprobar: d.aprobar };
    const r = await accion(() => api("/api/permisos", { method: "POST", json: body }), "Solicitud registrada");
    if (r) { dlg.close(); verPdf(`/api/permisos/${r.id}/boleta.pdf`); refrescar(); }
  } },
    h("div", { class: "row" }, campo("Servidor", "empleado_id", { opts: emps.map((e) => [e.id, e.apellidos + " " + e.nombres + " (" + (MOD[e.modalidad] || "") + ")"]) }),
      campo("Tipo", "tipo_codigo", { opts: tipos.map((t) => [t.codigo, t.nombre + (t.con_goce ? "" : " (sin goce)")]) })),
    h("div", { class: "row" }, campo("Desde", "fecha_desde", { type: "date", req: true }), campo("Hasta", "fecha_hasta", { type: "date" }),
      campo("Hora desde (vacío = día completo)", "hora_desde", { type: "time" }), campo("Hora hasta", "hora_hasta", { type: "time" })),
    h("div", { class: "row" }, campo("Motivo", "motivo", { style: "min-width:300px" }), campo("Documento de respaldo", "doc_respaldo")),
    h("div", { class: "row" }, campo("Autorizado por (obligatorio para consultores: fiscal de servicio)", "autorizado_por", { style: "min-width:340px" }),
      campo("Gestión vacación", "gestion_vacacion"), campo("Saldo vacación", "saldo_vacacion"), campo("Aprobar de inmediato", "aprobar", { type: "checkbox" })),
    h("div", { class: "row", style: "margin-top:12px" }, h("button", { type: "submit" }, "Registrar"), h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cancelar")));
  const dlg = dialogo("Solicitud de permiso / licencia", f);
}

V.instructivos = async () => {
  const lista = await api("/api/instructivos");
  return h("div", {}, h("h2", {}, "Instructivos y cites oficiales de RR.HH."),
    puede() ? h("div", { class: "card" }, h("button", { onclick: formInstructivo }, "Nuevo instructivo")) : null,
    tabla([{ t: "Cite", f: (i) => i.cite }, { t: "Título", f: (i) => i.titulo }, { t: "Emisión", f: (i) => fdate(i.fecha_emision) }, { t: "Estado", f: (i) => h("span", { class: "tag " + (i.estado === "EMITIDO" ? "ok" : i.estado === "ANULADO" ? "mal" : "av") }, i.estado) },
      { t: "Destinatarios", n: 1, f: (i) => `${i.notificados}/${i.n_destinatarios} notificados` }, { t: "", f: (i) => h("button", { class: "sec", onclick: () => verInstructivo(i.id) }, "Abrir") }], lista));
};
async function formInstructivo() {
  const [unidades, emps] = await Promise.all([api("/api/unidades"), api("/api/empleados")]);
  const multi = (name, opts) => h("label", {}, name, h("select", { multiple: true, size: 5, name: "m_" + name }, opts.map(([v, t]) => h("option", { value: v }, t))));
  const f = h("form", { onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f);
    const sel = (n) => [...f.elements["m_" + n].selectedOptions].map((o) => o.value);
    const body = { titulo: d.titulo, contenido: d.contenido, fecha_emision: d.fecha_emision || null, todos: d.todos, empleados: sel("Personas").map(Number), unidades: sel("Unidades").map(Number),
      modalidades: sel("Modalidades"), cargos: d.cargos.split(",").map((x) => x.trim()).filter(Boolean) };
    const r = await accion(() => api("/api/instructivos", { method: "POST", json: body }), "Instructivo creado");
    if (r) { dlg.close(); refrescar(); }
  } },
    h("div", { class: "row" }, campo("Título / asunto", "titulo", { req: true, style: "min-width:420px" }), campo("Fecha de emisión", "fecha_emision", { type: "date" })),
    campo("Contenido (separe párrafos con una línea en blanco)", "contenido", { area: true, req: true }),
    h("h3", {}, "Destinatarios (se suman los criterios marcados)"),
    h("div", { class: "row" }, campo("Todo el personal activo", "todos", { type: "checkbox" }), multi("Unidades", unidades.map((u) => [u.id, u.nombre])), multi("Modalidades", Object.entries(MOD)),
      multi("Personas", emps.map((e) => [e.id, e.apellidos + " " + e.nombres])), campo("Cargos que contengan (separados por coma)", "cargos")),
    h("div", { class: "row", style: "margin-top:12px" }, h("button", { type: "submit" }, "Crear (BORRADOR)"), h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cancelar")));
  const dlg = dialogo("Nuevo instructivo", f);
}
async function verInstructivo(id) {
  const i = await api("/api/instructivos/" + id);
  const box = h("div", {}, h("p", {}, h("b", {}, i.cite), " — ", i.titulo), h("pre", { style: "white-space:pre-wrap;font:inherit" }, i.contenido),
    h("div", { class: "row" }, h("button", { class: "sec", onclick: () => verPdf(`/api/instructivos/${id}/pdf`) }, "Ver PDF"),
      puede() && i.estado === "BORRADOR" ? h("button", { onclick: async () => { if (await accion(() => api(`/api/instructivos/${id}/emitir`, { method: "POST" }), "Emitido")) { dlg.close(); refrescar(); } } }, "Emitir") : null,
      puede() && i.estado !== "ANULADO" ? h("button", { class: "mal", onclick: async () => { if (confirm("¿Anular? El cite no se reutiliza.") && await accion(() => api(`/api/instructivos/${id}/anular`, { method: "POST" }), "Anulado")) { dlg.close(); refrescar(); } } }, "Anular") : null,
      h("button", { class: "sec", onclick: () => dlg.close() }, "Cerrar")),
    h("h3", {}, "Notificación a destinatarios"),
    tabla([{ t: "Servidor", f: (d) => d.empleado }, { t: "Cargo", f: (d) => d.cargo }, { t: "Estado", f: (d) => d.notificacion },
      { t: "", f: (d) => (puede() && i.estado === "EMITIDO" ? ["NOTIFICADO", "RECIBIDO"].map((n) => h("button", { class: "sec", style: "margin-right:4px", onclick: async () => { if (await accion(() => api(`/api/instructivos/${id}/destinatarios/${d.id}`, { method: "PUT", json: { notificacion: n } }), n)) { dlg.close(); verInstructivo(id); } } }, n.toLowerCase())) : "") }], i.destinatarios));
  const dlg = dialogo("Instructivo " + i.cite + " · " + i.estado, box);
}

V.reportes = async () => {
  const q = `${S.anio}/${S.mes}`, suf = `${S.anio}-${String(S.mes).padStart(2, "0")}`;
  const emitir = h("input", { type: "checkbox" });
  const delim = h("select", {}, h("option", { value: "tab" }, "Tabulador (.txt)"), h("option", { value: "coma" }, "Coma (.csv)"), h("option", { value: "pyc" }, "Punto y coma (.csv)"));
  const bom = h("input", { type: "checkbox" });
  const R = (t, d, path, nombre, extra) => h("div", { class: "card" }, h("b", {}, t), h("p", { class: "muted" }, d), extra || null,
    h("button", { onclick: () => descargar(`/api/reportes/${q}/${path}`, nombre) }, "Descargar"));
  return h("div", {}, h("h2", {}, "Reportes y planillas"), h("div", { class: "card" }, selPeriodo(refrescar), h("p", { class: "muted" }, "Los reportes de un periodo abierto se recalculan automáticamente al descargarse; un periodo cerrado usa lo congelado.")),
    h("div", { class: "card" }, h("b", {}, "1. Informe de Asistencia de Personal (.docx)"), h("p", { class: "muted" }, "Informe técnico editable (membrete, antecedentes, marco normativo, análisis, cuadro resumen, conclusiones y firmas)."),
      h("label", { style: "flex-direction:row;align-items:center;gap:6px;margin-bottom:8px" }, emitir, "Emitir con N° correlativo oficial (consume número; si no, sale como BORRADOR)"),
      h("button", { onclick: () => descargar(`/api/reportes/${q}/informe.docx?emitir=${emitir.checked}`, `Informe_Asistencia_${suf}.docx`) }, "Descargar")),
    R("2. Planilla de Nuevo Personal (.xlsx)", "Altas del periodo: designación/contrato, partida, vigencia.", "nuevos.xlsx", `Planilla_Nuevo_Personal_${suf}.xlsx`),
    R("3. Planilla de Personal Desvinculado (.xlsx)", "Bajas del periodo con causal y fecha efectiva.", "desvinculados.xlsx", `Planilla_Desvinculados_${suf}.xlsx`),
    R("4. Planilla de Sueldos y Salarios (.xlsx)", "Por modalidad: Permanente, Eventual y Consultores; con descuentos, aportes y líquido pagable.", "planilla.xlsx", `Planilla_Sueldos_${suf}.xlsx`),
    R("5. Reporte detallado de asistencia, faltas y retrasos (.xlsx)", "Resumen institucional, detalle diario por servidor e imputación de faltas/retrasos.", "asistencia.xlsx", `Reporte_Asistencia_${suf}.xlsx`),
    h("div", { class: "card" }, h("b", {}, "6. Consolidado plano para auditoría (UAI / CGE) — .txt/.csv UTF-8 y .xlsx"), h("p", { class: "muted" }, "Periodo, C.I., código, tipo de contrato, días laborables, asistidos, faltas, minutos de retraso, días justificados e importe de descuentos."),
      h("div", { class: "row" }, h("label", {}, "Delimitador", delim), h("label", { style: "flex-direction:row;align-items:center;gap:6px" }, bom, "Incluir BOM (para Excel antiguo)"),
        h("button", { onclick: () => descargar(`/api/reportes/${q}/auditoria.txt?delimitador=${delim.value}&bom=${bom.checked}`, "consolidado.txt") }, "Descargar .txt/.csv"),
        h("button", { class: "sec", onclick: () => descargar(`/api/reportes/${q}/auditoria.xlsx`, "consolidado.xlsx") }, "Descargar .xlsx (solo títulos y datos)"))));
};
V.config = async () => {
  const [ent, hors, escMin, escCant, fer] = await Promise.all([api("/api/entidad"), api("/api/horarios"), api("/api/escala/MINUTOS"), api("/api/escala/CANTIDAD"), api(`/api/feriados?anio=${S.anio}`)]);
  const f = h("form", { class: "card", onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f); delete d.id;
    if (await accion(() => api("/api/entidad", { method: "PUT", json: d }), "Parámetros guardados")) refrescar();
  } }, h("h3", { style: "margin-top:0" }, "Datos institucionales y reglas de cálculo"),
    h("div", { class: "row" }, campo("Nombre de la entidad", "nombre", { value: ent.nombre, style: "min-width:340px" }), campo("Sigla del municipio", "sigla", { value: ent.sigla, style: "width:100px" }), campo("Código SIGEP", "codigo_sigep", { value: ent.codigo_sigep }), campo("Ciudad / localidad", "ciudad", { value: ent.ciudad })),
    h("div", { class: "row" }, campo("Dirección", "direccion", { value: ent.direccion, style: "min-width:320px" }), campo("Prefijo de cites", "prefijo_cite", { value: ent.prefijo_cite }), campo("Reglamento Interno (RIP)", "reglamento_rip", { value: ent.reglamento_rip, style: "min-width:240px" })),
    h("div", { class: "row" }, campo("Máxima Autoridad Ejecutiva", "mae_nombre", { value: ent.mae_nombre }), campo("Cargo MAE", "mae_cargo", { value: ent.mae_cargo }), campo("Responsable de RR.HH.", "rrhh_nombre", { value: ent.rrhh_nombre }), campo("Cargo", "rrhh_cargo", { value: ent.rrhh_cargo })),
    h("div", { class: "row" }, campo("Aprueba el informe", "aprobador_nombre", { value: ent.aprobador_nombre }), campo("Cargo", "aprobador_cargo", { value: ent.aprobador_cargo, style: "min-width:300px" })),
    h("div", { class: "row" }, campo("Escala de sanción por", "escala_modo", { opts: [["MINUTOS", "Minutos acumulados"], ["CANTIDAD", "Cantidad de retrasos"]], value: ent.escala_modo }),
      campo("Factor falta injustificada (planta/eventual)", "factor_falta_planta", { type: "number", step: "0.01", value: ent.factor_falta_planta }), campo("Factor falta (consultor)", "factor_falta_consultor", { type: "number", step: "0.01", value: ent.factor_falta_consultor }),
      campo("Días justificados libres/mes (consultor)", "max_justificados_consultor", { type: "number", step: "0.5", value: ent.max_justificados_consultor })),
    h("div", { class: "row" }, campo("Aporte laboral AFP/Gestora", "tasa_afp", { type: "number", step: "0.0001", value: ent.tasa_afp }), campo("Aporte patronal (informativo)", "tasa_patronal", { type: "number", step: "0.0001", value: ent.tasa_patronal }),
      campo("Superada la tolerancia, contar retraso completo", "tolerancia_cuenta_total", { type: "checkbox", value: ent.tolerancia_cuenta_total }), campo("Contar salida anticipada como retraso", "contar_salida_anticipada", { type: "checkbox", value: ent.contar_salida_anticipada })),
    puede() ? h("button", { type: "submit" }, "Guardar") : null);
  const escalaTabla = (modo, filas) => {
    const area = h("textarea", { style: "min-height:100px" }, filas.map((x) => `${x.desde};${x.hasta ?? ""};${x.dias_descuento};${x.sancion}`).join("\n"));
    return h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "Escala de sanción por " + (modo === "MINUTOS" ? "minutos acumulados" : "cantidad de retrasos") + (ent.escala_modo === modo ? " (ACTIVA)" : "")),
      h("p", { class: "muted" }, "Una fila por tramo: desde;hasta;días de descuento;sanción  (hasta vacío = sin tope)"), area,
      puede() ? h("button", { onclick: async () => {
        const filas = area.value.split("\n").filter((l) => l.trim()).map((l) => { const [d, hh, dd, ...s] = l.split(";"); return { desde: +d, hasta: hh.trim() === "" ? null : +hh, dias_descuento: +dd, sancion: s.join(";").trim() }; });
        await accion(() => api("/api/escala/" + modo, { method: "PUT", json: filas }), "Escala guardada");
      } }, "Guardar escala") : null);
  };
  const horarios = hors.map((x) => {
    const g = h("form", { class: "card", onsubmit: async (ev) => {
      ev.preventDefault();
      const d = leer(g);
      const turnos = []; for (let i = 1; i <= 4; i++) if (d["e" + i] && d["s" + i]) turnos.push({ nombre: d["n" + i] || "Turno " + i, hora_entrada: d["e" + i], hora_salida: d["s" + i] });
      if (await accion(() => api("/api/horarios/" + x.id, { method: "PUT", json: { nombre: d.nombre, es_defecto: d.es_defecto, activo: true, tolerancia_min: d.tolerancia_min, umbral_grave_min: d.umbral_grave_min, dias_laborables: d.dias_laborables, turnos } }), "Horario guardado")) refrescar();
    } }, h("h3", { style: "margin-top:0" }, "Horario: " + x.nombre + (x.es_defecto ? " (por defecto)" : "")),
      h("div", { class: "row" }, campo("Nombre", "nombre", { value: x.nombre }), campo("Tolerancia (min)", "tolerancia_min", { type: "number", min: 0, value: x.tolerancia_min, style: "width:100px" }),
        campo("Retraso grave > (min)", "umbral_grave_min", { type: "number", min: 1, value: x.umbral_grave_min, style: "width:100px" }), campo("Días laborables (0=lun … 6=dom)", "dias_laborables", { value: x.dias_laborables, style: "width:110px" }),
        campo("Por defecto", "es_defecto", { type: "checkbox", value: x.es_defecto })),
      [1, 2, 3, 4].map((i) => h("div", { class: "row" }, campo("Turno " + i, "n" + i, { value: x.turnos[i - 1]?.nombre || "", style: "width:120px" }), campo("Entrada", "e" + i, { type: "time", value: x.turnos[i - 1]?.hora_entrada }), campo("Salida", "s" + i, { type: "time", value: x.turnos[i - 1]?.hora_salida }))),
      puede() ? h("button", { type: "submit", style: "margin-top:8px" }, "Guardar horario") : null);
    return g;
  });
  const fd = h("input", { type: "date" }), fx = h("input", { placeholder: "Descripción", style: "min-width:240px" });
  return h("div", {}, h("h2", {}, "Configuración institucional"), f, horarios, escalaTabla("MINUTOS", escMin), escalaTabla("CANTIDAD", escCant),
    h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "Feriados " + S.anio), puede() ? h("div", { class: "row" }, h("label", {}, "Fecha", fd), h("label", {}, "Descripción", fx), h("button", { onclick: async () => { if (await accion(() => api("/api/feriados", { method: "POST", json: { fecha: fd.value, descripcion: fx.value } }), "Guardado")) refrescar(); } }, "Agregar")) : null,
      tabla([{ t: "Fecha", f: (x) => fdate(x.fecha) }, { t: "Descripción", f: (x) => x.descripcion }, { t: "", f: (x) => (puede() ? h("button", { class: "sec", onclick: async () => { if (await accion(() => api("/api/feriados/" + x.fecha, { method: "DELETE" }))) refrescar(); } }, "Quitar") : "") }], fer)));
};

V.respaldos = async () => {
  const lista = await api("/api/backup");
  const pw = h("input", { type: "password", autocomplete: "new-password" }), dest = h("input", { placeholder: "Opcional: ruta local o USB (ej. E:\\Respaldos)", style: "min-width:320px" });
  const fr = h("input", { type: "file" }), hr = h("input", { placeholder: "SHA-256 de referencia", style: "min-width:420px" }), pr = h("input", { type: "password", autocomplete: "off" });
  const out = h("pre", { class: "muted" });
  const enviar = async (ruta, restaurar) => {
    if (!fr.files[0]) return toast("Seleccione el archivo .sql.enc", "err");
    const fd = new FormData(); fd.append("archivo", fr.files[0]); fd.append("sha256", hr.value); fd.append("password", pr.value);
    const r = await accion(() => api(ruta, { method: "POST", form: fd }));
    if (r) { out.textContent = JSON.stringify(r, null, 2); if (restaurar) toast("Restauración completada; vuelva a ingresar", "ok"); }
  };
  return h("div", {}, h("h2", {}, "Respaldos y recuperación"),
    h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "Crear copia de seguridad cifrada (AES-256-GCM)"),
      h("div", { class: "row" }, h("label", {}, "Contraseña de cifrado (mín. 8; anótela: sin ella no se puede restaurar)", pw), h("label", {}, "Destino", dest),
        h("button", { onclick: async () => { const r = await accion(() => api("/api/backup", { method: "POST", json: { password: pw.value, destino: dest.value } }), "Respaldo creado"); if (r) { out.textContent = JSON.stringify(r, null, 2); setTimeout(refrescar, 4000); } } }, "Crear respaldo"))),
    h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "Verificar / restaurar"),
      h("div", { class: "row" }, h("label", {}, "Archivo", fr), h("label", {}, "SHA-256 (archivo .sha256)", hr), h("label", {}, "Contraseña", pr),
        h("button", { class: "sec", onclick: () => enviar("/api/backup/verificar") }, "Verificar integridad"),
        h("button", { class: "mal", onclick: () => confirm("Se reemplazarán TODOS los datos actuales por los del respaldo (se guarda una copia previa). ¿Continuar?") && enviar("/api/backup/restaurar", true) }, "Restaurar"))),
    out,
    tabla([{ t: "Fecha", f: (b) => b.ts.replace("T", " ") }, { t: "Archivo", f: (b) => b.archivo }, { t: "Tamaño", n: 1, f: (b) => b.bytes }, { t: "SHA-256", f: (b) => b.sha256 }, { t: "Usuario", f: (b) => b.usuario },
      { t: "", f: (b) => h("button", { class: "sec", onclick: () => descargar(`/api/backup/${b.archivo}/descargar`, b.archivo) }, "Descargar") }], lista));
};

V.auditoria = async () => {
  const lista = await api("/api/auditoria?limite=300");
  const out = h("span", { class: "tag" });
  return h("div", {}, h("h2", {}, "Bitácora de auditoría (encadenada por hash)"),
    h("div", { class: "card row" }, h("button", { onclick: async () => { const r = await accion(() => api("/api/auditoria/verificar")); if (r) { out.textContent = r.ok ? `Cadena íntegra (${r.registros} registros)` : `¡ALTERACIÓN detectada en el registro ${r.primer_error_id}!`; out.className = "tag " + (r.ok ? "ok" : "mal"); } } }, "Verificar integridad de la cadena"), out),
    tabla([{ t: "#", f: (a) => a.id }, { t: "Fecha", f: (a) => a.ts }, { t: "Usuario", f: (a) => a.usuario }, { t: "Acción", f: (a) => a.accion }, { t: "Entidad", f: (a) => a.entidad + " " + a.entidad_id }, { t: "Detalle", f: (a) => a.detalle }, { t: "Hash", f: (a) => a.hash }], lista));
};

V.licencia = async () => {
  const e = await api("/api/licencia");
  const cod = h("textarea", { placeholder: "Pegue aquí el código de activación (JBP1.…)" });
  const copiar = async () => { try { await navigator.clipboard.writeText(e.id_equipo); toast("Código de equipo copiado", "ok"); } catch { toast("Seleccione y copie el código manualmente", "err"); } };
  return h("div", {}, h("h2", {}, "Licencia y activación"),
    h("div", { class: "card" }, h("span", { class: "tag " + (e.estado === "ACTIVADA" ? "ok" : e.bloqueado ? "mal" : "av") }, e.estado.replace("_", " ")), h("p", {}, e.mensaje),
      e.entidad ? h("p", {}, h("b", {}, "Licenciado a: "), e.entidad) : null, e.vence ? h("p", {}, h("b", {}, "Vence: "), fdate(e.vence)) : null),
    h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "1. Código de este equipo"), h("p", { class: "muted" }, "Envíe este código a su proveedor (JB) para recibir el código de activación."),
      h("div", { class: "row" }, h("input", { readonly: true, value: e.id_equipo, style: "font:600 18px Consolas,monospace;width:320px", onclick: (ev) => ev.target.select() }), h("button", { class: "sec", onclick: copiar }, "Copiar"))),
    S.user.rol === "ADMIN" ? h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "2. Ingresar el código de activación"), cod,
      h("button", { onclick: async () => { if (await accion(() => api("/api/licencia/activar", { method: "POST", json: { codigo: cod.value } }), "Licencia activada")) refrescar(); } }, "Activar")) : h("p", { class: "muted" }, "Solo un administrador puede activar la licencia."),
    h("p", { class: "muted" }, "Sin licencia, tras el periodo de prueba (30 días) el sistema pasa a modo SOLO LECTURA: puede consultar, respaldar y activar, pero no registrar, importar, procesar ni generar reportes. Los datos nunca se pierden."));
};

V.usuarios = async () => {
  const lista = await api("/api/usuarios");
  return h("div", {}, h("h2", {}, "Usuarios y roles"), h("div", { class: "card" }, h("button", { onclick: formUsuario }, "Nuevo usuario"), h("p", { class: "muted" }, "ADMIN: todo. RRHH: opera personal, asistencia, permisos y reportes. CONSULTA: solo lectura y descargas.")),
    tabla([{ t: "Usuario", f: (u) => u.username }, { t: "Nombre", f: (u) => u.nombre }, { t: "Rol", f: (u) => u.rol }, { t: "Activo", f: (u) => (u.activo ? "Sí" : "No") },
      { t: "", f: (u) => h("button", { class: "sec", onclick: () => formUsuario(u) }, "Editar") }], lista));
};
function formUsuario(u) {
  const f = h("form", { onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f); if (u && !d.password) delete d.password;
    if (await accion(() => api(u ? "/api/usuarios/" + u.id : "/api/usuarios", { method: u ? "PUT" : "POST", json: d }), "Guardado")) { dlg.close(); refrescar(); }
  } }, h("div", { class: "row" }, campo("Usuario", "username", { req: true, value: u?.username }), campo("Nombre", "nombre", { value: u?.nombre }),
    campo("Rol", "rol", { opts: [["RRHH", "RRHH"], ["CONSULTA", "CONSULTA"], ["ADMIN", "ADMIN"]], value: u?.rol || "RRHH" }),
    campo(u ? "Nueva contraseña (opcional)" : "Contraseña (mín. 8)", "password", { type: "password", req: !u }), campo("Activo", "activo", { type: "checkbox", value: u ? u.activo : true })),
    h("div", { class: "row", style: "margin-top:12px" }, h("button", { type: "submit" }, "Guardar"), h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cancelar")));
  const dlg = dialogo(u ? "Editar usuario" : "Nuevo usuario", f);
}

/* ============================ MULTAS Y DESCUENTOS ============================ */
V.multas = async () => {
  const [lista, emps] = await Promise.all([api(`/api/ajustes?anio=${S.anio}&mes=${S.mes}`), api("/api/empleados")]);
  const f = h("form", { class: "card", onsubmit: async (ev) => {
    ev.preventDefault();
    const d = leer(f);
    const r = await accion(() => api("/api/ajustes", { method: "POST", json: { anio: S.anio, mes: S.mes, empleado_id: +d.empleado_id, tipo: d.tipo, concepto: d.concepto, monto: d.monto, referencia: d.referencia } }), "Registrado y aplicado a la planilla");
    if (r) refrescar();
  } },
    h("h3", { style: "margin-top:0" }, `Registrar multa o descuento adicional — ${MESES[S.mes - 1]} ${S.anio}`),
    h("div", { class: "row" }, campo("Servidor", "empleado_id", { opts: emps.map((e) => [e.id, e.apellidos + " " + e.nombres]) }), campo("Tipo", "tipo", { opts: [["MULTA", "Multa"], ["DESCUENTO", "Descuento adicional"]] }),
      campo("Monto Bs", "monto", { type: "number", step: "0.01", min: 0.01, req: true }), campo("Concepto", "concepto", { req: true, style: "min-width:300px" }), campo("Memorándum / resolución de respaldo", "referencia")),
    puede() ? h("button", { type: "submit", style: "margin-top:10px" }, "Registrar") : null,
    h("p", { class: "muted" }, "Se suma a la columna «Faltas, atrasos y otros» de las planillas y aparece en el informe, el reporte detallado y el consolidado de auditoría. No puede dejar el líquido en negativo."));
  return h("div", {}, h("h2", {}, "Multas y descuentos adicionales"), h("div", { class: "card row" }, selPeriodo(refrescar)), puede() ? f : null,
    tabla([{ t: "Servidor", f: (a) => a.empleado }, { t: "C.I.", f: (a) => a.ci }, { t: "Tipo", f: (a) => a.tipo }, { t: "Concepto", f: (a) => a.concepto }, { t: "Referencia", f: (a) => a.referencia },
      { t: "Monto Bs", n: 1, f: (a) => money(a.monto) }, { t: "Estado", f: (a) => h("span", { class: "tag " + (a.estado === "ACTIVO" ? "ok" : "mal") }, a.estado) },
      { t: "", f: (a) => (puede() && a.estado === "ACTIVO" ? h("button", { class: "mal", onclick: async () => { if (confirm("¿Anular? La planilla se recalcula.") && await accion(() => api(`/api/ajustes/${a.id}/anular`, { method: "POST" }), "Anulado")) refrescar(); } }, "Anular") : "") }], lista));
};

/* ============================ MEMORÁNDUMS ============================ */
const MEMO_TIPOS = { DESIGNACION: "Designación de cargo", ACEPTACION_RENUNCIA: "Aceptación de renuncia", AGRADECIMIENTO: "Agradecimiento de funciones" };
const tagMemo = (e) => h("span", { class: "tag " + (e === "EMITIDO" ? "ok" : e === "ANULADO" ? "mal" : "av") }, e);

V.memos = async () => {
  S.memoTab = S.memoTab || "lista";
  const tabs = h("div", { class: "row", style: "margin-bottom:12px" }, [["lista", "Memorándums"], ["cites", "Control de cites"], ["config", "Membrete y plantillas"]].map(([k, t]) =>
    h("button", { class: S.memoTab === k ? "" : "sec", onclick: () => { S.memoTab = k; refrescar(); } }, t)));
  const cuerpo = S.memoTab === "cites" ? await memoCites() : S.memoTab === "config" ? await memoConfig() : await memoLista();
  return h("div", {}, h("h2", {}, "Memorándums de Recursos Humanos"), tabs, cuerpo);
};

async function memoLista() {
  const f = S.memoFiltro || (S.memoFiltro = { tipo: "", estado: "", gestion: "", q: "" });
  const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString();
  const lista = await api("/api/memorandums" + (qs ? "?" + qs : ""));
  const sel = (k, opts) => h("select", { onchange: (e) => { f[k] = e.target.value; refrescar(); } }, opts.map(([v, t]) => h("option", { value: v, selected: f[k] === v }, t)));
  return h("div", {}, h("div", { class: "card row" },
    puede() ? h("button", { onclick: () => formMemo(null) }, "Nuevo memorándum") : null,
    h("label", {}, "Tipo", sel("tipo", [["", "Todos"], ...Object.entries(MEMO_TIPOS)])), h("label", {}, "Estado", sel("estado", [["", "Todos"], ["BORRADOR", "Borrador"], ["EMITIDO", "Emitido"], ["ANULADO", "Anulado"]])),
    h("label", {}, "Gestión", h("input", { type: "number", value: f.gestion, style: "width:90px", onchange: (e) => { f.gestion = e.target.value; refrescar(); } })),
    h("label", {}, "Buscar (cite, nombre, cargo)", h("input", { value: f.q, onchange: (e) => { f.q = e.target.value; refrescar(); } }))),
    tabla([{ t: "CITE", f: (m) => m.cite || h("span", { class: "muted" }, "(sin número: borrador)") }, { t: "Tipo", f: (m) => m.tipo_nombre }, { t: "Fecha", f: (m) => fdate(m.fecha) }, { t: "Destinatario", f: (m) => m.destinatario },
      { t: "Cargo", f: (m) => m.cargo }, { t: "Efectiva", f: (m) => fdate(m.fecha_efectiva) }, { t: "Estado", f: (m) => tagMemo(m.estado) },
      { t: "Recepción", f: (m) => (m.recibido_fecha ? fdate(m.recibido_fecha) : m.estado === "EMITIDO" ? "pendiente" : "") }, { t: "", f: (m) => h("button", { class: "sec", onclick: () => formMemo(m.id) }, "Abrir") }], lista));
}

async function formMemo(id) {
  const [emps, m] = await Promise.all([api("/api/empleados"), id ? api("/api/memorandums/" + id) : Promise.resolve(null)]);
  const ro = m && m.estado !== "BORRADOR";
  const hoy = new Date().toISOString().slice(0, 10);
  const v = m || { tipo: "DESIGNACION", fecha: hoy, fecha_efectiva: hoy, destinatario: "", destinatario_ci: "", cargo: "", referencia: "", cuerpo: "", datos: {}, empleado_id: null };
  const dts = v.datos || {};
  const f = h("form", { onsubmit: (e) => e.preventDefault() });
  const dis = ro ? { disabled: true } : {};
  const tipoSel = h("select", { name: "tipo", ...dis, onchange: () => { pinta(); redactar(); } }, Object.entries(MEMO_TIPOS).map(([k, t]) => h("option", { value: k, selected: v.tipo === k }, t)));
  const empSel = h("select", { name: "empleado_id", ...dis, onchange: () => {
    const e = emps.find((x) => x.id === +empSel.value);
    if (e) { f.elements.destinatario.value = e.nombres + " " + e.apellidos; f.elements.destinatario_ci.value = e.ci + (e.complemento ? "-" + e.complemento : ""); if (tipoSel.value !== "DESIGNACION" || !f.elements.cargo.value) f.elements.cargo.value = e.cargo; redactar(); }
  } }, h("option", { value: "" }, "— Persona no registrada (escribir datos) —"), emps.map((e) => h("option", { value: e.id, selected: v.empleado_id === e.id }, e.apellidos + " " + e.nombres + " · " + e.cargo)));
  const extra = h("div", {});
  const cuerpo = h("textarea", { name: "cuerpo", style: "min-height:300px;font:13px/1.5 Consolas,monospace", ...dis }, v.cuerpo);
  cuerpo.value = v.cuerpo;
  const ref = h("input", { name: "referencia", value: v.referencia, ...dis });
  const redactar = async () => {
    if (ro) return;
    const d = leer(f);
    const r = await accion(() => api("/api/memorandums/texto", { method: "POST", json: { tipo: d.tipo, fecha: d.fecha || null, fecha_efectiva: d.fecha_efectiva || null, fecha_renuncia: d.fecha_renuncia || null, destinatario: d.destinatario, cargo: d.cargo,
      datos: { plazo_entrega_dias: d.plazo_entrega_dias || 3, plazo_dj_dias: d.plazo_dj_dias || 30, copias_dj: d.copias_dj || 3 } } }));
    if (r) { cuerpo.value = r.cuerpo; ref.value = r.referencia; }
  };
  const pinta = () => {
    const t = tipoSel.value;
    extra.replaceChildren(...[
      t === "ACEPTACION_RENUNCIA" ? h("div", { class: "row" }, campo("Fecha de la renuncia", "fecha_renuncia", { type: "date", value: dts.fecha_renuncia || "" }), campo("Plazo de entrega (días hábiles)", "plazo_entrega_dias", { type: "number", min: 1, value: dts.plazo_entrega_dias || 3 }),
        campo("Declaración jurada: plazo (días)", "plazo_dj_dias", { type: "number", min: 1, value: dts.plazo_dj_dias || 30 }), campo("Copias", "copias_dj", { type: "number", min: 1, value: dts.copias_dj || 3 })) : null,
      !ro && t !== "DESIGNACION" ? h("div", { class: "row" }, campo("Registrar la baja del servidor al emitir", "registrar_baja", { type: "checkbox", value: dts.registrar_baja !== false }),
        t === "AGRADECIMIENTO" ? campo("Causal de la baja", "causal", { opts: [["CONCLUSION_CONTRATO", "Conclusión de funciones/contrato"], ["DESTITUCION", "Destitución"], ["OTRO", "Otro"]], value: dts.causal || "CONCLUSION_CONTRATO" }) : null) : null,
      !ro && t === "DESIGNACION" ? h("div", { class: "row" }, campo("Actualizar el cargo del servidor y el N° de documento del contrato al emitir", "actualizar_cargo", { type: "checkbox", value: dts.actualizar_cargo !== false })) : null].filter(Boolean));
    if (ro) extra.querySelectorAll("input,select").forEach((x) => (x.disabled = true));
  };
  const nn = (...xs) => xs.filter((x) => x != null && x !== false);
  f.append(...nn(
    m ? h("p", {}, tagMemo(m.estado), " ", h("b", {}, m.cite || "Borrador sin número"), m.efecto ? " · " + m.efecto : "", m.estado === "ANULADO" ? " · Motivo: " + m.motivo_anulacion : "") : null,
    h("div", { class: "row" }, h("label", {}, "Tipo", tipoSel), h("label", { style: "min-width:340px" }, "Servidor", empSel)),
    h("div", { class: "row" }, campo("Destinatario (nombre completo)", "destinatario", { req: true, value: v.destinatario, style: "min-width:320px" }), campo("C.I.", "destinatario_ci", { value: v.destinatario_ci }),
      campo("Cargo (en una designación: el cargo al que se designa)", "cargo", { req: true, value: v.cargo, style: "min-width:320px" })),
    h("div", { class: "row" }, campo("Fecha del memorándum", "fecha", { type: "date", req: true, value: v.fecha }), campo("Fecha efectiva", "fecha_efectiva", { type: "date", req: true, value: v.fecha_efectiva })), extra,
    h("div", { class: "row", style: "margin-top:8px" }, h("label", { style: "flex:1" }, "Referencia (REF.-)", ref), !ro ? h("button", { type: "button", class: "sec", onclick: redactar }, "Redactar desde plantilla") : null),
    h("label", {}, "Texto del memorándum (**negrita**, «## título centrado», «- viñeta»)", cuerpo),
    h("div", { class: "row", style: "margin-top:12px" },
      !ro && puede() ? h("button", { type: "button", onclick: async () => { const r = await guardar(); if (r) { dlg.close(); refrescar(); } } }, "Guardar borrador") : null,
      !ro && puede() ? h("button", { type: "button", class: "sec", onclick: async () => { const r = await guardar(); if (r) verPdf(`/api/memorandums/${r.id}/pdf`); } }, "Vista previa PDF") : null,
      !ro && puede() ? h("button", { type: "button", onclick: async () => { const r = await guardar(); if (!r) return; if (!confirm("Al emitir se asigna el número de CITE oficial (no se puede deshacer; solo anular). ¿Emitir?")) return; const d = leer(f);
        const e = await accion(() => api(`/api/memorandums/${r.id}/emitir`, { method: "POST", json: { registrar_baja: tipoSel.value === "DESIGNACION" ? false : !!d.registrar_baja, causal: d.causal || "CONCLUSION_CONTRATO" } }), "Memorándum emitido");
        if (e) { dlg.close(); verPdf(`/api/memorandums/${e.id}/pdf`); refrescar(); } } }, "Emitir (asignar CITE)") : null,
      !ro && m && puede() ? h("button", { type: "button", class: "mal", onclick: async () => { if (confirm("¿Eliminar el borrador?") && await accion(() => api("/api/memorandums/" + m.id, { method: "DELETE" }), "Eliminado")) { dlg.close(); refrescar(); } } }, "Eliminar borrador") : null,
      m && m.estado !== "BORRADOR" ? h("button", { type: "button", class: "sec", onclick: () => verPdf(`/api/memorandums/${m.id}/pdf`) }, "Ver PDF") : null,
      m && m.estado !== "BORRADOR" ? h("button", { type: "button", class: "sec", onclick: () => descargar(`/api/memorandums/${m.id}/docx`, "memorandum.docx") }, "Descargar Word") : null,
      m && m.estado === "EMITIDO" && puede() ? h("button", { type: "button", class: "sec", onclick: async () => { const fecha = prompt("Fecha de recepción (AAAA-MM-DD):", hoy); if (!fecha) return; const por = prompt("Recibido por:", m.destinatario) || ""; if (await accion(() => api(`/api/memorandums/${m.id}/recepcion`, { method: "POST", json: { fecha, recibido_por: por } }), "Recepción registrada")) { dlg.close(); refrescar(); } } }, "Registrar recepción") : null,
      m && m.estado === "EMITIDO" && puede() ? h("button", { type: "button", class: "mal", onclick: async () => { const mo = prompt("Motivo de la anulación (mínimo 10 caracteres; el número NO se reutiliza):"); if (mo && await accion(() => api(`/api/memorandums/${m.id}/anular`, { method: "POST", json: { motivo: mo } }), "Anulado")) { dlg.close(); refrescar(); } } }, "Anular") : null,
      h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cerrar"))));
  async function guardar() {
    const d = leer(f);
    const datos = { fecha_renuncia: d.fecha_renuncia || undefined, plazo_entrega_dias: d.plazo_entrega_dias || undefined, plazo_dj_dias: d.plazo_dj_dias || undefined, copias_dj: d.copias_dj || undefined,
      registrar_baja: d.registrar_baja, causal: d.causal, actualizar_cargo: d.actualizar_cargo };
    const body = { tipo: d.tipo, fecha: d.fecha, fecha_efectiva: d.fecha_efectiva, empleado_id: d.empleado_id ? +d.empleado_id : null, destinatario: d.destinatario, destinatario_ci: d.destinatario_ci, cargo: d.cargo,
      referencia: d.referencia, cuerpo: d.cuerpo, datos };
    return accion(() => api(m ? "/api/memorandums/" + m.id : "/api/memorandums", { method: m ? "PUT" : "POST", json: body }));
  }
  pinta();
  const dlg = dialogo(m ? (m.cite || "Borrador de memorándum") + " · " + m.tipo_nombre : "Nuevo memorándum", f);
  dlg.style.maxWidth = "980px";
  if (!m) redactar();
}

async function memoCites() {
  const anio = S.citesAnio || new Date().getFullYear();
  const [r, series] = await Promise.all([api("/api/cites/memorandum/" + anio), api("/api/cites")]);
  const nuevo = h("input", { type: "number", min: r.siguiente, value: r.siguiente, style: "width:110px" }), mot = h("input", { placeholder: "Motivo (mín. 10 caracteres)", style: "min-width:300px" });
  return h("div", {}, h("div", { class: "card row" }, h("label", {}, "Gestión", h("input", { type: "number", value: anio, style: "width:100px", onchange: (e) => { S.citesAnio = +e.target.value; refrescar(); } })),
    h("button", { class: "sec", onclick: () => descargar(`/api/memorandums-registro.xlsx?gestion=${anio}`, "registro_cites.xlsx") }, "Descargar libro de registro (.xlsx)")),
    h("div", { class: "kpis" }, [["Último número", r.ultimo], ["Siguiente", r.siguiente], ["Emitidos", r.emitidos], ["Anulados", r.anulados], ["Saltados", r.saltados.length]].map(([t, x]) => h("div", { class: "kpi" }, t, h("b", {}, x)))),
    r.saltados.length ? h("div", { class: "banner" }, "Números saltados (sin memorándum): " + r.saltados.join(", ") + ". Quedan registrados para la auditoría.") : null,
    S.user.rol === "ADMIN" ? h("div", { class: "card" }, h("b", {}, "Continuar una numeración llevada en papel"), h("p", { class: "muted" }, "Define el número del PRÓXIMO memorándum de la gestión. Nunca retrocede y queda en la bitácora."),
      h("div", { class: "row" }, h("label", {}, "Próximo N°", nuevo), h("label", {}, "Motivo", mot),
        h("button", { onclick: async () => { if (await accion(() => api("/api/cites/memorandum/siguiente", { method: "POST", json: { gestion: anio, numero: +nuevo.value, motivo: mot.value } }), "Numeración actualizada")) refrescar(); } }, "Aplicar"))) : null,
    h("h3", {}, `Registro de cites ${anio}`), tabla([{ t: "N°", n: 1, f: (d) => d.n }, { t: "CITE", f: (d) => d.cite }, { t: "Estado", f: (d) => (d.estado === "SALTADO" ? h("span", { class: "tag av" }, "SALTADO") : tagMemo(d.estado)) }, { t: "Tipo", f: (d) => d.tipo },
      { t: "Fecha", f: (d) => fdate(d.fecha) }, { t: "Destinatario", f: (d) => d.destinatario }], r.detalle.slice().reverse()),
    h("h3", {}, "Todas las series de cites del sistema"), tabla([{ t: "Serie", f: (s) => s.nombre }, { t: "Gestión", f: (s) => s.gestion }, { t: "Último", n: 1, f: (s) => s.ultimo }, { t: "Siguiente", n: 1, f: (s) => s.siguiente }], series));
}

async function memoConfig() {
  const [c, pls] = await Promise.all([api("/api/memo-config"), api("/api/memo-plantillas")]);
  const logoBox = h("div", { style: "min-height:60px" });
  if (c.tiene_logo) { const r = await api("/api/memo-config/logo", { blob: true }); logoBox.append(h("img", { src: URL.createObjectURL(await r.blob()), style: "max-height:90px;border:1px solid #E3D3BF;border-radius:6px;padding:4px;background:#fff" })); }
  const fl = h("input", { type: "file", accept: "image/png,image/jpeg" });
  const f = h("form", { class: "card", onsubmit: async (ev) => { ev.preventDefault(); if (await accion(() => api("/api/memo-config", { method: "PUT", json: leer(f) }), "Membrete guardado")) refrescar(); } },
    h("h3", { style: "margin-top:0" }, "Membrete, cite y firma"),
    h("div", { class: "row" }, campo("Prefijo del CITE (resultado: PREFIJO/N°077/2026)", "prefijo", { value: c.prefijo, req: true, style: "min-width:280px" }), campo("Decreto de la estructura organizacional", "decreto_estructura", { value: c.decreto_estructura, style: "min-width:300px" })),
    h("div", { class: "row" }, campo("Firmante (MAE)", "firmante_nombre", { value: c.firmante_nombre }), campo("Cargo del firmante", "firmante_cargo", { value: c.firmante_cargo })),
    h("label", {}, "Líneas del membrete bajo el nombre (una por línea)", h("textarea", { name: "encabezado", style: "min-height:90px" }, c.encabezado)),
    campo("Lema (pie)", "lema", { value: c.lema }), h("label", {}, "Pie: dirección y contactos (una por línea)", h("textarea", { name: "pie", style: "min-height:70px" }, c.pie)),
    puede() ? h("button", { type: "submit", style: "margin-top:10px" }, "Guardar membrete") : null);
  f.elements.encabezado.value = c.encabezado; f.elements.pie.value = c.pie;
  const logo = h("div", { class: "card" }, h("b", {}, "Escudo / logotipo del municipio (PNG o JPG, máx. 3 MB)"), logoBox, puede() ? h("div", { class: "row" }, fl, h("button", { onclick: async () => {
    if (!fl.files[0]) return toast("Seleccione una imagen", "err"); const fd = new FormData(); fd.append("archivo", fl.files[0]);
    if (await accion(() => api("/api/memo-config/logo", { method: "POST", form: fd }), "Logotipo guardado")) refrescar(); } }, "Subir logotipo")) : null);
  const plantillas = pls.map((p) => {
    const ref = h("input", { value: p.referencia, style: "width:100%" }), tx = h("textarea", { style: "min-height:220px;font:12.5px/1.45 Consolas,monospace" }); tx.value = p.cuerpo;
    return h("div", { class: "card" }, h("b", {}, "Plantilla: " + p.nombre), h("p", { class: "muted" }, "Variables: {entidad} {cargo} {cargo_mayus} {destinatario} {fecha} {fecha_efectiva} {fecha_renuncia} {gestion} {decreto_estructura} {mae_nombre} {mae_cargo} {plazo_entrega_texto} {plazo_dj_dias} {copias_dj_texto}"),
      h("label", {}, "Referencia", ref), h("label", {}, "Redacción", tx), puede() ? h("div", { class: "row", style: "margin-top:8px" },
        h("button", { onclick: async () => { if (await accion(() => api("/api/memo-plantillas/" + p.tipo, { method: "PUT", json: { referencia: ref.value, cuerpo: tx.value } }), "Plantilla guardada")) refrescar(); } }, "Guardar plantilla"),
        h("button", { class: "sec", onclick: async () => { if (confirm("¿Restaurar la redacción original?") && await accion(() => api(`/api/memo-plantillas/${p.tipo}/restaurar`, { method: "POST" }), "Restaurada")) refrescar(); } }, "Restaurar original")) : null);
  });
  return h("div", {}, f, logo, plantillas);
}

/* append/replaceChildren ignoran null/false (evita escribir "null" en pantalla) */
for (const fn of ["append", "replaceChildren"]) {
  const orig = Element.prototype[fn];
  Element.prototype[fn] = function (...xs) { return orig.apply(this, xs.flat(Infinity).filter((x) => x != null && x !== false)); };
}
/* ================= Contratos y adendas (personal eventual y consultores en línea) ================= */
const MOD_CT = { EVENTUAL: "Eventual", CONSULTOR_LINEA: "Consultor en línea" };
const EST_DOC = { BORRADOR: ["Borrador", "av"], EMITIDO: ["Emitido", "ok"], ANULADO: ["Anulado", "mal"] };
const tagDoc = (e) => h("span", { class: "tag " + (EST_DOC[e]?.[1] || "") }, EST_DOC[e]?.[0] || e);
const TAG_VIG = { VIGENTE: ["Vigente", "ok"], POR_VENCER: ["Por vencer", "av"], VENCIDO: ["Vencido", "mal"] };
const selOpts = (opts, val) => opts.map(([v, t]) => h("option", { value: v, selected: String(val ?? "") === String(v) }, t));

V.contratos = async () => {
  S.ctTab = S.ctTab || "lista";
  const tabs = h("div", { class: "row", style: "margin-bottom:12px" }, [["lista", "Contratos y adendas"], ["venc", "Vencimientos"], ["modelos", "Modelos (.docx)"], ["config", "Códigos y alertas"]].map(([k, t]) =>
    h("button", { class: S.ctTab === k ? "" : "sec", onclick: () => { S.ctTab = k; refrescar(); } }, t)));
  const cuerpo = S.ctTab === "venc" ? await ctVenc() : S.ctTab === "modelos" ? await ctModelos() : S.ctTab === "config" ? await ctConfig() : await ctLista();
  return h("div", {}, h("h2", {}, "Administración de personal a contrato"), tabs, cuerpo);
};

async function ctLista() {
  const f = S.ctFiltro || (S.ctFiltro = { gestion: "", modalidad: "", estado: "", tipo: "", q: "" });
  const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString();
  const lista = await api("/api/contratos-doc" + (qs ? "?" + qs : ""));
  const sel = (k, opts) => h("select", { onchange: (e) => { f[k] = e.target.value; refrescar(); } }, selOpts(opts, f[k]));
  return h("div", {}, h("div", { class: "card row" },
    puede() ? h("button", { onclick: () => formContrato(null) }, "Nuevo contrato") : null,
    h("label", {}, "Gestión", h("input", { type: "number", value: f.gestion, style: "width:90px", onchange: (e) => { f.gestion = e.target.value; refrescar(); } })),
    h("label", {}, "Modalidad", sel("modalidad", [["", "Todas"], ...Object.entries(MOD_CT)])), h("label", {}, "Tipo", sel("tipo", [["", "Todos"], ["PRINCIPAL", "Contratos"], ["ADENDA", "Adendas"]])),
    h("label", {}, "Estado", sel("estado", [["", "Todos"], ["BORRADOR", "Borrador"], ["EMITIDO", "Emitido"], ["ANULADO", "Anulado"]])),
    h("label", {}, "Buscar (código, nombre, C.I.)", h("input", { value: f.q, onchange: (e) => { f.q = e.target.value; refrescar(); } })),
    h("button", { class: "sec", onclick: () => verPdf("/api/contratos-doc/reporte-resumen.pdf?" + new URLSearchParams(Object.entries({ gestion: f.gestion, modalidad: f.modalidad, estado: f.estado }).filter(([, v]) => v))) },
      "Reporte resumen PDF (revisión jurídica)")),
    tabla([{ t: "Código", f: (c) => (c.tipo === "ADENDA" ? "↳ " : "") + (c.codigo || "(borrador)") }, { t: "Documento", f: (c) => (c.tipo === "ADENDA" ? "Adenda N° " + (c.nro_adenda || "—") : "Contrato") },
      { t: "Servidor", f: (c) => c.empleado + " · " + c.ci }, { t: "Modalidad", f: (c) => MOD_CT[c.modalidad] }, { t: "Cargo / servicio", f: (c) => c.cargo },
      { t: "Mensual Bs", n: 1, f: (c) => money(c.monto) }, { t: "Inicio", f: (c) => fdate(c.fecha_inicio) }, { t: "Plazo", f: (c) => c.plazo_texto }, { t: "Fin", f: (c) => fdate(c.fecha_fin) },
      { t: "Estado", f: (c) => tagDoc(c.estado) }, { t: "", f: (c) => h("button", { class: "sec", onclick: () => formContrato(c.id) }, "Abrir") }], lista,
      { cls: (c) => (c.estado === "ANULADO" ? "anulado" : "") }));
}

async function ctVenc() {
  const lista = await api("/api/contratos-doc/vencimientos");
  return h("div", {}, h("p", { class: "muted" }, "Contratos emitidos con su fecha de fin vigente (incluye adendas). Desde aquí puede preparar la adenda de ampliación de plazo."),
    tabla([{ t: "Código", f: (v) => v.codigo }, { t: "Servidor", f: (v) => v.empleado + " · " + v.ci }, { t: "Modalidad", f: (v) => MOD_CT[v.modalidad] }, { t: "Cargo", f: (v) => v.cargo },
      { t: "Adendas", n: 1, f: (v) => v.adendas }, { t: "Fin vigente", f: (v) => fdate(v.fin) }, { t: "Días", n: 1, f: (v) => v.dias },
      { t: "Estado", f: (v) => h("span", { class: "tag " + TAG_VIG[v.estado][1] }, TAG_VIG[v.estado][0]) },
      { t: "", f: (v) => puede() ? h("button", { onclick: () => formContrato(null, { principal_id: v.principal_id }) }, "Crear adenda") : null }], lista));
}

async function formContrato(id, o = {}) {
  const [emps, unidades, modelos] = await Promise.all([api("/api/empleados"), api("/api/unidades"), api("/api/contrato-modelos")]);
  const c = id ? await api("/api/contratos-doc/" + id) : null;
  const principal = o.principal_id ? await api("/api/contratos-doc/" + o.principal_id) : c?.tipo === "ADENDA" ? await api("/api/contratos-doc/" + c.principal_id) : null;
  const esAd = !!principal;
  const ro = !!c && c.estado !== "BORRADOR";
  const hoy = new Date().toISOString().slice(0, 10);
  const v = c || (esAd ? { tipo: "ADENDA", empleado: principal.empleado, modalidad: principal.modalidad, cargo: principal.cargo, unidad: principal.unidad, partida: principal.partida, monto: principal.monto,
    fecha_inicio: "", plazo_valor: 3, plazo_unidad: "MESES", fecha_suscripcion: hoy, objeto: "Ampliación de plazo del contrato por necesidad institucional.", modelo_id: "" }
    : { tipo: "PRINCIPAL", empleado_id: "", modalidad: "EVENTUAL", cargo: "", unidad: "", partida: "", monto: "", fecha_inicio: "", plazo_valor: 3, plazo_unidad: "MESES", fecha_suscripcion: hoy, objeto: "", modelo_id: "" });
  const dis = ro ? { disabled: true } : {};
  const prev = h("div", { class: "card" });
  const avisos = h("div", {});
  const f = h("form", { onsubmit: (e) => e.preventDefault() });
  const nuevoBox = h("div", { class: "card", style: "display:none" });
  const empSel = h("select", { name: "empleado_id", ...dis, onchange: () => { nuevoBox.style.display = empSel.value === "__nuevo" ? "" : "none"; if (empSel.value && empSel.value !== "__nuevo") { const e = emps.find((x) => x.id === +empSel.value); if (e && !f.elements.cargo.value) f.elements.cargo.value = e.cargo || ""; } } },
    h("option", { value: "" }, "— Seleccione al servidor —"), h("option", { value: "__nuevo" }, "➕ Registrar nuevo servidor (datos básicos)"),
    emps.map((e) => h("option", { value: e.id, selected: v.empleado_id === e.id }, e.apellidos + " " + e.nombres + " · " + e.ci)));
  nuevoBox.append(h("b", {}, "Datos básicos del nuevo servidor"),
    h("div", { class: "row" }, campo("C.I.", "n_ci"), campo("Compl.", "n_complemento", { maxlength: 5, style: "width:70px" }), campo("Exp.", "n_expedido", { maxlength: 4, style: "width:70px" }),
      campo("Nombres", "n_nombres"), campo("Apellidos", "n_apellidos")),
    h("div", { class: "row" }, campo("Domicilio", "n_domicilio", { style: "min-width:320px" }), campo("Profesión", "n_profesion"), campo("Estado civil", "n_estado_civil", { opts: [["", "—"], ["Soltero(a)", "Soltero(a)"], ["Casado(a)", "Casado(a)"], ["Divorciado(a)", "Divorciado(a)"], ["Viudo(a)", "Viudo(a)"], ["Unión libre", "Unión libre"]] })),
    h("div", { class: "row" }, campo("Teléfono", "n_telefono"), campo("Correo", "n_correo", { type: "email" }), campo("Nacionalidad", "n_nacionalidad", { value: "Boliviana" })));
  const plazoVal = h("input", { name: "plazo_valor", type: "number", min: 1, max: 600, value: v.plazo_valor, style: "width:80px", ...dis, oninput: () => calc("plazo") });
  const plazoUni = h("select", { name: "plazo_unidad", ...dis, onchange: () => calc("plazo") }, selOpts([["MESES", "meses"], ["DIAS", "días"]], v.plazo_unidad));
  const ini = h("input", { name: "fecha_inicio", type: "date", value: v.fecha_inicio || "", ...dis, onchange: () => calc("plazo") });
  const fin = h("input", { name: "fecha_fin", type: "date", value: v.fecha_fin || "", ...dis, onchange: () => calc("fin") });
  let tk = 0;
  const calc = async (modo) => {
    const inicio = ini.value || (esAd ? (principal.fin_vigente ? new Date(new Date(principal.fin_vigente).getTime() + 86400000).toISOString().slice(0, 10) : "") : "");
    if (!inicio) { prev.replaceChildren(h("span", { class: "muted" }, "Indique la fecha de inicio para calcular el fin del contrato.")); return; }
    const body = modo === "fin" && fin.value ? { fecha_inicio: inicio, fecha_fin: fin.value } : { fecha_inicio: inicio, plazo_valor: +plazoVal.value || null, plazo_unidad: plazoUni.value };
    const my = ++tk;
    try {
      const r = await api("/api/contratos-doc/calcular-fin", { method: "POST", json: body });
      if (my !== tk) return;
      if (modo === "fin") { plazoVal.value = r.plazo_valor; plazoUni.value = r.plazo_unidad; }
      fin.value = r.fecha_fin;
      prev.replaceChildren(h("div", { class: "row" }, h("div", {}, "Fecha de fin calculada: ", h("b", {}, fdate(r.fecha_fin))), h("div", {}, "Plazo: ", h("b", {}, r.plazo_texto)), h("div", {}, "Días calendario: ", h("b", {}, r.dias))),
        r.excede_gestion ? h("div", { class: "banner" }, "El plazo termina en otra gestión fiscal: verifique la disponibilidad presupuestaria (la configuración puede bloquear la emisión).") : null);
    } catch (e) { if (my === tk) prev.replaceChildren(h("span", { class: "tag mal" }, e.message)); }
  };
  const campos = (await api("/api/contratos-doc/campos")).filter((x) => x.ambito === "AMBOS" || x.ambito === (esAd ? "ADENDA" : "PRINCIPAL"));
  const dv = c?.datos || {};
  const procBox = h("details", { class: "card", open: !!Object.values(dv).some((x) => x) },
    h("summary", {}, h("b", {}, "Datos del proceso de contratación"), " (opcional; completan el modelo del contrato — lo que quede vacío se marca «[COMPLETAR]» en el Word)"),
    h("div", { class: "row" }, campos.map((x) => h("label", { style: "min-width:" + (x.multilinea ? "100%" : "260px") }, x.etiqueta,
      x.multilinea ? h("textarea", { name: "dp_" + x.clave.toLowerCase(), style: "min-height:70px", placeholder: x.defecto || "", ...dis }, dv[x.clave.toLowerCase()] || "")
        : h("input", { name: "dp_" + x.clave.toLowerCase(), value: dv[x.clave.toLowerCase()] || "", placeholder: x.defecto || "", ...dis })))));
  const modeloSel = h("select", { name: "modelo_id", ...dis }, h("option", { value: "" }, "(Automático según modalidad y tipo)"),
    modelos.filter((m) => m.activo && m.tipo === (esAd ? "ADENDA" : "PRINCIPAL")).map((m) => h("option", { value: m.id, selected: v.modelo_id === m.id }, m.nombre + " · v" + m.version)));
  const nn = (...xs) => xs.filter((x) => x != null && x !== false);
  f.append(...nn(
    c ? h("p", {}, tagDoc(c.estado), " ", h("b", {}, c.codigo || "Borrador · código previsto " + c.codigo_previsto), " ", c.estado === "ANULADO" ? "· Motivo: " + c.motivo_anulacion : "") : null,
    esAd ? h("div", { class: "card" }, h("b", {}, "Adenda de ampliación de plazo al contrato "), principal.codigo, h("br"), principal.empleado + " · " + principal.cargo + " · vigente hasta ", h("b", {}, fdate(principal.fin_vigente))) : null,
    esAd ? null : h("div", { class: "row" }, h("label", { style: "min-width:340px" }, "Servidor", empSel), campo("Modalidad", "modalidad", { opts: Object.entries(MOD_CT), value: v.modalidad, ...(ro ? {} : {}) })),
    esAd ? null : nuevoBox,
    esAd ? null : h("div", { class: "row" }, h("label", { style: "min-width:260px" }, "Cargo o servicio contratado", h("input", { name: "cargo", value: v.cargo, ...dis })),
      h("label", {}, "Unidad", h("input", { name: "unidad", list: "uns2", value: v.unidad || "", ...dis }), h("datalist", { id: "uns2" }, unidades.map((u) => h("option", { value: u.nombre })))),
      campo("Partida", "partida", { value: v.partida, style: "width:90px", ph: "auto" }), campo("Haber / honorario mensual Bs", "monto", { type: "number", step: "0.01", min: 0.01, value: v.monto })),
    h("div", { class: "row" }, h("label", {}, esAd ? "Inicio de la ampliación (vacío = día siguiente)" : "Fecha de inicio", ini), h("label", {}, "Plazo", h("div", { class: "row", style: "gap:4px" }, plazoVal, plazoUni)),
      h("label", {}, "Fecha de fin (calculada; puede editarla)", fin), campo("Fecha de suscripción", "fecha_suscripcion", { type: "date", value: v.fecha_suscripcion })),
    prev,
    h("label", {}, "Objeto del " + (esAd ? "de la adenda" : "contrato"), h("textarea", { name: "objeto", style: "min-height:90px", ...dis }, v.objeto || "")),
    procBox,
    h("label", {}, "Modelo de documento", modeloSel),
    avisos,
    c && !esAd && c.adendas?.length ? h("div", {}, h("h3", {}, "Adendas"), tabla([{ t: "Código", f: (a) => a.codigo || "(borrador)" }, { t: "Inicio", f: (a) => fdate(a.fecha_inicio) }, { t: "Plazo", f: (a) => a.plazo_texto },
      { t: "Fin", f: (a) => fdate(a.fecha_fin) }, { t: "Estado", f: (a) => tagDoc(a.estado) }, { t: "", f: (a) => h("button", { type: "button", class: "sec", onclick: () => { dlg.close(); formContrato(a.id); } }, "Abrir") }], c.adendas),
      h("p", { class: "muted" }, "Fin vigente (con adendas): ", h("b", {}, fdate(c.fin_vigente)))) : null,
    h("div", { class: "row", style: "margin-top:12px" },
      puede() && !ro ? h("button", { type: "button", onclick: () => guardar(false) }, "Guardar borrador") : null,
      puede() && !ro ? h("button", { type: "button", onclick: () => guardar(true) }, "Guardar y emitir (asigna código)") : null,
      c ? h("button", { type: "button", class: "sec", onclick: () => descargar(`/api/contratos-doc/${c.id}/docx`, "documento.docx") }, "Descargar Word (.docx)") : null,
      puede() && c?.estado === "EMITIDO" && !esAd ? h("button", { type: "button", class: "sec", onclick: () => { dlg.close(); formContrato(null, { principal_id: c.id }); } }, "Crear adenda") : null,
      puede() && c?.estado === "BORRADOR" ? h("button", { type: "button", class: "mal", onclick: async () => { if (confirm("¿Eliminar el borrador?") && await accion(() => api("/api/contratos-doc/" + c.id, { method: "DELETE" }), "Borrador eliminado")) { dlg.close(); refrescar(); } } }, "Eliminar borrador") : null,
      puede() && c?.estado === "EMITIDO" ? h("button", { type: "button", class: "mal", onclick: async () => { const m = prompt("Motivo de la anulación (queda en la bitácora; el código no se reutiliza):"); if (m && await accion(() => api(`/api/contratos-doc/${c.id}/anular`, { method: "POST", json: { motivo: m } }), "Documento anulado")) { dlg.close(); refrescar(); } } }, "Anular") : null,
      h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cerrar"))));
  const guardar = async (emitir) => {
    const d = leer(f);
    const body = { tipo: esAd ? "ADENDA" : "PRINCIPAL", objeto: d.objeto, fecha_suscripcion: d.fecha_suscripcion || null, modelo_id: d.modelo_id ? +d.modelo_id : null, plazo_valor: +d.plazo_valor || null, plazo_unidad: d.plazo_unidad,
      fecha_inicio: d.fecha_inicio || null, datos: Object.fromEntries(campos.map((x) => [x.clave.toLowerCase(), d["dp_" + x.clave.toLowerCase()] || ""])) };
    if (esAd) { if (!c) body.principal_id = principal.id; }
    else {
      Object.assign(body, { modalidad: d.modalidad, cargo: d.cargo, unidad: d.unidad, partida: d.partida || null, monto: d.monto });
      if (d.empleado_id === "__nuevo") body.empleado_nuevo = { ci: d.n_ci, complemento: d.n_complemento, expedido: d.n_expedido, nombres: d.n_nombres, apellidos: d.n_apellidos, cargo: d.cargo, domicilio: d.n_domicilio,
        profesion: d.n_profesion, telefono: d.n_telefono, correo: d.n_correo, nacionalidad: d.n_nacionalidad, estado_civil: d.n_estado_civil };
      else if (d.empleado_id) body.empleado_id = +d.empleado_id;
    }
    const r = await accion(async () => {
      const g = c ? await api("/api/contratos-doc/" + c.id, { method: "PUT", json: body }) : await api("/api/contratos-doc", { method: "POST", json: body });
      return emitir ? api(`/api/contratos-doc/${g.id}/emitir`, { method: "POST" }) : g;
    }, emitir ? "Documento emitido" : "Borrador guardado");
    if (!r) return;
    if (r.advertencias?.length) toast("Advertencias: " + r.advertencias.join(" | "), "err");
    dlg.close(); refrescar();
  };
  const dlg = dialogo(c ? (esAd ? "Adenda" : "Contrato") : esAd ? "Nueva adenda" : "Nuevo contrato", f);
  dlg.classList.add("ancho");
  if (c?.advertencias?.length) avisos.append(h("div", { class: "banner" }, h("b", {}, "Advertencias: "), c.advertencias.join(" · ")));
  if (ini.value || esAd) calc("plazo"); else prev.replaceChildren(h("span", { class: "muted" }, "Indique la fecha de inicio para calcular el fin del contrato."));
}

async function ctModelos() {
  const [lista, vars] = await Promise.all([api("/api/contrato-modelos"), api("/api/contratos-doc/variables")]);
  const file = h("input", { type: "file", accept: ".docx" });
  const out = h("div", { class: "muted", style: "white-space:pre-wrap" });
  const campos = h("form", { class: "row", onsubmit: (e) => e.preventDefault() }, campo("Nombre del modelo", "nombre", { style: "min-width:260px" }),
    campo("Tipo", "tipo", { opts: [["PRINCIPAL", "Contrato principal"], ["ADENDA", "Adenda"]] }), campo("Modalidad", "modalidad", { opts: [["TODAS", "Todas"], ...Object.entries(MOD_CT)] }),
    campo("Adenda", "adenda_nro", { opts: [["0", "Cualquiera"], ["1", "N° 1"], ["2", "N° 2 y siguientes"]] }), campo("Descripción", "descripcion", { style: "min-width:220px" }));
  const verificar = async () => {
    if (!file.files[0]) return toast("Seleccione el archivo .docx", "err");
    const fd = new FormData(); fd.append("archivo", file.files[0]);
    const r = await accion(() => api("/api/contrato-modelos/verificar", { method: "POST", form: fd }));
    if (r) out.textContent = `Marcadores encontrados: ${r.total}. Reconocidos: ${r.reconocidos.length}.` + (r.desconocidos.length ? `\nNO reconocidos (saldrán como [COMPLETAR: …]): ${r.desconocidos.join(", ")}` : "\nTodos los marcadores son reconocidos.");
  };
  const subir = async () => {
    if (!file.files[0]) return toast("Seleccione el archivo .docx", "err");
    const d = leer(campos); const fd = new FormData();
    for (const k of ["nombre", "tipo", "modalidad", "adenda_nro", "descripcion"]) fd.append(k, d[k] ?? "");
    fd.append("archivo", file.files[0]);
    const r = await accion(() => api("/api/contrato-modelos", { method: "POST", form: fd }), "Modelo cargado");
    if (r) { if (r.desconocidos?.length) toast("Marcadores no reconocidos: " + r.desconocidos.join(", "), "err"); refrescar(); }
  };
  const reemplazar = (m) => { const i = h("input", { type: "file", accept: ".docx", onchange: async () => {
    const fd = new FormData(); fd.append("archivo", i.files[0]);
    if (await accion(() => api(`/api/contrato-modelos/${m.id}/reemplazar`, { method: "POST", form: fd }), "Nueva versión cargada")) refrescar(); } }); i.click(); };
  return h("div", {}, h("div", { class: "banner" }, "Los modelos base son de EJEMPLO y deben ser revisados y aprobados por la Unidad Jurídica. Para usar su propio modelo: en Word escriba marcadores como {{NOMBRE_COMPLETO}} y cárguelo aquí."),
    puede() ? h("div", { class: "card" }, h("b", {}, "Cargar un modelo de contrato o adenda (.docx)"), campos, h("div", { class: "row", style: "margin-top:8px" }, h("label", {}, "Archivo Word", file),
      h("button", { class: "sec", onclick: verificar }, "Verificar marcadores"), h("button", { onclick: subir }, "Guardar modelo")), out) : null,
    tabla([{ t: "Modelo", f: (m) => m.nombre }, { t: "Tipo", f: (m) => (m.tipo === "PRINCIPAL" ? "Contrato" : "Adenda" + (m.adenda_nro ? " N° " + (m.adenda_nro === 2 ? "2+" : m.adenda_nro) : "")) },
      { t: "Modalidad", f: (m) => MOD_CT[m.modalidad] || "Todas" }, { t: "Versión", n: 1, f: (m) => m.version }, { t: "Usos", n: 1, f: (m) => m.usados },
      { t: "Origen", f: (m) => (m.es_base ? "Base (ejemplo)" : "Propio") }, { t: "Estado", f: (m) => h("span", { class: "tag " + (m.activo ? "ok" : "") }, m.activo ? "Activo" : "Inactivo") },
      { t: "", f: (m) => h("div", { class: "row" }, h("button", { class: "sec", onclick: () => descargar(`/api/contrato-modelos/${m.id}/descargar`, m.nombre_archivo) }, "Descargar"),
        puede() ? [h("button", { class: "sec", onclick: () => reemplazar(m) }, "Reemplazar"),
          h("button", { class: "sec", onclick: async () => { if (await accion(() => api("/api/contrato-modelos/" + m.id, { method: "PUT", json: { nombre: m.nombre, modalidad: m.modalidad, adenda_nro: m.adenda_nro, descripcion: m.descripcion, activo: !m.activo } }))) refrescar(); } }, m.activo ? "Desactivar" : "Activar"),
          h("button", { class: "mal", onclick: async () => { if (confirm("¿Eliminar el modelo?") && await accion(() => api("/api/contrato-modelos/" + m.id, { method: "DELETE" }), "Modelo eliminado")) refrescar(); } }, "Eliminar")] : null) }], lista),
    h("details", { class: "card" }, h("summary", {}, "Marcadores disponibles para sus modelos Word (" + vars.length + ")"),
      tabla([{ t: "Marcador", f: (x) => "{{" + x.nombre + "}}" }, { t: "Se reemplaza por", f: (x) => x.descripcion }], vars)));
}

async function ctConfig() {
  const c = await api("/api/contrato-config");
  const f = h("form", { class: "card", onsubmit: async (e) => { e.preventDefault(); const d = leer(f);
    if (await accion(() => api("/api/contrato-config", { method: "PUT", json: { prefijo_principal: d.prefijo_principal, prefijo_adenda: d.prefijo_adenda, dias_alerta: d.dias_alerta, bloquear_exceso_gestion: d.bloquear_exceso_gestion,
      entidad_nit: d.entidad_nit || "", rep_nombre: d.rep_nombre || "", rep_cargo: d.rep_cargo || "", rep_facultad: d.rep_facultad || "", rpa_designacion: d.rpa_designacion || "" } }), "Guardado")) refrescar(); } },
    h("p", { class: "muted" }, "Los códigos se asignan al emitir: CT-EV-001/2026 (eventuales), CT-CIL-001/2026 (consultores en línea) y CT-EV-001/2026-AD01 (adendas). La numeración es por gestión y no se reutiliza."),
    h("div", { class: "row" }, campo("Prefijo de contratos", "prefijo_principal", { value: c.prefijo_principal, maxlength: 10 }), campo("Prefijo de adendas", "prefijo_adenda", { value: c.prefijo_adenda, maxlength: 10 }),
      campo("Alertar vencimientos (días antes)", "dias_alerta", { type: "number", min: 1, max: 365, value: c.dias_alerta }),
      campo("Bloquear emisión si el plazo excede la gestión fiscal", "bloquear_exceso_gestion", { type: "checkbox", value: c.bloquear_exceso_gestion })),
    h("h3", {}, "Datos de la entidad para los contratos"),
    h("p", { class: "muted" }, "Se insertan en los modelos de contrato y contrato modificatorio (NIT, representante legal y su facultad, designación del RPA)."),
    h("div", { class: "row" }, campo("NIT de la entidad", "entidad_nit", { value: c.entidad_nit || "" }), campo("Representante legal (nombre)", "rep_nombre", { value: c.rep_nombre || "", style: "min-width:260px" }),
      campo("Cargo del representante", "rep_cargo", { value: c.rep_cargo || "", style: "min-width:260px" })),
    h("label", {}, "Facultad del representante (Resolución, Ley o Decreto que lo faculta a suscribir)", h("textarea", { name: "rep_facultad", style: "min-height:60px" }, c.rep_facultad || "")),
    h("label", {}, "Designación del Responsable del Proceso de Contratación (RPA)", h("textarea", { name: "rpa_designacion", style: "min-height:60px" }, c.rpa_designacion || "")),
    puede() ? h("button", { type: "submit", style: "margin-top:10px" }, "Guardar") : null);
  return f;
}

/* ================= Archivo de documentación del personal ================= */
const EST_ARCH = { ENTREGADO: ["Entregado", "ok"], FALTANTE: ["Faltante", "mal"], VENCIDO: ["Vencido", "mal"], POR_VENCER: ["Por vencer", "av"], NO_APLICA: ["No aplica", ""] };
const tagArch = (e) => h("span", { class: "tag " + (EST_ARCH[e]?.[1] || "") }, EST_ARCH[e]?.[0] || e);
const barra = (p) => h("div", { class: "bar", title: p + "%" }, h("i", { style: `width:${Math.max(0, Math.min(100, p))}%` }), h("span", {}, p + "%"));

V.archivo = async () => {
  S.arTab = S.arTab || "personal";
  const tabs = h("div", { class: "row", style: "margin-bottom:12px" }, [["personal", "Personal y documentos"], ["req", "Documentos requeridos"]].map(([k, t]) =>
    h("button", { class: S.arTab === k ? "" : "sec", onclick: () => { S.arTab = k; refrescar(); } }, t)));
  return h("div", {}, h("h2", {}, "Archivo de documentación del personal"), tabs, S.arTab === "req" ? await arRequisitos() : await arPersonal());
};

async function arPersonal() {
  const f = S.arFiltro || (S.arFiltro = { q: "", categoria: "", estado: "" });
  const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString();
  const lista = await api("/api/archivo/personal" + (qs ? "?" + qs : ""));
  const sel = (k, opts) => h("select", { onchange: (e) => { f[k] = e.target.value; refrescar(); } }, selOpts(opts, f[k]));
  const cite = h("input", { placeholder: "N° de informe (opcional)", style: "width:170px" });
  const tot = lista.length, comp = lista.filter((x) => x.completo).length;
  return h("div", {}, h("div", { class: "kpis" }, [["Personal", tot], ["Con archivo completo", comp], ["Con faltantes", tot - comp], ["Documentos faltantes", lista.reduce((s, x) => s + x.faltantes, 0)],
    ["Vencidos", lista.reduce((s, x) => s + x.vencidos, 0)]].map(([t, v]) => h("div", { class: "kpi" }, t, h("b", {}, v)))),
    h("div", { class: "card row", style: "margin-top:12px" },
      puede() ? h("button", { onclick: () => formEmpleado(null) }, "Registrar personal") : null,
      h("label", {}, "Buscar", h("input", { value: f.q, onchange: (e) => { f.q = e.target.value; refrescar(); } })),
      h("label", {}, "Categoría", sel("categoria", [["", "Todas"], ["ITEM", "Permanente / Ítem"], ["EVENTUAL", "Eventual"], ["CONSULTOR", "Consultor en línea"]])),
      h("label", {}, "Archivo", sel("estado", [["", "Todos"], ["COMPLETO", "Completo"], ["INCOMPLETO", "Con faltantes"]])),
      cite, h("button", { class: "sec", onclick: () => descargar("/api/archivo/informe.docx?cite=" + encodeURIComponent(cite.value), "informe.docx") }, "Informe del estado del archivo (Word)"),
      h("button", { class: "sec", onclick: () => descargar("/api/archivo/matriz.xlsx", "matriz.xlsx") }, "Matriz (Excel)")),
    tabla([{ t: "Servidor", f: (p) => p.nombre }, { t: "C.I.", f: (p) => p.ci }, { t: "Cargo", f: (p) => p.cargo }, { t: "Categoría", f: (p) => p.categoria_nombre + (p.con_contrato ? "" : " (sin contrato)") },
      { t: "Avance", f: (p) => barra(p.porcentaje) }, { t: "Entregados", n: 1, f: (p) => p.entregados + "/" + p.total }, { t: "Faltan", n: 1, f: (p) => p.faltantes }, { t: "Vencidos", n: 1, f: (p) => p.vencidos },
      { t: "", f: (p) => h("button", { class: "sec", onclick: () => fichaArchivo(p.empleado_id) }, "Abrir archivo") }], lista));
}

async function fichaArchivo(eid) {
  const [f, emp] = await Promise.all([api("/api/archivo/personal/" + eid), api("/api/empleados/" + eid)]);
  const r = f.resumen;
  const cuerpo = h("div", {});
  const recargar = () => { dlg.close(); fichaArchivo(eid); };
  const marcar = async (d, body) => { if (await accion(() => api(`/api/archivo/personal/${eid}/docs/${d.requisito_id}`, { method: "PUT", json: body }), "Registrado")) recargar(); };
  const subir = (d) => {
    const fi = h("input", { type: "file", accept: ".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg", required: true });
    const frm = h("form", { onsubmit: async (ev) => { ev.preventDefault(); const x = leer(frm); const fd = new FormData(); fd.append("archivo", fi.files[0]);
      fd.append("folio", x.folio || ""); fd.append("fecha_entrega", x.fecha_entrega || ""); fd.append("vence", x.vence || "");
      if (await accion(() => api(`/api/archivo/personal/${eid}/docs/${d.requisito_id}/archivo`, { method: "POST", form: fd }), "Archivo cargado")) { sub.close(); recargar(); } } },
      h("p", { class: "muted" }, "PDF, PNG o JPG de hasta 10 MB."), h("label", {}, "Archivo", fi),
      h("div", { class: "row" }, campo("Fecha de entrega", "fecha_entrega", { type: "date", value: d.fecha_entrega || new Date().toISOString().slice(0, 10) }), campo("Folio", "folio", { value: d.folio, style: "width:90px" }),
        d.requiere_vencimiento ? campo("Vence el", "vence", { type: "date", value: d.vence || "" }) : null),
      h("div", { class: "row", style: "margin-top:10px" }, h("button", { type: "submit" }, "Cargar"), h("button", { type: "button", class: "sec", onclick: () => sub.close() }, "Cancelar")));
    const sub = dialogo("Cargar: " + d.nombre, frm);
  };
  const ver = async (d) => { const rs = await accion(() => api(`/api/archivo/personal/${eid}/docs/${d.requisito_id}/archivo`, { blob: true })); if (rs) window.open(URL.createObjectURL(await rs.blob()), "_blank"); };
  cuerpo.append(
    h("div", { class: "kpis" }, [["Categoría", f.categoria_nombre], ["Avance", r.porcentaje + "%"], ["Entregados", r.entregados + "/" + r.total], ["Faltantes", r.faltantes], ["Vencidos", r.vencidos], ["Por vencer", r.por_vencer]]
      .map(([t, v]) => h("div", { class: "kpi" }, t, h("b", { style: "font-size:17px" }, v)))),
    f.con_contrato ? null : h("div", { class: "banner" }, "El servidor no tiene contrato registrado: se aplica la lista de personal de ítem. Registre su contrato para ajustar la lista."),
    h("div", { style: "margin-top:10px" }, tabla([{ t: "Documento", f: (d) => [d.nombre, d.obligatorio ? "" : h("span", { class: "muted" }, " (opcional)"),
        d.en_sistema?.length ? h("div", { class: "muted" }, "En el sistema: " + d.en_sistema.join(", ")) : null] },
      { t: "Estado", f: (d) => tagArch(d.estado) }, { t: "Entrega", f: (d) => fdate(d.fecha_entrega) }, { t: "Folio", f: (d) => d.folio }, { t: "Vence", f: (d) => fdate(d.vence) },
      { t: "Archivo", f: (d) => (d.tiene_archivo ? h("a", { style: "cursor:pointer;color:var(--azul)", onclick: () => ver(d) }, d.nombre_archivo) : h("span", { class: "muted" }, "—")) },
      { t: "", f: (d) => !puede() ? null : h("div", { class: "row", style: "gap:4px" }, h("button", { class: "sec", onclick: () => subir(d) }, d.tiene_archivo ? "Cambiar" : "Cargar PDF/foto"),
        d.estado === "FALTANTE" || d.estado === "VENCIDO" ? h("button", { class: "sec", title: "Registrar entrega física sin escanear", onclick: () => marcar(d, { estado: "ENTREGADO" }) }, "Entregó (físico)") : null,
        d.estado !== "NO_APLICA" ? h("button", { class: "sec", onclick: () => { const m = prompt("Motivo por el que no aplica:"); if (m) marcar(d, { estado: "NO_APLICA", observacion: m }); } }, "No aplica") : null,
        d.estado !== "FALTANTE" ? h("button", { class: "sec", onclick: () => { if (confirm("¿Volver a marcar como faltante? (se pierde el registro de entrega)")) marcar(d, { estado: "FALTANTE" }); } }, "Faltante") : null,
        d.tiene_archivo ? h("button", { class: "mal", onclick: async () => { if (confirm("¿Quitar el archivo escaneado?") && await accion(() => api(`/api/archivo/personal/${eid}/docs/${d.requisito_id}/archivo`, { method: "DELETE" }), "Archivo quitado")) recargar(); } }, "Quitar archivo") : null) }], f.documentos)),
    h("div", { class: "row", style: "margin-top:12px" }, h("button", { onclick: () => verPdf(`/api/archivo/personal/${eid}/reporte.pdf`) }, "Reporte PDF"),
      h("button", { class: "sec", onclick: () => descargar(`/api/archivo/personal/${eid}/reporte.docx`, "reporte.docx") }, "Reporte Word"),
      puede() ? h("button", { class: "sec", onclick: () => { dlg.close(); formEmpleado(eid); } }, "Datos básicos del servidor") : null,
      h("button", { class: "sec", onclick: () => dlg.close() }, "Cerrar")));
  const dlg = dialogo("Archivo de " + emp.apellidos + " " + emp.nombres + " · C.I. " + emp.ci, cuerpo);
  dlg.classList.add("ancho");
  dlg.addEventListener("close", () => refrescar());
}

async function arRequisitos() {
  const lista = await api("/api/archivo/requisitos");
  const ed = (r) => {
    const x = r || { nombre: "", descripcion: "", aplica_item: true, aplica_eventual: true, aplica_consultor: true, obligatorio: true, requiere_vencimiento: false, orden: 500, activo: true };
    const frm = h("form", { onsubmit: async (ev) => { ev.preventDefault(); const d = leer(frm);
      if (await accion(() => api(r ? "/api/archivo/requisitos/" + r.id : "/api/archivo/requisitos", { method: r ? "PUT" : "POST", json: { ...d, orden: +d.orden || 500 } }), "Guardado")) { dlg.close(); refrescar(); } } },
      campo("Nombre del documento", "nombre", { req: true, value: x.nombre, style: "min-width:420px" }), campo("Descripción / observación", "descripcion", { value: x.descripcion, style: "min-width:420px" }),
      h("div", { class: "row" }, campo("Personal de ítem", "aplica_item", { type: "checkbox", value: x.aplica_item }), campo("Eventual", "aplica_eventual", { type: "checkbox", value: x.aplica_eventual }),
        campo("Consultor en línea", "aplica_consultor", { type: "checkbox", value: x.aplica_consultor })),
      h("div", { class: "row" }, campo("Obligatorio", "obligatorio", { type: "checkbox", value: x.obligatorio }), campo("Tiene vencimiento", "requiere_vencimiento", { type: "checkbox", value: x.requiere_vencimiento }),
        campo("Activo", "activo", { type: "checkbox", value: x.activo }), campo("Orden", "orden", { type: "number", min: 0, value: x.orden, style: "width:90px" })),
      h("div", { class: "row", style: "margin-top:10px" }, h("button", { type: "submit" }, "Guardar"), h("button", { type: "button", class: "sec", onclick: () => dlg.close() }, "Cancelar")));
    const dlg = dialogo(r ? "Editar documento requerido" : "Nuevo documento requerido", frm);
  };
  const si = (b) => (b ? "✓" : "—");
  return h("div", {}, h("p", { class: "muted" }, "Configure qué documentos se solicitan a cada categoría. Puede agregar o desactivar documentos; los que ya tienen entregas se desactivan (no se pierde el historial). La lista inicial es un EJEMPLO: ajústela a sus requisitos institucionales."),
    puede() ? h("div", { class: "card row" }, h("button", { onclick: () => ed(null) }, "Agregar documento"),
      h("button", { class: "sec", onclick: async () => { const r = await accion(() => api("/api/archivo/requisitos/restaurar-base", { method: "POST" })); if (r) { toast(r.agregados + " documento(s) base restaurado(s)", "ok"); refrescar(); } } }, "Restaurar lista base")) : null,
    tabla([{ t: "Orden", n: 1, f: (r) => r.orden }, { t: "Documento", f: (r) => [r.nombre, r.clave ? h("span", { class: "muted" }, " · vinculado al sistema") : ""] }, { t: "Ítem", f: (r) => si(r.aplica_item) },
      { t: "Eventual", f: (r) => si(r.aplica_eventual) }, { t: "Consultor", f: (r) => si(r.aplica_consultor) }, { t: "Obligatorio", f: (r) => si(r.obligatorio) }, { t: "Vence", f: (r) => si(r.requiere_vencimiento) },
      { t: "Entregas", n: 1, f: (r) => r.registros }, { t: "Estado", f: (r) => h("span", { class: "tag " + (r.activo ? "ok" : "") }, r.activo ? "Activo" : "Inactivo") },
      { t: "", f: (r) => !puede() ? null : h("div", { class: "row", style: "gap:4px" }, h("button", { class: "sec", onclick: () => ed(r) }, "Editar"),
        h("button", { class: "mal", onclick: async () => { if (confirm(r.registros ? "Tiene entregas: se desactivará. ¿Continuar?" : "¿Eliminar el documento requerido?") && await accion(() => api("/api/archivo/requisitos/" + r.id, { method: "DELETE" }), "Hecho")) refrescar(); } }, r.registros ? "Desactivar" : "Eliminar")) }], lista));
}


render();
