"""Acceso a SQLite: esquema, respaldo automático, CRUD institucional/libretas y persistencia de procesos."""
from __future__ import annotations

import functools
import json
import re
import shutil
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from app import config
from app.utils.numfmt import norm_key

SCHEMA = config.resource_path("app/database/schema.sql")

R1_COLS = ["entidad", "da", "ue", "cat_prg", "cat_prg_raw", "fte", "org", "objeto", "desc_objeto", "grupo", "pres_inicial",
           "mod_aprobadas", "pres_vigente", "preventivo", "compromiso", "devengado", "pagado", "saldo_por_pagar",
           "porcentaje", "saldo_devengar"]
R7_COLS = ["entidad", "cat_prg", "cat_prg_raw", "desc_cat_prg", "pres_inicial", "mod_aprobadas", "pres_vigente", "preventivo",
           "compromiso", "devengado", "pagado", "saldo_por_pagar", "porcentaje", "saldo_devengar"]
DOC_COLS = ["doc_seq", "tipo_mov", "regularizacion", "entidad", "da", "n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip",
            "clave_c31", "clase", "sisin", "sigade", "sist", "tipo_doc", "nro_doc", "nro_pago", "fecha_aprobacion", "fecha_firma",
            "total_autorizado", "deducciones", "multas", "liquido_pagable", "estado", "resumen", "tot_doc_prev", "tot_doc_com",
            "tot_doc_dev", "tot_doc_pag"]
DET_COLS = ["fte", "org", "banco", "cuenta", "libreta", "ue", "prog", "proy", "act", "cat_prg", "objeto", "ent_trans",
            "imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago"]
R10_COLS = ["pagina", "entidad", "da", "tipo_formulario", "formulario", "nro_cbte", "nro_cbte_norm", "tipo_cbte", "clave_c31",
            "cod_banco", "cuenta_origen", "nro_pago", "correlativo", "tipo_doc_id", "documento", "nro_acreedor", "beneficiario",
            "cta_acreditar", "glosa", "fecha_gen_pago", "fecha_anulacion", "fecha_confirmacion", "fecha_estado",
            "total_autorizado", "total_liquido", "sin", "estado", "n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip", "es_sip"]
DATE_COLS = {"fecha_aprobacion", "fecha_firma", "fecha_gen_pago", "fecha_anulacion", "fecha_confirmacion", "fecha_estado"}


def _prep(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Selecciona columnas y convierte tipos pandas -> tipos nativos de SQLite (fechas ISO, NaN -> NULL)."""
    out = pd.DataFrame(index=df.index)
    for c in cols:
        s = df[c] if c in df.columns else pd.Series([None] * len(df), index=df.index)
        if c in DATE_COLS:
            s = pd.to_datetime(s, errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
        out[c] = s
    out = out.astype(object).where(pd.notna(out), None)
    return out


class Database:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else config.DB_PATH()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = getattr(self, "_lock", None) or threading.RLock()     # la GUI procesa en un hilo aparte: se serializa el acceso
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self.init_schema()

    # ---------------- esquema y respaldo ----------------
    def init_schema(self):
        self.conn.executescript(Path(SCHEMA).read_text(encoding="utf-8"))
        self.conn.commit()

    def backup(self, keep: int = 15) -> Path | None:
        """Copia consistente (API de backup de SQLite) a la carpeta de respaldos; conserva los últimos `keep`."""
        if self.path.name == ":memory:":
            return None
        bdir = config.BACKUP_DIR() if self.path.parent == config.data_dir() else self.path.parent / "respaldos"
        bdir.mkdir(parents=True, exist_ok=True)
        dest = bdir / f"sigep_consolida_{datetime.now():%Y%m%d_%H%M%S}.db"
        dst = sqlite3.connect(dest)
        with dst:
            self.conn.backup(dst)
        dst.close()
        files = sorted(bdir.glob("sigep_consolida_*.db"))
        for old in files[:-keep]:
            old.unlink(missing_ok=True)
        return dest

    def auto_backup(self, min_hours: int = 12) -> Path | None:
        bdir = self.path.parent / "respaldos"
        files = sorted(bdir.glob("sigep_consolida_*.db")) if bdir.exists() else []
        if files and datetime.now() - datetime.fromtimestamp(files[-1].stat().st_mtime) < timedelta(hours=min_hours):
            return None
        return self.backup()

    def restore(self, backup_file: str | Path):
        self.conn.close()
        shutil.copy2(backup_file, self.path)
        self.__init__(self.path)

    def close(self):
        self.conn.commit()
        self.conn.close()

    # ---------------- entidad ----------------
    def get_entidad(self) -> dict:
        return dict(self.conn.execute("SELECT * FROM entidad WHERE id=1").fetchone())

    def save_entidad(self, **kw):
        allowed = {"nombre", "codigo_sigep", "gestion", "mae", "cargo_mae", "resp_presupuesto", "resp_tesoreria", "ciudad", "logo_path"}
        data = {k: v for k, v in kw.items() if k in allowed}
        data["actualizado"] = datetime.now().isoformat(timespec="seconds")
        sets = ", ".join(f"{k}=?" for k in data)
        with self.conn:
            self.conn.execute(f"UPDATE entidad SET {sets} WHERE id=1", list(data.values()))

    # ---------------- libretas (CRUD) ----------------
    def list_libretas(self, solo_activas: bool = False) -> pd.DataFrame:
        q = "SELECT * FROM libreta" + (" WHERE activa=1" if solo_activas else "") + " ORDER BY nro_cuenta, libreta"
        return pd.read_sql_query(q, self.conn)

    def upsert_libreta(self, nro_cuenta: str, libreta: str, banco="", fuente="", organismo="", descripcion="", activa=1, id: int | None = None):
        nro_cuenta, libreta = str(nro_cuenta).strip(), str(libreta).strip()
        if not nro_cuenta or not libreta:
            raise ValueError("N° de cuenta y libreta son obligatorios.")
        with self.conn:
            if id:
                self.conn.execute("UPDATE libreta SET nro_cuenta=?, libreta=?, banco=?, fuente=?, organismo=?, descripcion=?, activa=? WHERE id=?",
                                  (nro_cuenta, libreta, banco, fuente, organismo, descripcion, int(activa), id))
            else:
                self.conn.execute(
                    "INSERT INTO libreta (nro_cuenta, libreta, banco, fuente, organismo, descripcion, activa) VALUES (?,?,?,?,?,?,?) "
                    "ON CONFLICT(nro_cuenta, libreta) DO UPDATE SET banco=excluded.banco, fuente=excluded.fuente, organismo=excluded.organismo, "
                    "descripcion=excluded.descripcion, activa=excluded.activa",
                    (nro_cuenta, libreta, banco, fuente, organismo, descripcion, int(activa)))

    def delete_libreta(self, id: int, fisico: bool = False):
        with self.conn:
            if fisico:
                self.conn.execute("DELETE FROM libreta WHERE id=?", (id,))
            else:
                self.conn.execute("UPDATE libreta SET activa=0 WHERE id=?", (id,))     # baja lógica

    def import_libretas_excel(self, path: str | Path) -> tuple[int, list[str]]:
        """Importación masiva desde Excel. Reconoce cabeceras por sinónimos (cuenta, libreta, banco, fuente, organismo, descripción)."""
        df = pd.read_excel(path, dtype=str)
        syn = {"nro_cuenta": ["nrocuenta", "ncuenta", "cuenta", "cuentacorriente", "nrodecuenta", "cta"],
               "libreta": ["libreta", "nlibreta", "nrolibreta"],
               "banco": ["banco", "entidadfinanciera"],
               "fuente": ["fuente", "fte", "fuentefinanciamiento"],
               "organismo": ["organismo", "org", "organismofinanciador"],
               "descripcion": ["descripcion", "detalle", "nombre", "glosa"]}
        ren = {}
        for col in df.columns:
            n = norm_key(col)
            for f, al in syn.items():
                if n in al and f not in ren.values():
                    ren[col] = f
        df = df.rename(columns=ren)
        errs, n = [], 0
        if "nro_cuenta" not in df or "libreta" not in df:
            raise ValueError("El Excel debe tener al menos las columnas 'Cuenta' y 'Libreta'.")
        for i, r in df.iterrows():
            try:
                g = lambda k: ("" if pd.isna(r.get(k)) else str(r.get(k)).strip())    # noqa: E731
                self.upsert_libreta(g("nro_cuenta"), g("libreta"), g("banco"), g("fuente"), g("organismo"), g("descripcion"))
                n += 1
            except Exception as e:  # noqa: BLE001
                errs.append(f"Fila {i + 2}: {e}")
        return n, errs

    def libretas_desde_r9(self, det: pd.DataFrame) -> int:
        """Alta automática de las libretas que aparecen en el Reporte 9 (cuenta/libreta/banco/fte/org) y aún no existen."""
        if det.empty or "libreta" not in det:
            return 0
        u = det.dropna(subset=["cuenta", "libreta"])[["cuenta", "libreta", "banco", "fte", "org"]].drop_duplicates(["cuenta", "libreta"])
        n = 0
        for _, r in u.iterrows():
            ex = self.conn.execute("SELECT 1 FROM libreta WHERE nro_cuenta=? AND libreta=?", (str(r.cuenta), str(r.libreta))).fetchone()
            if not ex:
                self.upsert_libreta(r.cuenta, r.libreta, r.banco or "", r.fte or "", r.org or "", "(detectada en Reporte 9 - completar descripción)")
                n += 1
        return n

    # ---------------- catálogos Fte/Org ----------------
    def get_catalogo(self, tabla: str) -> dict[str, str]:
        col = "fuente" if tabla == "catalogo_fuente" else "organismo"
        return {r[col]: r["nombre"] for r in self.conn.execute(f"SELECT * FROM {tabla}")}

    def set_catalogo(self, tabla: str, codigo: str, nombre: str):
        col = "fuente" if tabla == "catalogo_fuente" else "organismo"
        with self.conn:
            if nombre.strip():
                self.conn.execute(f"INSERT INTO {tabla} ({col}, nombre) VALUES (?,?) ON CONFLICT({col}) DO UPDATE SET nombre=excluded.nombre", (codigo, nombre.strip()))
            else:
                self.conn.execute(f"DELETE FROM {tabla} WHERE {col}=?", (codigo,))

    # ---------------- alias de columnas ----------------
    def get_aliases(self, reporte: str) -> dict[str, str]:
        return {r["alias_norm"]: r["campo"] for r in self.conn.execute("SELECT alias_norm, campo FROM alias_columna WHERE reporte=?", (reporte,))}

    def save_alias(self, reporte: str, campo: str, alias_original: str):
        with self.conn:
            self.conn.execute(
                "INSERT INTO alias_columna (reporte, campo, alias_norm, alias_original, creado) VALUES (?,?,?,?,?) "
                "ON CONFLICT(reporte, alias_norm) DO UPDATE SET campo=excluded.campo",
                (reporte, campo, norm_key(alias_original), alias_original, datetime.now().isoformat(timespec="seconds")))

    # ---------------- procesos ----------------
    def save_proceso(self, fecha_corte: str, gestion: int, archivos: dict, r1: pd.DataFrame | None, r7: pd.DataFrame | None,
                     docs: pd.DataFrame | None, det: pd.DataFrame | None, r10: pd.DataFrame | None,
                     cruce: pd.DataFrame | None = None, resumen: dict | None = None, auditoria: list[dict] | None = None) -> int:
        """Guarda todo el proceso en una transacción. Devuelve el id del proceso."""
        c = self.conn
        with c:
            cur = c.execute(
                "INSERT INTO proceso (fecha_corte, gestion, creado, r1_archivo, r7_archivo, r9_archivo, r10_archivo, ctrl_archivo, resumen_json) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (fecha_corte, gestion, datetime.now().isoformat(timespec="seconds"), archivos.get("R1"), archivos.get("R7"),
                 archivos.get("R9"), archivos.get("R10"), archivos.get("CTRL"), json.dumps(resumen or {}, default=str, ensure_ascii=False)))
            pid = cur.lastrowid
            if r1 is not None and len(r1):
                p = _prep(r1, R1_COLS)
                c.executemany(f"INSERT INTO r1_ejecucion (proceso_id,{','.join(R1_COLS)}) VALUES ({','.join('?' * (len(R1_COLS) + 1))})",
                              [(pid, *row) for row in p.itertuples(index=False, name=None)])
            if r7 is not None and len(r7):
                p = _prep(r7.drop_duplicates("cat_prg"), R7_COLS)
                c.executemany(f"INSERT INTO r7_catalogo (proceso_id,{','.join(R7_COLS)}) VALUES ({','.join('?' * (len(R7_COLS) + 1))})",
                              [(pid, *row) for row in p.itertuples(index=False, name=None)])
            id_by_seq: dict[int, int] = {}
            if docs is not None and len(docs):
                p = _prep(docs, DOC_COLS)
                q = f"INSERT INTO r9_documento (proceso_id,{','.join(DOC_COLS)}) VALUES ({','.join('?' * (len(DOC_COLS) + 1))})"
                for row in p.itertuples(index=False, name=None):
                    id_by_seq[int(row[0])] = c.execute(q, (pid, *row)).lastrowid
            if det is not None and len(det) and id_by_seq:
                p = _prep(det, DET_COLS)
                seqs = det["doc_seq"].tolist()
                c.executemany(f"INSERT INTO r9_detalle (documento_id,{','.join(DET_COLS)}) VALUES ({','.join('?' * (len(DET_COLS) + 1))})",
                              [(id_by_seq[int(s)], *row) for s, row in zip(seqs, p.itertuples(index=False, name=None))])
            r10_ids: list[int] = []
            if r10 is not None and len(r10):
                p = _prep(r10, R10_COLS)
                q = f"INSERT INTO r10_pago (proceso_id,{','.join(R10_COLS)}) VALUES ({','.join('?' * (len(R10_COLS) + 1))})"
                for row in p.itertuples(index=False, name=None):
                    row = tuple(int(x) if isinstance(x, (np.integer, np.bool_)) else x for x in row)
                    r10_ids.append(c.execute(q, (pid, *row)).lastrowid)
            if cruce is not None and len(cruce) and r10_ids:
                for _, r in cruce.iterrows():
                    seq = r.get("doc_seq")
                    c.execute("INSERT INTO cruce_c31 (proceso_id, r10_pago_id, r9_documento_id, metodo, motivo, dif_monto) VALUES (?,?,?,?,?,?)",
                              (pid, r10_ids[int(r["r10_idx"])], id_by_seq.get(int(seq)) if pd.notna(seq) else None, r["metodo"], r.get("motivo"),
                               None if pd.isna(r.get("dif_monto")) else float(r["dif_monto"])))
            for a in auditoria or []:
                c.execute("INSERT INTO auditoria_control (proceso_id, control, esperado, obtenido, ok, detalle) VALUES (?,?,?,?,?,?)",
                          (pid, a["control"], str(a["pdf"]), str(a["excel"]), int(a["ok"]), a.get("detalle")))
        return pid

    def list_procesos(self) -> pd.DataFrame:
        return pd.read_sql_query("SELECT id, fecha_corte, gestion, creado, r1_archivo, r9_archivo FROM proceso ORDER BY id DESC", self.conn)

    def delete_proceso(self, pid: int):
        with self.conn:
            self.conn.execute("DELETE FROM proceso WHERE id=?", (pid,))

    def load_proceso(self, pid: int) -> dict:
        c = self.conn
        meta = dict(c.execute("SELECT * FROM proceso WHERE id=?", (pid,)).fetchone())
        r1 = pd.read_sql_query("SELECT * FROM r1_ejecucion WHERE proceso_id=?", c, params=(pid,)).drop(columns=["id", "proceso_id"])
        r7 = pd.read_sql_query("SELECT * FROM r7_catalogo WHERE proceso_id=?", c, params=(pid,)).drop(columns=["id", "proceso_id"])
        docs = pd.read_sql_query("SELECT * FROM r9_documento WHERE proceso_id=? ORDER BY doc_seq", c, params=(pid,))
        det = pd.read_sql_query(
            "SELECT d.doc_seq, d.clave_c31, l.* FROM r9_detalle l JOIN r9_documento d ON d.id=l.documento_id WHERE d.proceso_id=? ORDER BY l.id",
            c, params=(pid,)).drop(columns=["id", "documento_id"])
        docs = docs.rename(columns={"id": "_db_id"}).drop(columns=["proceso_id"])
        r10 = pd.read_sql_query("SELECT * FROM r10_pago WHERE proceso_id=? ORDER BY id", c, params=(pid,)).drop(columns=["id", "proceso_id"])
        for df in (docs, r10):
            for col in DATE_COLS & set(df.columns):
                df[col] = pd.to_datetime(df[col], errors="coerce")
        r10["es_sip"] = r10["es_sip"].astype(bool)
        for col in ("n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip"):
            r10[col] = r10[col].astype("Int64")
        aud = pd.read_sql_query("SELECT control, esperado AS pdf, obtenido AS excel, ok, detalle FROM auditoria_control WHERE proceso_id=?", c, params=(pid,))
        return {"meta": meta, "r1": r1, "r7": r7, "docs": docs, "det": det, "r10": r10, "auditoria": aud,
                "resumen": json.loads(meta.get("resumen_json") or "{}")}


def _locked(fn):
    @functools.wraps(fn)
    def wrapper(self, *a, **k):
        with self._lock:
            return fn(self, *a, **k)
    return wrapper


for _name, _fn in list(vars(Database).items()):
    if callable(_fn) and not _name.startswith("_"):
        setattr(Database, _name, _locked(_fn))
