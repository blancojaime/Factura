"""Orquestación del flujo completo: análisis de columnas -> ETL -> cruce -> persistencia -> exportaciones.

La GUI y la línea de comandos usan exclusivamente esta capa (no contienen lógica de negocio)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import pandas as pd

from app.database.db import Database
from app.etl import excel_reader
from app.etl import r8_cheques, r9_parser, r10_pdf
from app.etl.columns import MappingResult
from app.etl.control_pdf import compare_with_r9, parse_control_pdf
from app.etl.merge import Cruce, Ejecucion, consolidar_ejecucion, construir_cruce, explicar_dif_r1_r9, reparar_r9
from app.reports import charts, excel_out, informe, pdf_report, word_report
from app.reports.indicadores import Indicadores, calcular
from app.utils.numfmt import fmt_bo, fmt_pct

Log = Callable[[str], None]
Prog = Callable[[float, str], None]


@dataclass
class ColumnReview:
    """Una pantalla de validación de columnas: un reporte/sección con su mapeo sugerido."""
    seccion: str                      # R1 | R7 | R9_DOC | R9_BLOQUE | R9_DET | R10
    archivo: str
    headers: list[str]
    mapping: MappingResult

    @property
    def requires_attention(self) -> bool:
        return self.mapping.needs_review


@dataclass
class Resultado:
    proceso_id: int | None
    fecha_corte: pd.Timestamp
    gestion: int
    r1: pd.DataFrame
    r7: pd.DataFrame | None
    docs: pd.DataFrame
    det: pd.DataFrame
    r10: pd.DataFrame
    ej: Ejecucion
    cruce: Cruce
    ind: Indicadores
    auditoria: dict | None
    explic: dict
    stats: dict = field(default_factory=dict)
    archivos: dict = field(default_factory=dict)
    r8: pd.DataFrame | None = None


def _noop(*a, **k):
    return None


class Servicio:
    def __init__(self, db: Database | None = None):
        self.db = db or Database()

    # ------------------------------------------------------------------ 1. validación de columnas
    def revisar_columnas(self, archivos: dict[str, str], overrides: dict | None = None) -> list[ColumnReview]:
        """Analiza las cabeceras de cada archivo y propone el mapeo (exacto / sugerido / faltante)."""
        overrides = overrides or {}
        out: list[ColumnReview] = []
        for rep in ("R1", "R7"):
            if archivos.get(rep):
                an = excel_reader.analyze(archivos[rep], rep, self.db.get_aliases(rep), overrides.get(rep))
                out.append(ColumnReview(rep, Path(archivos[rep]).name, an.headers, an.mapping))
        if archivos.get("R8") and not r8_cheques.es_layout_sigep(archivos["R8"]):
            _, _, h8, mp8 = r8_cheques.analizar(archivos["R8"], self.db.get_aliases("R8"), overrides.get("R8"))
            out.append(ColumnReview("R8", Path(archivos["R8"]).name, h8, mp8))
        if archivos.get("R9"):
            pv = r9_parser.preview_mappings(archivos["R9"], self._learned_r9(), {k: overrides.get(k) for k in ("R9_DOC", "R9_BLOQUE", "R9_DET")})
            for sec, (labs, mp) in pv.items():
                out.append(ColumnReview(sec, Path(archivos["R9"]).name, labs, mp))
        if archivos.get("R10"):
            import pdfplumber
            with pdfplumber.open(archivos["R10"]) as pdf:
                lay = next((x for x in (r10_pdf.detect_layout(pg) for pg in pdf.pages[:5]) if x), None)
            heads = lay[1] if lay else r10_pdf.DEFAULT_HEADERS
            from app.etl.columns import suggest_mapping
            out.append(ColumnReview("R10", Path(archivos["R10"]).name, heads, suggest_mapping("R10", heads, self.db.get_aliases("R10"), overrides.get("R10"))))
        return out

    def _learned_r9(self) -> dict[str, str]:
        d = {}
        for s in ("R9_DOC", "R9_BLOQUE", "R9_DET"):
            d.update(self.db.get_aliases(s))
        return d

    def confirmar_columnas(self, revisiones: list[ColumnReview]):
        """Guarda como alias permanentes los emparejamientos sugeridos/manuales que el usuario aceptó."""
        for rv in revisiones:
            for it in rv.mapping.items.values():
                if it.status in ("sugerido", "manual") and it.header:
                    self.db.save_alias(rv.seccion, it.field, it.header)

    # ------------------------------------------------------------------ 2. procesamiento
    def procesar(self, archivos: dict[str, str], fecha_corte, gestion: int | None = None, overrides: dict | None = None,
                 progress: Prog = _noop, log: Log = _noop, aplicar_corte: bool = True, guardar: bool = True) -> Resultado:
        t0 = time.time()
        overrides = overrides or {}
        corte = pd.Timestamp(fecha_corte).normalize()
        ent = self.db.get_entidad()
        gestion = int(gestion or ent.get("gestion") or corte.year)
        stats: dict = {"fecha_corte": str(corte.date()), "gestion": gestion}
        for need in ("R1", "R9", "R10"):
            if not archivos.get(need):
                raise ValueError(f"Falta el archivo obligatorio del {need}.")

        # --- R1 y R7 ---
        progress(0.02, "Leyendo Reporte 1…")
        an1 = excel_reader.analyze(archivos["R1"], "R1", self.db.get_aliases("R1"), overrides.get("R1"))
        r1, s1 = excel_reader.load_table(an1)
        stats["R1"] = _st(s1)
        log(f"R1: {s1.filas_leidas} filas leídas · {s1.filas_validas} válidas · {s1.filas_descartadas} descartadas {s1.descartadas} · "
            f"{s1.celdas_descombinadas} rangos descombinados")
        for h, lab in s1.columnas_renombradas:
            log(f"   ⚠ R1: columna «{h}» tratada como «{lab}»")
        r7 = None
        if archivos.get("R7"):
            progress(0.08, "Leyendo Reporte 7…")
            an7 = excel_reader.analyze(archivos["R7"], "R7", self.db.get_aliases("R7"), overrides.get("R7"))
            r7, s7 = excel_reader.load_table(an7)
            stats["R7"] = _st(s7)
            log(f"R7: {s7.filas_leidas} filas leídas · {s7.filas_validas} válidas · {s7.filas_descartadas} descartadas {s7.descartadas}")
            for h, lab in s7.columnas_renombradas:
                log(f"   ⚠ R7: columna «{h}» tratada como «{lab}»")
        else:
            log("R7 no cargado: no se inyectará la descripción programática.")
        programas = self.db.get_programas()
        fuentes, organismos = self.db.get_catalogo("catalogo_fuente"), self.db.get_catalogo("catalogo_organismo")
        ej = consolidar_ejecucion(r1, r7, programas, fuentes, organismos)
        stats["R1_R7"] = ej.stats
        if programas:
            log(f"Programas presupuestarios: {len(programas)} denominaciones importadas" + (f" · sin denominación: {', '.join(ej.stats.get('programas_sin_denominacion', []))}" if ej.stats.get('programas_sin_denominacion') else ""))
        else:
            log("Programas: no hay denominaciones importadas (Configuración → Programas); se mostrarán solo los códigos.")
        log(f"Cruce R1–R7: {ej.stats.get('filas_sin_descripcion', 'n/d')} filas sin descripción · "
            f"{ej.stats.get('categorias_con_diferencia_r1_r7', 'n/d')} categorías con diferencia de totales")

        # --- R9 ---
        progress(0.12, "Leyendo Reporte 9 (estructura jerárquica)…")
        learned = self._learned_r9()
        r9 = r9_parser.parse_r9_excel(archivos["R9"], learned, {k: overrides.get(k) for k in ("R9_DOC", "R9_BLOQUE", "R9_DET")},
                                      progress=lambda f: progress(0.12 + 0.2 * f, "Leyendo Reporte 9…"))
        st9 = r9.stats
        basura9 = st9["subtotales_bloque"] + st9["totales_documento"] + st9["etiquetas_repetidas"] + (1 if st9.get("total_general") else 0)
        stats["R9"] = dict(st9, filas_basura_eliminadas=basura9)
        log(f"R9: {st9['filas_leidas']} filas leídas → {st9['documentos']} documentos C-31 · {st9['lineas_detalle']} líneas de gasto · "
            f"{basura9} filas de subtotales/etiquetas repetidas eliminadas")
        for w in r9.advertencias:
            log(f"   ⚠ R9: {w}")
        docs, det = r9.docs, r9.detalle
        det, rep9 = reparar_r9(det, r1, r7, docs)
        stats["R9_reparacion"] = rep9
        if rep9.get("cat_resueltas_fuente_partida") or rep9.get("cat_resueltas_montos"):
            log(f"R9: proyecto completo recuperado por fuente/partida en {rep9.get('cat_resueltas_fuente_partida', 0)} líneas y por coincidencia de montos con el R1 en {rep9.get('cat_resueltas_montos', 0)} líneas")
        if rep9["objetos_reparados"] or rep9["cat_reparadas"]:
            log(f"R9: SIGEP imprime claves truncadas; se restauraron {rep9['objetos_reparados']} partidas y {rep9['cat_reparadas']} categorías con el catálogo R1/R7"
                + (f" ({rep9['cat_ambiguas']} categorías de proyecto siguen ambiguas)" if rep9["cat_ambiguas"] else ""))

        # --- R10 ---
        progress(0.35, "Extrayendo tabla del PDF del Reporte 10…")
        r10r = r10_pdf.parse_r10_pdf(archivos["R10"], self.db.get_aliases("R10"), overrides.get("R10"),
                                     progress=lambda f: progress(0.35 + 0.35 * f, "Extrayendo Reporte 10 (PDF)…"))
        r10 = r10r.df.copy()
        r10["es_sip"] = r10["es_sip"].fillna(False).astype(bool)
        stats["R10"] = {k: v for k, v in r10r.stats.items() if k != "totales_pdf"}
        log(f"R10: {r10r.stats['paginas']} páginas → {len(r10)} pagos · {r10r.stats['filas_continuacion']} líneas de continuación unidas · "
            f"Σ autorizado Bs {fmt_bo(r10r.stats.get('suma_total_autorizado'))} vs Total General del PDF Bs {fmt_bo((r10r.stats.get('total_general') or (None,))[0])}")
        for w in r10r.advertencias:
            log(f"   ⚠ R10: {w}")

        # --- PDF de control ---
        auditoria = None
        if archivos.get("CTRL"):
            progress(0.72, "Leyendo PDF de control (Devengado por Cat. Prog.)…")
            ctrl = parse_control_pdf(archivos["CTRL"], progress=lambda f: progress(0.72 + 0.08 * f, "Leyendo PDF de control…"))
            auditoria = compare_with_r9(ctrl, docs, r9.detalle)
            ok = sum(c["ok"] for c in auditoria["checks"])
            log(f"Control contra PDF «{ctrl.archivo}»: {ok}/{len(auditoria['checks'])} controles coinciden "
                f"({len(ctrl.docs)} documentos en el PDF).")
            for c in auditoria["checks"]:
                if not c["ok"]:
                    log(f"   ✖ {c['control']}: PDF={c['pdf']} · Excel={c['excel']} {c['detalle']}")

        # --- corte ---
        if aplicar_corte:
            n0d, n0p = len(docs), len(r10)
            keepd = docs["fecha_aprobacion"].isna() | (docs["fecha_aprobacion"] < corte + pd.Timedelta(days=1))
            maxd = docs["fecha_aprobacion"].max()
            if (~keepd).any():
                docs = docs[keepd].copy()
                det = det[det["doc_seq"].isin(docs["doc_seq"])].copy()
                log(f"Corte {corte:%d/%m/%Y}: se excluyen {n0d - len(docs)} documentos del R9 aprobados con posterioridad (el R1 no se puede filtrar por fecha).")
            keepp = r10["fecha_gen_pago"].isna() | (r10["fecha_gen_pago"] < corte + pd.Timedelta(days=1))
            if (~keepp).any():
                r10 = r10[keepp].reset_index(drop=True)
                log(f"Corte: se excluyen {n0p - len(r10)} pagos del R10 con fecha posterior.")
            if pd.notna(maxd) and maxd.normalize() < corte:
                log(f"   ℹ El último movimiento del R9 es del {maxd:%d/%m/%Y}, anterior a la fecha de corte indicada.")

        # --- R8 · Cheques (opcional) ---
        r8 = None
        if archivos.get("R8"):
            progress(0.78, "Leyendo Reporte 8 (cheques)…")
            r8r = r8_cheques.parse_r8_excel(archivos["R8"], self.db.get_aliases("R8"), overrides.get("R8"))
            r8 = r8r.df
            stats["R8"] = {k: v for k, v in r8r.stats.items()}
            log(f"R8: {r8r.stats['filas_validas']} cheques ({r8r.stats['ega']} EGA de gasto · {r8r.stats['acr']} ACR acreedores · {r8r.stats.get('pla', 0)} planillas) · {r8r.stats['descartadas']} filas descartadas")
            for h, lab in r8r.stats.get("columnas_renombradas", []):
                log(f"   ⚠ R8: columna «{h}» tratada como «{lab}»")
            for w in r8r.advertencias:
                log(f"   ⚠ R8: {w}")
        else:
            log("R8 no cargado: la tabla integral no incluirá datos de cheques.")

        # --- libretas y cruce ---
        progress(0.82, "Cruzando Reporte 9 y Reporte 10 por clave C-31…")
        nl = self.db.libretas_desde_r9(det)
        if nl:
            log(f"Libretas: se dieron de alta {nl} libretas detectadas en el Reporte 9 (complete su denominación en Configuración → Libretas).")
        libretas = self.db.list_libretas(True)
        cruce = construir_cruce(docs, det, r10, libretas, r7, r1, programas=programas, fuentes=fuentes, organismos=organismos, r8=r8)
        con_den = int((libretas['descripcion'].fillna('').str.startswith('(detectada') == False).sum()) if len(libretas) else 0   # noqa: E712
        log(f"Libretas: {len(libretas)} registradas · {con_den} con denominación")
        c = cruce.stats
        stats["cruce"] = c
        log(f"Conciliación R9–R10: {c['r9_docs_pago_con_r10']}/{c['r9_docs_pago']} documentos de pago conciliados = {fmt_pct(c['pct_conciliacion_cantidad'])} "
            f"({fmt_pct(c['pct_conciliacion_monto'])} en importe) · {c['r9_docs_pago_sin_r10']} sin R10 · "
            f"R10 sin cruce: {c['r10_sin_cruce']} (SIP {c['r10_sin_cruce_sip']}, anulados {c['r10_sin_cruce_anulado']}, otros {c['r10_sin_cruce_otros']})")
        log(f"Devengados pendientes de pago: {c['devengados_pendientes']} por Bs {fmt_bo(c['monto_devengado_pendiente'])}")

        # --- indicadores ---
        progress(0.9, "Calculando indicadores…")
        tot_r1 = {k: float(ej.df[k].sum()) for k in ("preventivo", "compromiso", "devengado", "pagado")}
        explic = explicar_dif_r1_r9(tot_r1, det, docs)
        ind = calcular(ej.df, cruce, corte, gestion, self.db.get_catalogo("catalogo_fuente"), self.db.get_catalogo("catalogo_organismo"), det, explic)
        for a in ind.alertas:
            log(f"   ⚠ {a}")

        # --- persistencia ---
        pid = None
        if guardar:
            progress(0.94, "Guardando en la base de datos local…")
            cz = cruce.cruce_r10[["doc_seq", "metodo", "motivo", "dif_monto"]].copy()
            cz["r10_idx"] = cz.index
            cols_ind = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in ind.totales.items()}
            pid = self.db.save_proceso(str(corte.date()), gestion, {k: Path(v).name for k, v in archivos.items() if v}, r1, r7, docs, det, r10, cz,
                                       {"totales": cols_ind, "conciliacion": c, "explicacion_r1_r9": explic},
                                       auditoria["checks"] if auditoria else None, r8=r8)
            self.db.auto_backup()
            log(f"Proceso #{pid} guardado en la base de datos.")
        stats["segundos"] = round(time.time() - t0, 1)
        progress(1.0, "Listo")
        return Resultado(pid, corte, gestion, r1, r7, docs, det, r10, ej, cruce, ind, auditoria, explic, stats, {k: str(v) for k, v in archivos.items() if v}, r8)

    def cargar_proceso(self, pid: int) -> Resultado:
        """Reconstruye un proceso guardado (para regenerar informes sin volver a leer los archivos)."""
        d = self.db.load_proceso(pid)
        meta = d["meta"]
        corte = pd.Timestamp(meta["fecha_corte"])
        programas = self.db.get_programas()
        fuentes, organismos = self.db.get_catalogo("catalogo_fuente"), self.db.get_catalogo("catalogo_organismo")
        ej = consolidar_ejecucion(d["r1"], d["r7"] if len(d["r7"]) else None, programas, fuentes, organismos)
        r8 = d.get("r8") if d.get("r8") is not None and len(d.get("r8")) else None
        cruce = construir_cruce(d["docs"].drop(columns=["_db_id"]), d["det"], d["r10"], self.db.list_libretas(True), d["r7"] if len(d["r7"]) else None, d["r1"], programas=programas, fuentes=fuentes, organismos=organismos, r8=r8)
        tot = {k: float(ej.df[k].sum()) for k in ("preventivo", "compromiso", "devengado", "pagado")}
        explic = explicar_dif_r1_r9(tot, d["det"], d["docs"])
        ind = calcular(ej.df, cruce, corte, meta["gestion"] or corte.year, self.db.get_catalogo("catalogo_fuente"), self.db.get_catalogo("catalogo_organismo"), d["det"], explic)
        aud = d["auditoria"]
        auditoria = {"checks": [dict(control=r.control, pdf=r.pdf, excel=r.excel, ok=bool(r.ok), detalle=r.detalle) for r in aud.itertuples()], "ok": bool(aud["ok"].all())} if len(aud) else None
        return Resultado(pid, corte, meta["gestion"], d["r1"], d["r7"], d["docs"].drop(columns=["_db_id"]), d["det"], d["r10"], ej, cruce, ind, auditoria, explic,
                         d["resumen"], {}, r8)

    # ------------------------------------------------------------------ 3. exportaciones
    def normalizar_planillas(self, carpeta: str | Path, salida: str | Path, r7: str | Path | None = None, gestion: int | None = None,
                             recursivo: bool = False, log=_noop) -> tuple[Path, object]:
        """Módulo «Normalización de planillas salariales»: une los Excel de una carpeta en una tabla plana (último campo: mes) y
        agrega la denominación de la apertura programática desde el Reporte 7 (si se indica)."""
        from app.etl import planillas_salariales as ps
        r7_df = None
        if r7:
            an = excel_reader.analyze(r7, "R7", self.db.get_aliases("R7"))
            r7_df, _ = excel_reader.load_table(an)
            log(f"Reporte 7 cargado: {len(r7_df)} aperturas programáticas.")
        if gestion is None:
            try:
                gestion = int(self.db.get_entidad().get("gestion") or 0) or None
            except Exception:  # noqa: BLE001
                gestion = None
        log(f"Leyendo carpeta: {carpeta}")
        res = ps.consolidar_carpeta(carpeta, r7=r7_df, programas=self.db.get_programas() or None, gestion=gestion, recursivo=recursivo, log=log,
                                     fuentes=self.db.get_catalogo("catalogo_fuente") or None, organismos=self.db.get_catalogo("catalogo_organismo") or None)
        salida = Path(salida); salida.mkdir(parents=True, exist_ok=True)
        out = ps.exportar_excel(res, salida / f"Planillas_Salariales_Normalizadas_{pd.Timestamp.today():%Y%m%d}.xlsx")
        for a in res.avisos:
            log("⚠ " + a)
        log(f"✔ {res.stats['filas']} filas · {res.stats['archivos']} archivo(s) · meses: {', '.join(res.stats['meses']) or '—'}")
        return out, res

    def exportar_tablas_planas(self, res: Resultado, carpeta: str | Path) -> list[Path]:
        carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)
        tag = f"{res.fecha_corte:%Y%m%d}"
        out = [
            excel_out.write_flat(carpeta / f"1_Tabla_Plana_Ejecucion_Presupuestaria_{tag}.xlsx", res.ej.df, excel_out.SPEC_EJECUCION, "Ejecución R1+R7"),
            excel_out.write_flat(carpeta / f"2_Tabla_Plana_Integral_Presupuesto_Tesoreria_{tag}.xlsx", res.cruce.integral, excel_out.SPEC_INTEGRAL, "Integral R9+R10"),
            excel_out.write_flat(carpeta / f"3_Tabla_Plana_Reporte10_Pagos_{tag}.xlsx", res.r10, excel_out.SPEC_R10, "Reporte 10"),
        ]
        if res.cruce.cheques is not None and len(res.cruce.cheques):
            out.append(excel_out.write_flat(carpeta / f"4_Tabla_Plana_Reporte8_Cheques_{tag}.xlsx", res.cruce.cheques, excel_out.SPEC_CHEQUES, "Reporte 8 Cheques"))
        return out

    def generar_informes(self, res: Resultado, carpeta: str | Path, word=True, pdf=True, excel=True, completo: bool = False) -> list[Path]:
        carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)
        ent = self.db.get_entidad()
        tag = f"{res.fecha_corte:%Y%m%d}"
        out: list[Path] = []
        self.advertencias_informes = []
        imgs = charts.generar_todos(res.ind, carpeta / "graficos")
        portada, bloques = informe.construir(res.ind, ent, imgs, res.auditoria, res.explic, res.ej.stats, detalle_max=None if completo else 400)
        if word:
            out.append(word_report.generar_docx(carpeta / f"Informe_Ejecucion_{tag}.docx", portada, bloques))
        if pdf:
            out.append(pdf_report.generar_pdf(carpeta / f"Informe_Ejecucion_{tag}.pdf", portada, bloques))
        if excel:
            out.append(excel_out.write_anexos(carpeta / f"Anexos_Ejecucion_{tag}.xlsx", res.ind, ent))
            if res.auditoria:
                extra = {"Dif. monto": res.auditoria.get("dif_monto"), "Dif. estado": res.auditoria.get("dif_estado")}
                out.append(excel_out.write_auditoria(carpeta / f"Auditoria_vs_PDF_{tag}.xlsx", res.auditoria["checks"], extra))
            if res.ej.control is not None:
                out.append(self._guardar_control_r1_r7(res, carpeta / f"Control_R1_vs_R7_{tag}.xlsx"))
        if len(res.ind.planillas) and (word or pdf):
            try:
                from app.reports import informe_planillas
                out.extend(informe_planillas.generar(res.ind, ent, carpeta, tag, word=word, pdf=pdf))
            except Exception as e:  # noqa: BLE001  el informe de planillas no debe impedir los demás entregables
                import traceback
                (carpeta / "error_informe_planillas.txt").write_text(traceback.format_exc(), encoding="utf-8")
                self.advertencias_informes = [f"No se pudo generar el Informe de Planillas: {e}"]
        return out

    def _guardar_control_r1_r7(self, res: Resultado, path: Path) -> Path:
        res.ej.control.to_excel(path, index=False)
        return path


def _st(s) -> dict:
    return dict(filas_leidas=s.filas_leidas, filas_validas=s.filas_validas, descartadas=dict(s.descartadas), rangos_descombinados=s.celdas_descombinadas,
                columnas_renombradas=s.columnas_renombradas, fila_cabecera=s.fila_cabecera)


def detectar_tipo(path: str | Path) -> str | None:
    """Clasifica un archivo SIGEP soltado en la ventana: R1 | R7 | R8 | R9 | R10 | CTRL (o None si no se reconoce)."""
    p = Path(path)
    ext = p.suffix.lower()
    try:
        if ext == ".pdf":
            import pdfplumber
            with pdfplumber.open(p) as pdf:
                txt = (pdf.pages[0].extract_text() or "").upper()
            if "PAGO A BENEFICIARIO" in txt:
                return "R10"
            if "DEVENGADO POR CATEGORIA" in txt or "REGAC31XCATPRO" in txt:
                return "CTRL"
            return None
        if ext in (".xlsx", ".xlsm", ".xls"):
            from app.etl.columns import REPORT_FIELDS
            from app.utils.numfmt import norm_key
            if ext == ".xls":
                rows = excel_reader.read_raw(p).rows[:60]
            else:
                import openpyxl
                wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
                rows = [list(r) for _, r in zip(range(60), wb.worksheets[0].iter_rows(values_only=True))]
                wb.close()
            keys = {norm_key(c) for r in rows for c in r if isinstance(c, str)}
            if keys & {"nrocheque", "nrodecheque", "ncheque", "nocheque", "numerocheque"}:
                return "R8"
            if {"importepreventivo", "importedevengado"} <= keys or "importepago" in keys:
                return "R9"
            if "descripcionobjetodelgasto" in keys or ("objeto" in keys and "devengado" in keys):
                return "R1"
            if keys & {norm_key(a) for f in REPORT_FIELDS["R7"] if f.name == "desc_cat_prg" for a in f.aliases} and "devengado" in keys:
                return "R7"
    except Exception:  # noqa: BLE001
        return None
    return None
