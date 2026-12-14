"""Capa de servicios: une base de datos cifrada, procesamiento PDF, motor D.S. 0181 y reportes.
Toda operación valida permisos por rol y deja huella en la bitácora."""
from __future__ import annotations

import json
import logging
import os
import re
import zlib
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from . import seguridad as S
from .db.securedb import SecureDB
from .pdf import cruce
from .pdf.dbc_parser import DBCInfo, analizar_dbc
from .pdf.extractor import extraer_pdf, ruta_larga, sha256_archivo
from .pdf.propuesta_parser import PropuestaInfo, analizar_propuesta
from .rules import catalogo as C
from .rules import engine as E
from .util.numeros import D, literal_a_numero, r2

RX_CUCE = re.compile(r"^\d{2}-\d{4}-\d{2}-\d{5,8}-\d-\d$")


log = logging.getLogger("anpe")


class Cancelado(Exception):
    """El usuario canceló una carga larga."""


class ValidacionError(ValueError):
    pass


@dataclass
class ContextoInforme:
    """Todo lo necesario para generar el Informe (.docx) y el Libro de Tablas (.xlsx)."""
    proceso: dict
    cfg: E.ProcesoCfg
    actividades: list
    cronograma: list
    proponentes: list  # engine.Proponente
    extra_prop: dict  # id -> {'nit':..., 'representante':..., 'fecha_recepcion':...}
    requisitos: list
    tec: dict
    tec_detalle: dict  # (pid, rid) -> dict(observacion, evidencia, mejora)
    res: E.ResultadoEvaluacion
    unidades: list
    firmantes: list  # [(nombre, cargo)]
    fecha: date = field(default_factory=date.today)
    borrador: bool = False
    version: int = 1


class Servicio:
    def __init__(self, db: SecureDB, usuario: S.Usuario):
        self.db, self.u = db, usuario
        self.bit = S.Bitacora(db)

    # ------------------------------------------------------------------ util
    def _log(self, accion, entidad="", eid=None, detalle=""):
        self.bit.registrar(self.u.usuario, accion, entidad, eid, detalle)

    def _proceso(self, pid) -> dict:
        p = self.db.one("SELECT * FROM procesos WHERE id=?", (pid,))
        if not p:
            raise ValidacionError("Proceso inexistente")
        return p

    def _editable(self, pid):
        self.u.exigir("proceso.editar")
        if self._proceso(pid)["estado"] == "CERRADO":
            raise ValidacionError("El proceso está CERRADO (informe emitido). Un Responsable debe reabrirlo con justificación.")

    def _proponente(self, prop_id) -> dict:
        r = self.db.one("SELECT * FROM proponentes WHERE id=?", (prop_id,))
        if not r:
            raise ValidacionError("Proponente inexistente")
        return r

    # ------------------------------------------------------------------ Paso 1: proceso
    def listar_procesos(self) -> list:
        self.u.exigir("proceso.ver")
        return self.db.query("SELECT id,cuce,objeto,modelo,metodo,estado,creado FROM procesos ORDER BY id DESC")

    def obtener_proceso(self, pid) -> dict:
        self.u.exigir("proceso.ver")
        return self._proceso(pid)

    def crear_proceso(self, d: dict) -> int:
        self.u.exigir("proceso.crear")
        cuce = (d.get("cuce") or "").strip()
        if not RX_CUCE.match(cuce):
            raise ValidacionError("CUCE inválido. Formato: 00-0000-00-0000000-0-0 (ej. 24-0123-00-1234567-1-1).")
        modelo = C.get_modelo(d["modelo"])
        metodo, forma = d["metodo"], d["forma_adjudicacion"]
        if metodo not in modelo.metodos:
            raise ValidacionError(f"El método «{C.METODOS.get(metodo, metodo)}» no corresponde al modelo «{modelo.nombre}».")
        if forma not in modelo.formas_adj:
            raise ValidacionError(f"La forma de adjudicación «{C.FORMAS_ADJ.get(forma, forma)}» no corresponde al modelo «{modelo.nombre}».")
        pr = D(d["precio_referencial"])
        if pr <= 0:
            raise ValidacionError("El Precio Referencial debe ser mayor a cero.")
        if modelo.cuantia_min is not None and not (modelo.cuantia_min < pr <= modelo.cuantia_max):
            raise ValidacionError(f"{modelo.nombre}: la cuantía ANPE es mayor a Bs{modelo.cuantia_min:,.0f} y hasta Bs{modelo.cuantia_max:,.0f}.")
        if not (d.get("entidad") or "").strip() or not (d.get("objeto") or "").strip():
            raise ValidacionError("Entidad convocante y objeto son obligatorios.")
        if self.db.one("SELECT 1 x FROM procesos WHERE cuce=?", (cuce,)):
            raise ValidacionError("Ya existe un proceso con ese CUCE.")
        forms = [f.__dict__ for f in modelo.formularios]
        with self.db.transaccion():
            pid = self.db.execute(
                """INSERT INTO procesos(cuce,entidad,objeto,modelo,variante,metodo,forma_adjudicacion,precio_referencial,
                   plazo_referencial,rpa,rpa_cargo,cite,unidad_solicitante,formularios_json,creado_por)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (cuce, d["entidad"].strip(), d["objeto"].strip(), modelo.clave, d.get("variante", ""), metodo, forma, float(pr),
                 d.get("plazo_referencial", ""), d.get("rpa", ""), d.get("rpa_cargo", ""), d.get("cite", ""),
                 d.get("unidad_solicitante", ""), json.dumps(forms, default=list), self.u.usuario))
            self._log("PROCESO_CREADO", "procesos", pid, f"{cuce} · {modelo.nombre}")
        return pid

    def actualizar_proceso(self, pid, d: dict):
        self._editable(pid)
        campos = ["entidad", "objeto", "plazo_referencial", "rpa", "rpa_cargo", "cite", "unidad_solicitante", "variante",
                  "garantia_exceptuada", "precio_referencial", "metodo", "forma_adjudicacion"]
        sets, vals = [], []
        for k in campos:
            if k in d:
                sets.append(f"{k}=?")
                vals.append(d[k])
        if "metodo" in d and d["metodo"] not in C.get_modelo(self._proceso(pid)["modelo"]).metodos:
            raise ValidacionError("Método no válido para el modelo del proceso.")
        if sets:
            with self.db.transaccion():
                self.db.execute(f"UPDATE procesos SET {','.join(sets)}, actualizado=datetime('now','localtime') WHERE id=?", (*vals, pid))
                self._log("PROCESO_ACTUALIZADO", "procesos", pid, ", ".join(sorted(d)))

    def guardar_margenes(self, pid, factores: dict, confirmado: bool):
        self._editable(pid)
        for k, v in factores.items():
            if k not in C.MARGENES or not (Decimal("0.01") <= D(v) <= Decimal("1")):
                raise ValidacionError(f"Factor inválido para {k}: use un valor entre 0,01 y 1,00.")
        with self.db.transaccion():
            self.db.execute("UPDATE procesos SET margenes_json=?, margenes_confirmados=? WHERE id=?",
                            (json.dumps({k: str(D(v)) for k, v in factores.items()}), 1 if confirmado else 0, pid))
            self._log("MARGENES_CONFIRMADOS", "procesos", pid, json.dumps({k: str(v) for k, v in factores.items()}))

    # --- formularios exigidos (editable por proceso)
    def formularios(self, pid) -> list:
        p = self._proceso(pid)
        if p["formularios_json"]:
            out = []
            for d in json.loads(p["formularios_json"]):
                for k in ("aplica", "metodos"):
                    if d.get(k) is not None:
                        d[k] = tuple(d[k])
                out.append(C.Formulario(**d))
            return out
        return list(C.get_modelo(p["modelo"]).formularios)

    def guardar_formularios(self, pid, formularios: list):
        self._editable(pid)
        with self.db.transaccion():
            self.db.execute("UPDATE procesos SET formularios_json=? WHERE id=?", (json.dumps([f.__dict__ for f in formularios], default=list), pid))
            self._log("FORMULARIOS_EDITADOS", "procesos", pid, ", ".join(f.codigo for f in formularios))

    # --- actividades previas
    def guardar_actividad(self, pid, tipo, fecha, hora, estado, observaciones):
        self._editable(pid)
        if tipo not in C.TIPOS_ACTIVIDAD_PREVIA:
            raise ValidacionError("Tipo de actividad inválido")
        if estado not in ("REALIZADA", "NO_CORRESPONDE"):
            raise ValidacionError("Estado: REALIZADA o NO_CORRESPONDE")
        if not (observaciones or "").strip():
            raise ValidacionError(f"{C.ACTIVIDADES_LABEL[tipo]}: las observaciones / resumen de aclaraciones son obligatorios "
                                  "(si no corresponde, indique el motivo).")
        if estado == "REALIZADA":
            try:
                datetime.strptime(fecha, "%d/%m/%Y")
                datetime.strptime(hora, "%H:%M")
            except (ValueError, TypeError):
                raise ValidacionError(f"{C.ACTIVIDADES_LABEL[tipo]}: fecha (dd/mm/aaaa) y hora (hh:mm) son obligatorias cuando fue realizada.")
        with self.db.transaccion():
            self.db.execute(
                """INSERT INTO actividades_previas(proceso_id,tipo,fecha,hora,estado,observaciones) VALUES (?,?,?,?,?,?)
                   ON CONFLICT(proceso_id,tipo) DO UPDATE SET fecha=excluded.fecha,hora=excluded.hora,estado=excluded.estado,observaciones=excluded.observaciones""",
                (pid, tipo, fecha or "", hora or "", estado, observaciones.strip()))
            self._log("ACTIVIDAD_PREVIA", "procesos", pid, f"{tipo}: {estado}")

    def actividades(self, pid) -> list:
        filas = {r["tipo"]: r for r in self.db.query("SELECT * FROM actividades_previas WHERE proceso_id=?", (pid,))}
        return [filas.get(t, {"tipo": t, "fecha": "", "hora": "", "estado": "", "observaciones": ""}) for t in C.TIPOS_ACTIVIDAD_PREVIA]

    def actividades_completas(self, pid) -> bool:
        return all(a["estado"] for a in self.actividades(pid))

    def guardar_cronograma(self, pid, filas: list):
        self._editable(pid)
        with self.db.transaccion():
            self.db.execute("DELETE FROM cronograma WHERE proceso_id=?", (pid,))
            for a, f, h in filas:
                self.db.execute("INSERT INTO cronograma(proceso_id,actividad,fecha,hora) VALUES (?,?,?,?)", (pid, a, f, h))

    # --- unidades (ítems / lotes ...)
    def unidades(self, pid) -> list:
        return self.db.query("SELECT * FROM unidades WHERE proceso_id=? ORDER BY id", (pid,))

    def guardar_unidades(self, pid, filas: list):
        """filas: [{'codigo','descripcion','cantidad','unidad_medida','precio_referencial'}] (reemplaza; conserva ids por código)."""
        self._editable(pid)
        p = self._proceso(pid)
        if p["forma_adjudicacion"] == C.TOTAL:
            raise ValidacionError("La adjudicación es por el Total: no se definen ítems/lotes.")
        existentes = {u["codigo"]: u["id"] for u in self.unidades(pid)}
        with self.db.transaccion():
            nuevos = set()
            for f in filas:
                if D(f["precio_referencial"]) <= 0:
                    raise ValidacionError(f"Ítem {f['codigo']}: precio referencial inválido.")
                if f["codigo"] in existentes:
                    self.db.execute("UPDATE unidades SET descripcion=?,cantidad=?,unidad_medida=?,precio_referencial=? WHERE id=?",
                                    (f["descripcion"], float(D(f.get("cantidad", 1))), f.get("unidad_medida", ""), float(D(f["precio_referencial"])), existentes[f["codigo"]]))
                else:
                    self.db.execute("INSERT INTO unidades(proceso_id,codigo,descripcion,cantidad,unidad_medida,precio_referencial) VALUES (?,?,?,?,?,?)",
                                    (pid, f["codigo"], f["descripcion"], float(D(f.get("cantidad", 1))), f.get("unidad_medida", ""), float(D(f["precio_referencial"]))))
                nuevos.add(f["codigo"])
            for cod, uid in existentes.items():
                if cod not in nuevos:
                    self.db.execute("DELETE FROM unidades WHERE id=?", (uid,))
            total = self.db.one("SELECT SUM(precio_referencial) s FROM unidades WHERE proceso_id=?", (pid,))["s"] or 0
            self._log("UNIDADES_GUARDADAS", "procesos", pid, f"{len(filas)} unidades; suma ref. Bs {total:,.2f}")

    # --- requisitos (EE.TT./TDR, C-2, criterios)
    def requisitos(self, pid) -> list:
        return self.db.query("SELECT * FROM requisitos WHERE proceso_id=? ORDER BY id", (pid,))

    def guardar_requisito(self, pid, d: dict) -> int:
        self._editable(pid)
        if d.get("tipo", "CUMPLE") not in ("CUMPLE", "PUNTAJE"):
            raise ValidacionError("Tipo de requisito inválido")
        with self.db.transaccion():
            if d.get("id"):
                self.db.execute("UPDATE requisitos SET codigo=?,descripcion=?,tipo=?,puntaje_max=?,obligatorio=?,unidad_id=? WHERE id=? AND proceso_id=?",
                                (d["codigo"], d["descripcion"], d.get("tipo", "CUMPLE"), float(D(d.get("puntaje_max", 0))), 1 if d.get("obligatorio", True) else 0,
                                 d.get("unidad_id"), d["id"], pid))
                rid = d["id"]
            else:
                rid = self.db.execute("INSERT INTO requisitos(proceso_id,unidad_id,codigo,descripcion,tipo,puntaje_max,obligatorio,origen) VALUES (?,?,?,?,?,?,?,?)",
                                      (pid, d.get("unidad_id"), d["codigo"], d["descripcion"], d.get("tipo", "CUMPLE"), float(D(d.get("puntaje_max", 0))),
                                       1 if d.get("obligatorio", True) else 0, d.get("origen", "MANUAL")))
            self._log("REQUISITO_GUARDADO", "requisitos", rid, d["codigo"])
        return rid

    def eliminar_requisito(self, pid, rid):
        self._editable(pid)
        with self.db.transaccion():
            self.db.execute("DELETE FROM requisitos WHERE id=? AND proceso_id=?", (rid, pid))
            self._log("REQUISITO_ELIMINADO", "requisitos", rid)

    # --- DBC en PDF
    def cargar_dbc(self, pid, ruta, ocr="auto", progreso=None) -> DBCInfo:
        self._editable(pid)
        doc = extraer_pdf(ruta, ocr, progreso)
        info = analizar_dbc(doc)
        with self.db.transaccion():
            self.db.execute("DELETE FROM documentos WHERE proceso_id=? AND tipo='DBC'", (pid,))
            self.db.execute(
                "INSERT INTO documentos(proceso_id,tipo,nombre_archivo,ruta,sha256,paginas,ocr_usado,firmas_json,advertencias_json,texto_z) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (pid, "DBC", Path(ruta).name, str(ruta), doc.sha256, len(doc.paginas), int(doc.usa_ocr), json.dumps(doc.firmas),
                 json.dumps(info.advertencias), zlib.compress(doc.texto_plano.encode("utf-8"))))
            self._log("DBC_CARGADO", "procesos", pid, f"{Path(ruta).name} sha256={doc.sha256[:16]}…")
        return info

    def aplicar_dbc(self, pid, info: DBCInfo, requisitos=True, c2=True, cronograma=True, reemplazar=True):
        self._editable(pid)
        with self.db.transaccion():
            if reemplazar:
                self.db.execute("DELETE FROM requisitos WHERE proceso_id=? AND origen='DBC'", (pid,))
            if requisitos:
                for i, r in enumerate(info.requisitos, 1):
                    self.db.execute("INSERT INTO requisitos(proceso_id,codigo,descripcion,tipo,puntaje_max,obligatorio,origen) VALUES (?,?,?,?,?,?,?)",
                                    (pid, str(r.codigo or i), r.descripcion, "CUMPLE", 0, 1, "DBC"))
            if c2:
                for r in info.criterios_c2:
                    self.db.execute("INSERT INTO requisitos(proceso_id,codigo,descripcion,tipo,puntaje_max,obligatorio,origen) VALUES (?,?,?,?,?,?,?)",
                                    (pid, r.codigo, r.descripcion, "PUNTAJE", r.puntaje_max, 0, "DBC"))
            if cronograma and info.cronograma:
                self.db.execute("DELETE FROM cronograma WHERE proceso_id=?", (pid,))
                for a, f, h in info.cronograma:
                    self.db.execute("INSERT INTO cronograma(proceso_id,actividad,fecha,hora) VALUES (?,?,?,?)", (pid, a, f, h))
            self._log("DBC_APLICADO", "procesos", pid, f"{len(info.requisitos)} EE.TT., {len(info.criterios_c2)} criterios C-2")

    # ------------------------------------------------------------------ Paso 2: proponentes y V-1
    def proponentes(self, pid) -> list:
        return self.db.query("SELECT * FROM proponentes WHERE proceso_id=? ORDER BY orden", (pid,))

    def agregar_proponente(self, pid, nombre, tipo, nit="", representante="") -> int:
        self._editable(pid)
        if tipo not in C.TIPOS_PROPONENTE:
            raise ValidacionError("Tipo de proponente inválido")
        if not nombre.strip():
            raise ValidacionError("El nombre del proponente es obligatorio")
        pr = self._proceso(pid)
        with self.db.transaccion():
            orden = (self.db.one("SELECT COALESCE(MAX(orden),0)+1 n FROM proponentes WHERE proceso_id=?", (pid,)))["n"]
            ahora = datetime.now()
            prop = self.db.execute(
                "INSERT INTO proponentes(proceso_id,nombre,nit,tipo,orden,representante,fecha_recepcion,hora_recepcion) VALUES (?,?,?,?,?,?,?,?)",
                (pid, nombre.strip(), nit, tipo, orden, representante, ahora.strftime("%d/%m/%Y"), ahora.strftime("%H:%M")))
            self.db.execute("INSERT INTO garantias(proponente_id) VALUES (?)", (prop,))
            self._sembrar_v1(prop, pr, tipo)
            self._log("PROPONENTE_AGREGADO", "proponentes", prop, nombre)
        return prop

    def _sembrar_v1(self, prop_id, pr: dict, tipo: str):
        modelo = C.get_modelo(pr["modelo"])
        for f in C.formularios_aplicables(modelo, tipo, pr["metodo"], self.formularios(pr["id"])):
            self.db.execute("INSERT OR IGNORE INTO verificacion_v1(proponente_id,codigo,firma) VALUES (?,?,?)", (prop_id, f.codigo, "NINGUNA" if f.firma else "NO_APLICA"))
        for de in modelo.docs_especificos:
            if de.aplica is None or tipo in de.aplica:
                self.db.execute("INSERT OR IGNORE INTO verificacion_v1(proponente_id,codigo,firma) VALUES (?,?,'NO_APLICA')", (prop_id, de.codigo))

    def actualizar_proponente(self, prop_id, **campos):
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        permitidos = {"nombre", "nit", "rupe", "representante", "dj_cumple", "borrones", "alternativas", "subsanacion_vencida", "plazo_ofertado", "tipo",
                      "fecha_recepcion", "hora_recepcion"}
        sets, vals = [], []
        for k, v in campos.items():
            if k not in permitidos and k not in ("errores", "preferencias"):
                raise ValidacionError(f"Campo no editable: {k}")
            if k == "errores":
                sets.append("errores_json=?")
                vals.append(json.dumps(list(v)))
            elif k == "preferencias":
                sets.append("preferencias_json=?")
                vals.append(json.dumps(sorted(v)))
            else:
                sets.append(f"{k}=?")
                vals.append(int(v) if isinstance(v, bool) else v)
        with self.db.transaccion():
            self.db.execute(f"UPDATE proponentes SET {','.join(sets)} WHERE id=?", (*vals, prop_id))
            if "tipo" in campos:
                self._sembrar_v1(prop_id, self._proceso(pr["proceso_id"]), campos["tipo"])
            self._log("PROPONENTE_ACTUALIZADO", "proponentes", prop_id, ", ".join(f"{k}={v}" for k, v in campos.items()))

    def eliminar_proponente(self, prop_id):
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        with self.db.transaccion():
            self.db.execute("DELETE FROM proponentes WHERE id=?", (prop_id,))
            self._log("PROPONENTE_ELIMINADO", "proponentes", prop_id, pr["nombre"])

    def v1(self, prop_id) -> list:
        pr = self._proponente(prop_id)
        proc = self._proceso(pr["proceso_id"])
        modelo = C.get_modelo(proc["modelo"])
        filas = {r["codigo"]: r for r in self.db.query("SELECT * FROM verificacion_v1 WHERE proponente_id=?", (prop_id,))}
        out = []
        for f in C.formularios_aplicables(modelo, pr["tipo"], proc["metodo"], self.formularios(proc["id"])):
            r = filas.get(f.codigo) or {"presento": 0, "firma": "NINGUNA", "vigente": 1, "subsanado": 0, "observacion": "", "pagina": None}
            out.append({**r, "codigo": f.codigo, "nombre": f.nombre, "requiere_firma": f.firma, "obligatorio": f.obligatorio, "subsanable": f.subsanable, "especifico": False})
        for de in modelo.docs_especificos:
            if de.aplica is None or pr["tipo"] in de.aplica:
                r = filas.get(de.codigo) or {"presento": 0, "firma": "NO_APLICA", "vigente": 1, "subsanado": 0, "observacion": "", "pagina": None}
                out.append({**r, "codigo": de.codigo, "nombre": de.nombre, "requiere_firma": False, "obligatorio": True, "subsanable": de.subsanable, "especifico": True, "vigencia": de.vigencia})
        return out

    def guardar_v1(self, prop_id, codigo, presento=None, firma=None, vigente=None, subsanado=None, observacion=None):
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        if firma is not None and firma not in ("DIGITAL", "ESCANEADA", "NINGUNA", "NO_APLICA"):
            raise ValidacionError("Firma inválida")
        with self.db.transaccion():
            self.db.execute("INSERT OR IGNORE INTO verificacion_v1(proponente_id,codigo) VALUES (?,?)", (prop_id, codigo))
            for col, val in (("presento", presento), ("firma", firma), ("vigente", vigente), ("subsanado", subsanado), ("observacion", observacion)):
                if val is not None:
                    self.db.execute(f"UPDATE verificacion_v1 SET {col}=? WHERE proponente_id=? AND codigo=?", (int(val) if isinstance(val, bool) else val, prop_id, codigo))
            self._log("V1_ACTUALIZADO", "proponentes", prop_id, f"{codigo}: presento={presento} firma={firma} vig={vigente} subs={subsanado}")

    def garantia(self, prop_id) -> dict:
        return self.db.one("SELECT * FROM garantias WHERE proponente_id=?", (prop_id,)) or {"presentada": 0, "monto": 0, "vigente": 1, "tipo": "", "emisor": "", "observacion": ""}

    def guardar_garantia(self, prop_id, presentada, monto, vigente=True, tipo="", emisor="", observacion=""):
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        with self.db.transaccion():
            self.db.execute("""INSERT INTO garantias(proponente_id,presentada,monto,vigente,tipo,emisor,observacion) VALUES (?,?,?,?,?,?,?)
                ON CONFLICT(proponente_id) DO UPDATE SET presentada=excluded.presentada,monto=excluded.monto,vigente=excluded.vigente,
                tipo=excluded.tipo,emisor=excluded.emisor,observacion=excluded.observacion""",
                            (prop_id, int(presentada), float(D(monto)), int(vigente), tipo, emisor, observacion))
            self._log("GARANTIA_ACTUALIZADA", "proponentes", prop_id, f"presentada={presentada} monto={monto}")

    def garantia_exigida(self, pid, prop_id) -> tuple:
        cfg, props, *_ = self.construir_entrada(pid)
        p = next(x for x in props if x.id == prop_id)
        return E.garantia_exigida(cfg, p)

    def set_override(self, prop_id, estado, justificacion):
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        self.u.exigir("evaluar")
        if estado not in (None, "", E.CONTINUA, E.DESCALIFICA):
            raise ValidacionError("Estado inválido")
        if estado and len((justificacion or "").strip()) < 15:
            raise ValidacionError("La decisión manual requiere una justificación motivada (mínimo 15 caracteres).")
        with self.db.transaccion():
            self.db.execute("UPDATE proponentes SET override_estado=?, override_just=? WHERE id=?", (estado or None, justificacion if estado else None, prop_id))
            self._log("OVERRIDE_PRELIMINAR", "proponentes", prop_id, f"{estado or 'QUITADO'}: {justificacion}")

    # --- PDF de propuestas
    def importar_propuesta(self, prop_id, ruta, ocr="auto", progreso=None, autocompletar=True) -> PropuestaInfo:
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        proc = self._proceso(pr["proceso_id"])
        modelo = C.get_modelo(proc["modelo"])
        doc = extraer_pdf(ruta, ocr, progreso)
        info = analizar_propuesta(doc, modelo)
        with self.db.transaccion():
            self.db.execute(
                "INSERT INTO documentos(proceso_id,proponente_id,tipo,nombre_archivo,ruta,sha256,paginas,ocr_usado,firmas_json,advertencias_json,texto_z,tablas_z) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (proc["id"], prop_id, "PROPUESTA", Path(ruta).name, str(ruta), doc.sha256, len(doc.paginas), int(doc.usa_ocr), json.dumps(doc.firmas),
                 json.dumps(info.advertencias), zlib.compress(doc.texto_plano.encode("utf-8")),
                 zlib.compress(json.dumps([t for p in doc.paginas for t in p.tablas]).encode("utf-8"))))
            if autocompletar:
                for cod, pag in {**info.formularios, **info.documentos_especificos}.items():
                    if self.db.one("SELECT 1 x FROM verificacion_v1 WHERE proponente_id=? AND codigo=?", (prop_id, cod)):
                        firma = "DIGITAL" if info.firma_digital else None
                        self.db.execute("UPDATE verificacion_v1 SET presento=1, pagina=? WHERE proponente_id=? AND codigo=?", (pag, prop_id, cod))
                        if firma:
                            self.db.execute("UPDATE verificacion_v1 SET firma='DIGITAL' WHERE proponente_id=? AND codigo=? AND firma='NINGUNA'", (prop_id, cod))
                self._marcar_por_nombre(prop_id, Path(ruta).name)
                if info.nit and not pr["nit"]:
                    self.db.execute("UPDATE proponentes SET nit=? WHERE id=?", (info.nit, prop_id))
                if info.plazo and not pr["plazo_ofertado"]:
                    self.db.execute("UPDATE proponentes SET plazo_ofertado=? WHERE id=?", (info.plazo, prop_id))
                if info.lineas and proc["forma_adjudicacion"] == C.TOTAL and not self.ofertas(prop_id):
                    for l in info.lineas:
                        self.db.execute("INSERT INTO ofertas(proponente_id,unidad_id,descripcion,cantidad,precio_unitario,total) VALUES (?,?,?,?,?,?)",
                                        (prop_id, None, l.descripcion, l.cantidad, l.precio_unitario, l.total))
                if proc["forma_adjudicacion"] == C.TOTAL and (info.total_numeral is not None or info.total_literal is not None):
                    self.db.execute("""INSERT INTO totales_declarados(proponente_id,unidad_id,numeral,literal,literal_texto) VALUES (?,0,?,?,?)
                        ON CONFLICT(proponente_id,unidad_id) DO UPDATE SET numeral=excluded.numeral,literal=excluded.literal,literal_texto=excluded.literal_texto""",
                                    (prop_id, info.total_numeral, info.total_literal, info.literal_texto))
            self._log("PROPUESTA_CARGADA", "proponentes", prop_id, f"{Path(ruta).name} sha256={doc.sha256[:16]}…")
        return info

    _RX_FORM = re.compile(r"(?<![A-Z0-9])([ABCDE])\s*[-_.]?\s*(\d{1,2})\s*([a-d])?(?![A-Z0-9])", re.I)

    def _marcar_por_nombre(self, prop_id, nombre_archivo):
        """Si el nombre del archivo identifica un formulario (p. ej. «FormularioA-5 Supervisor») y el V-1 aún no lo
        tiene marcado, lo marca como PRESENTADO con la observación «detectado por nombre de archivo» (la Comisión verifica)."""
        base = re.sub(r"(?i)formulario|form\.?", " ", Path(nombre_archivo).stem)
        for m in self._RX_FORM.finditer(base):
            cod = f"{m.group(1).upper()}-{int(m.group(2))}" + (m.group(3).lower() if m.group(3) else "")
            fila = self.db.one("SELECT presento FROM verificacion_v1 WHERE proponente_id=? AND codigo=?", (prop_id, cod))
            if not fila:
                fila = self.db.one("SELECT presento, codigo FROM verificacion_v1 WHERE proponente_id=? AND codigo LIKE ? LIMIT 1", (prop_id, cod + "%"))
                if fila:
                    cod = fila["codigo"]
            if fila and not fila["presento"]:
                self.db.execute("UPDATE verificacion_v1 SET presento=1, observacion=? WHERE proponente_id=? AND codigo=?",
                                (f"Detectado por nombre de archivo «{nombre_archivo}»: verifique contenido y firma", prop_id, cod))

    # ------------------------------------------------------------ carga por carpetas
    @staticmethod
    def _listar_pdfs(carpeta) -> tuple:
        """(pdfs, otros): recorre la carpeta y TODAS sus subcarpetas con rutas largas de Windows."""
        pdfs, otros = [], []
        for base, dirs, files in os.walk(ruta_larga(carpeta)):
            dirs.sort()
            for f in sorted(files):
                ruta = os.path.join(base, f)
                if f.lower().endswith(".pdf"):
                    pdfs.append(ruta)
                elif f.lower().endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff", ".docx", ".xlsx", ".doc", ".xls")):
                    otros.append(ruta)
        return pdfs, otros

    def explorar_carpeta(self, raiz) -> list:
        """Vista previa de la carga masiva: [(nombre_proponente, [pdfs], [otros])]. Cada SUBCARPETA de primer nivel es un proponente
        (con todo lo que contenga, a cualquier profundidad); cada PDF suelto en la raíz es un proponente."""
        raiz_l = ruta_larga(raiz)
        grupos = []
        with os.scandir(raiz_l) as it:
            entradas = sorted(it, key=lambda e: e.name.lower())
        for e in entradas:
            if e.is_dir():
                pdfs, otros = self._listar_pdfs(e.path)
                if pdfs:
                    grupos.append((e.name.strip(), pdfs, otros))
            elif e.name.lower().endswith(".pdf"):
                grupos.append((Path(e.name).stem, [e.path], []))
        return grupos

    def importar_masivo(self, pid, rutas: list, ocr="auto", progreso=None, mensaje=None) -> list:
        """rutas: carpetas (cada subcarpeta = un proponente) y/o PDF sueltos (cada uno = un proponente).
        Un archivo defectuoso NO detiene la carga: queda como advertencia. Devuelve [(prop_id, nombre, [advertencias])]."""
        self._editable(pid)
        grupos: list = []
        for r in rutas:
            if os.path.isdir(ruta_larga(r)):
                grupos += [(n, p) for n, p, _o in self.explorar_carpeta(r)]
            elif str(r).lower().endswith(".pdf"):
                grupos.append((Path(r).stem, [str(r)]))
        res = []
        tipos = C.get_modelo(self._proceso(pid)["modelo"]).tipos_para(self._proceso(pid)["variante"])
        for nombre, pdfs in grupos:
            prop = self.agregar_proponente(pid, nombre, tipos[0])
            avis, info0 = self._cargar_archivos(prop, pdfs, ocr, progreso, mensaje, nombre)
            if info0 and info0.nombre:
                self.actualizar_proponente(prop, nombre=info0.nombre)
            if info0 and info0.tipo_sugerido in tipos:
                self.actualizar_proponente(prop, tipo=info0.tipo_sugerido)
            res.append((prop, info0.nombre if info0 and info0.nombre else nombre, avis))
            if avis and avis[-1] == "CANCELADO":
                break
        return res

    def importar_carpeta_proponente(self, prop_id, carpeta, ocr="auto", progreso=None, mensaje=None) -> list:
        """Carga TODOS los PDF de una carpeta (y sus subcarpetas) en un proponente ya existente."""
        pdfs, otros = self._listar_pdfs(carpeta)
        avis, _ = self._cargar_archivos(prop_id, pdfs, ocr, progreso, mensaje, self._proponente(prop_id)["nombre"])
        avis += [f"{os.path.basename(o)}: archivo no PDF, no se analiza (revíselo manualmente)" for o in otros]
        return avis

    def _cargar_archivos(self, prop, pdfs, ocr, progreso, mensaje, etiqueta):
        avis, info0 = [], None
        for k, f in enumerate(pdfs, 1):
            nombre_f = os.path.basename(f)
            try:
                if mensaje:
                    mensaje(f"{etiqueta}\nArchivo {k} de {len(pdfs)}: {nombre_f}")
                info = self.importar_propuesta(prop, f, ocr, progreso)
            except Cancelado:
                avis.append("CANCELADO")
                break
            except Exception as e:  # un PDF dañado/cifrado/ilegible no debe abortar la carga completa
                log.warning("No se pudo leer %s: %s", f, e)
                avis.append(f"{nombre_f}: NO SE PUDO LEER ({type(e).__name__}: {e})")
                continue
            avis += [f"{nombre_f}: {a}" for a in info.advertencias]
            info0 = info0 or info
        return avis, info0

    def texto_propuesta(self, prop_id) -> str:
        txt = []
        for r in self.db.query("SELECT texto_z FROM documentos WHERE proponente_id=? AND tipo='PROPUESTA'", (prop_id,)):
            if r["texto_z"]:
                txt.append(zlib.decompress(r["texto_z"]).decode("utf-8"))
        return "\n".join(txt)

    def documentos(self, pid) -> list:
        return self.db.query("SELECT id,proponente_id,tipo,nombre_archivo,sha256,paginas,ocr_usado,firmas_json,advertencias_json,cargado FROM documentos WHERE proceso_id=? ORDER BY id", (pid,))

    # --- ofertas
    def ofertas(self, prop_id) -> list:
        return self.db.query("SELECT * FROM ofertas WHERE proponente_id=? ORDER BY id", (prop_id,))

    def guardar_ofertas(self, prop_id, lineas: list, totales: dict | None = None):
        """lineas: [{'unidad_id'|None,'descripcion','cantidad','precio_unitario','total'}]
        totales: {unidad_id(0=total): {'numeral','literal'|None,'literal_texto'}}"""
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        with self.db.transaccion():
            self.db.execute("DELETE FROM ofertas WHERE proponente_id=?", (prop_id,))
            for l in lineas:
                self.db.execute("INSERT INTO ofertas(proponente_id,unidad_id,descripcion,cantidad,precio_unitario,total) VALUES (?,?,?,?,?,?)",
                                (prop_id, l.get("unidad_id") or None, l.get("descripcion", ""),
                                 None if l.get("cantidad") in (None, "") else float(D(l["cantidad"])),
                                 None if l.get("precio_unitario") in (None, "") else float(D(l["precio_unitario"])),
                                 None if l.get("total") in (None, "") else float(D(l["total"]))))
            if totales is not None:
                self.db.execute("DELETE FROM totales_declarados WHERE proponente_id=?", (prop_id,))
                for uid, t in totales.items():
                    lit = t.get("literal")
                    if lit in (None, "") and t.get("literal_texto"):
                        v = literal_a_numero(t["literal_texto"])
                        lit = float(v) if v is not None else None
                    self.db.execute("INSERT INTO totales_declarados(proponente_id,unidad_id,numeral,literal,literal_texto) VALUES (?,?,?,?,?)",
                                    (prop_id, uid or 0, None if t.get("numeral") in (None, "") else float(D(t["numeral"])),
                                     None if lit in (None, "") else float(D(lit)), t.get("literal_texto", "")))
            self._log("OFERTA_GUARDADA", "proponentes", prop_id, f"{len(lineas)} líneas")

    def totales(self, prop_id) -> dict:
        return {r["unidad_id"]: r for r in self.db.query("SELECT * FROM totales_declarados WHERE proponente_id=?", (prop_id,))}

    # --- técnica
    def tecnica(self, prop_id) -> dict:
        return {r["requisito_id"]: r for r in self.db.query("SELECT * FROM evaluacion_tecnica WHERE proponente_id=?", (prop_id,))}

    def guardar_tecnica(self, prop_id, requisito_id, resultado, puntaje=0, mejora=False, observacion="", ofertado=None):
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        self.u.exigir("evaluar")
        if resultado not in ("CUMPLE", "NO CUMPLE", "PENDIENTE"):
            raise ValidacionError("Resultado inválido")
        req = self.db.one("SELECT * FROM requisitos WHERE id=? AND proceso_id=?", (requisito_id, pr["proceso_id"]))
        if not req:
            raise ValidacionError("Requisito inexistente")
        if req["tipo"] == "PUNTAJE" and D(puntaje) > D(req["puntaje_max"]):
            raise ValidacionError(f"El puntaje ({puntaje}) excede el máximo del criterio ({req['puntaje_max']}).")
        with self.db.transaccion():
            self.db.execute("""INSERT INTO evaluacion_tecnica(proponente_id,requisito_id,resultado,puntaje,mejora,observacion,ofertado,evaluado_por)
                VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(proponente_id,requisito_id) DO UPDATE SET resultado=excluded.resultado,puntaje=excluded.puntaje,
                mejora=excluded.mejora,observacion=excluded.observacion,ofertado=COALESCE(excluded.ofertado,ofertado),evaluado_por=excluded.evaluado_por""",
                            (prop_id, requisito_id, resultado, float(D(puntaje)), int(mejora), observacion, ofertado, self.u.usuario))
            self._log("TECNICA_EVALUADA", "proponentes", prop_id, f"req {req['codigo']}: {resultado} {puntaje}")

    def sugerir_tecnica(self, prop_id) -> dict:
        """Cruce automático EE.TT. ↔ propuesta. Guarda SUGERENCIAS (no decide)."""
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        texto = self.texto_propuesta(prop_id)
        if not texto.strip():
            raise ValidacionError("El proponente no tiene propuesta PDF cargada.")
        todos = self.requisitos(pr["proceso_id"])
        reqs = [(r["id"], r["descripcion"]) for r in todos]
        solo_cumple = {r["id"] for r in todos if r["tipo"] == "CUMPLE"}  # la «mejora técnica» solo aplica a CUMPLE / NO CUMPLE
        sug = cruce.cruzar(reqs, texto)
        with self.db.transaccion():
            for rid, s in sug.items():
                self.db.execute("""INSERT INTO evaluacion_tecnica(proponente_id,requisito_id,sugerido,confianza,evidencia,ofertado,mejora)
                    VALUES (?,?,?,?,?,?,?) ON CONFLICT(proponente_id,requisito_id) DO UPDATE SET sugerido=excluded.sugerido,
                    confianza=excluded.confianza,evidencia=excluded.evidencia,ofertado=excluded.ofertado,mejora=excluded.mejora""",
                                (prop_id, rid, s.resultado, s.confianza, s.evidencia, s.ofertado, int(s.mejora and rid in solo_cumple)))
            self._log("CRUCE_TECNICO", "proponentes", prop_id, f"{len(sug)} requisitos analizados")
        return sug

    def aceptar_sugerencias(self, prop_id, confianza_min=0.6) -> int:
        pr = self._proponente(prop_id)
        self._editable(pr["proceso_id"])
        self.u.exigir("evaluar")
        n = 0
        with self.db.transaccion():
            for r in self.db.query("""SELECT et.*, rq.tipo, rq.puntaje_max FROM evaluacion_tecnica et JOIN requisitos rq ON rq.id=et.requisito_id
                                      WHERE et.proponente_id=? AND et.resultado='PENDIENTE' AND et.sugerido IN ('CUMPLE','NO CUMPLE') AND et.confianza>=?""",
                                   (prop_id, confianza_min)):
                self.db.execute("UPDATE evaluacion_tecnica SET resultado=?, evaluado_por=? WHERE proponente_id=? AND requisito_id=?",
                                (r["sugerido"], self.u.usuario + " (sugerencia aceptada)", prop_id, r["requisito_id"]))
                n += 1
            self._log("SUGERENCIAS_ACEPTADAS", "proponentes", prop_id, f"{n} requisitos")
        return n

    # ------------------------------------------------------------------ Motor
    def construir_entrada(self, pid):
        pr = self._proceso(pid)
        modelo = C.get_modelo(pr["modelo"])
        multi = pr["forma_adjudicacion"] != C.TOTAL
        unidades = [E.UnidadCfg(u["id"], u["codigo"], u["descripcion"], D(u["cantidad"]), D(u["precio_referencial"])) for u in self.unidades(pid)] if multi else []
        if multi and not unidades:
            raise ValidacionError("Defina los ítems/lotes del proceso (Paso 1) antes de evaluar.")
        factores = {k: D(v) for k, v in json.loads(pr["margenes_json"] or "{}").items()}
        cfg = E.ProcesoCfg(modelo, pr["metodo"], pr["forma_adjudicacion"], D(pr["precio_referencial"]), unidades, pr["variante"] or "",
                           self.formularios(pid), factores, bool(pr["margenes_confirmados"]), bool(pr["garantia_exceptuada"]),
                           plazo_referencial=pr["plazo_referencial"] or "")
        props = []
        for r in self.proponentes(pid):
            docs, subs = {}, set()
            for v in self.db.query("SELECT * FROM verificacion_v1 WHERE proponente_id=?", (r["id"],)):
                docs[v["codigo"]] = E.DocPresentado(v["codigo"], bool(v["presento"]), v["firma"], bool(v["vigente"]), v["observacion"] or "")
                if v["subsanado"]:
                    subs |= {v["codigo"], f"{v['codigo']}:firma"}
            g = self.garantia(r["id"])
            p = E.Proponente(r["id"], r["nombre"], r["tipo"], r["orden"], docs, E.GarantiaCfg(bool(g["presentada"]), D(g["monto"]), bool(g["vigente"])),
                             dj_cumple=bool(r["dj_cumple"]), borrones=bool(r["borrones"]), alternativas=bool(r["alternativas"]),
                             errores_no_subsanables=json.loads(r["errores_json"] or "[]"), preferencias=set(json.loads(r["preferencias_json"] or "[]")),
                             subsanados=subs, subsanacion_vencida=bool(r["subsanacion_vencida"]),
                             override=(r["override_estado"], r["override_just"] or "") if r["override_estado"] else None, plazo_ofertado=r["plazo_ofertado"] or "")
            for o in self.ofertas(r["id"]):
                p.ofertas.append(E.LineaOferta(o["unidad_id"] or 0, None if o["cantidad"] is None else D(o["cantidad"]),
                                               None if o["precio_unitario"] is None else D(o["precio_unitario"]),
                                               None if o["total"] is None else D(o["total"]), o["descripcion"] or ""))
            for uid, t in self.totales(r["id"]).items():
                p.totales[uid] = E.TotalDeclarado(None if t["numeral"] is None else D(t["numeral"]), None if t["literal"] is None else D(t["literal"]))
            props.append(p)
        reqs = [E.Requisito(q["id"], q["codigo"], q["descripcion"], q["tipo"], D(q["puntaje_max"]), bool(q["obligatorio"]), q["unidad_id"]) for q in self.requisitos(pid)]
        tec = {}
        for p in props:
            for rid, t in self.tecnica(p.id).items():
                tec[(p.id, rid)] = E.TecInput(t["resultado"], D(t["puntaje"]), bool(t["mejora"]), t["observacion"] or "")
        return cfg, props, reqs, tec

    def evaluar(self, pid, persistir=True) -> E.ResultadoEvaluacion:
        self.u.exigir("evaluar")
        if not self.actividades_completas(pid):
            raise ValidacionError("Complete las Actividades Administrativas Previas (Paso 1): fecha, hora, estado y observaciones de cada una.")
        cfg, props, reqs, tec = self.construir_entrada(pid)
        res = E.evaluar(cfg, props, reqs, tec)
        if persistir:
            with self.db.transaccion():
                self.db.execute("DELETE FROM resultados WHERE proceso_id=?", (pid,))
                self.db.execute("DELETE FROM decisiones WHERE proceso_id=?", (pid,))
                for f in res.resumen:
                    self.db.execute("INSERT INTO resultados VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                                    (pid, f.unidad_id, f.proponente_id, float(f.puntaje_econ), float(f.puntaje_tec),
                                     None if f.puntaje_total is None else float(f.puntaje_total), float(f.precio_ajustado), float(f.precio_ofertado), f.orden, f.estado, f.motivo))
                for d in res.decisiones:
                    self.db.execute("INSERT INTO decisiones(proceso_id,unidad_id,tipo,proponente_id,monto,plazo,causal,fundamento) VALUES (?,?,?,?,?,?,?,?)",
                                    (pid, d.unidad_id, d.tipo, d.proponente_id, None if d.monto is None else float(d.monto), d.plazo, d.causal, d.fundamento))
                self._log("EVALUACION_EJECUTADA", "procesos", pid, "; ".join(f"{d.unidad or 'Total'}: {d.tipo}" for d in res.decisiones))
        return res

    # ------------------------------------------------------------------ Informes
    def contexto_informe(self, pid, firmantes=None, fecha=None) -> ContextoInforme:
        self.u.exigir("proceso.ver")
        cfg, props, reqs, tec = self.construir_entrada(pid)
        res = E.evaluar(cfg, props, reqs, tec)
        det = {}
        for p in props:
            for rid, t in self.tecnica(p.id).items():
                det[(p.id, rid)] = {"observacion": t["observacion"], "evidencia": t["evidencia"], "mejora": bool(t["mejora"]), "ofertado": t["ofertado"]}
        extra = {r["id"]: {"nit": r["nit"], "representante": r["representante"], "fecha": r["fecha_recepcion"], "hora": r["hora_recepcion"], "rupe": r["rupe"]}
                 for r in self.proponentes(pid)}
        n = (self.db.one("SELECT COALESCE(MAX(version),0)+1 n FROM informes WHERE proceso_id=?", (pid,)))["n"]
        return ContextoInforme(self._proceso(pid), cfg, self.actividades(pid), self.db.query("SELECT * FROM cronograma WHERE proceso_id=?", (pid,)), props, extra,
                               reqs, tec, det, res, cfg.unidades_efectivas(),
                               firmantes or [(self.u.nombre, self.u.cargo or S.ROLES[self.u.rol])], fecha or date.today(),
                               borrador=not self.u.puede("informe"), version=n)

    def exportar_informes(self, pid, carpeta, firmantes=None, forzar_borrador=False) -> tuple:
        from .reports.excel import generar_xlsx
        from .reports.word import generar_docx
        if not (self.u.puede("informe") or self.u.puede("informe.borrador")):
            raise S.AccesoDenegado("Sin permiso para generar informes.")
        ctx = self.contexto_informe(pid, firmantes)
        if forzar_borrador:
            ctx.borrador = True
        pend = [d for d in ctx.res.decisiones if d.tipo == E.PENDIENTE]
        if pend and not ctx.borrador:
            raise ValidacionError("Existen evaluaciones técnicas PENDIENTES: no se puede emitir el informe final (solo borrador).")
        if not ctx.borrador and not self.actividades_completas(pid):
            raise ValidacionError("Complete las Actividades Administrativas Previas antes de emitir el informe final.")
        carpeta = Path(carpeta)
        carpeta.mkdir(parents=True, exist_ok=True)
        base = re.sub(r"[^\w-]+", "_", ctx.proceso["cuce"])
        suf = "_BORRADOR" if ctx.borrador else ""
        docx = carpeta / f"Informe_Evaluacion_{base}_v{ctx.version}{suf}.docx"
        xlsx = carpeta / f"Libro_Evaluacion_{base}_v{ctx.version}{suf}.xlsx"
        generar_docx(ctx, docx)
        generar_xlsx(ctx, xlsx)
        with self.db.transaccion():
            for tipo, ruta in (("DOCX", docx), ("XLSX", xlsx)):
                self.db.execute("INSERT INTO informes(proceso_id,version,tipo,ruta,sha256,generado_por) VALUES (?,?,?,?,?,?)",
                                (pid, ctx.version, tipo, str(ruta), sha256_archivo(ruta), self.u.usuario))
            if not ctx.borrador:
                self.db.execute("UPDATE procesos SET estado='CERRADO' WHERE id=?", (pid,))
            self._log("INFORME_GENERADO", "procesos", pid, f"v{ctx.version}{' BORRADOR' if ctx.borrador else ' FINAL'}: {docx.name}, {xlsx.name}")
        return docx, xlsx

    def reabrir(self, pid, justificacion):
        self.u.exigir("decidir")
        if len((justificacion or "").strip()) < 15:
            raise ValidacionError("Indique la justificación de la reapertura (mínimo 15 caracteres).")
        with self.db.transaccion():
            self.db.execute("UPDATE procesos SET estado='EN_PROCESO' WHERE id=?", (pid,))
            self._log("PROCESO_REABIERTO", "procesos", pid, justificacion)

    def historial_informes(self, pid) -> list:
        return self.db.query("SELECT * FROM informes WHERE proceso_id=? ORDER BY id DESC", (pid,))
