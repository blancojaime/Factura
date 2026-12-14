"""Los pasos del asistente: 1 Proceso · 2 Propuestas/V-1 · 3 Preliminar · 4 Económica y técnica · 5 Recomendación · Informes."""
from __future__ import annotations

import os

import json
from decimal import Decimal

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QProgressDialog, QPushButton, QScrollArea, QSplitter,
                             QTabWidget, QTextEdit, QVBoxLayout, QWidget, QApplication)

from ..pdf.extractor import URL_VALIDACION
from ..rules import catalogo as C
from ..rules import engine as E
from ..util.numeros import fmt
from .comun import AMBAR, GRIS, ROJO, VERDE, aviso, color_estado, combo, item, seguro, tabla

FIRMAS = [("NINGUNA", "Sin firma"), ("ESCANEADA", "Firma escaneada"), ("DIGITAL", "Firma digital (validar)"), ("NO_APLICA", "—")]


def num(v):
    """14000.0 -> '14000'; 14000.5 -> '14000.5'"""
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return "" if v is None else str(v)


class Paso(QWidget):
    def __init__(self, main):
        super().__init__()
        self.m = main

    @property
    def sv(self):
        return self.m.sv

    @property
    def pid(self):
        return self.m.pid

    @property
    def editable(self) -> bool:
        return bool(self.pid) and self.sv.u.puede("proceso.editar") and self.m.proceso["estado"] != "CERRADO"

    def refrescar(self):
        pass


def _progreso(parent, titulo):
    """Diálogo de avance con botón Cancelar. Devuelve (diálogo, cb_páginas, cb_mensaje)."""
    from ..servicios import Cancelado
    d = QProgressDialog(titulo, "Cancelar", 0, 100, parent)
    d.setWindowModality(Qt.WindowModality.WindowModal)
    d.setMinimumDuration(0)
    d.setMinimumWidth(520)
    d.setAutoClose(False)
    d.setAutoReset(False)

    def cb(i, n):
        d.setValue(int(i * 100 / max(n, 1)))
        QApplication.processEvents()
        if d.wasCanceled():
            raise Cancelado()

    def msg(t):
        d.setLabelText(t)
        d.setValue(0)
        QApplication.processEvents()
        if d.wasCanceled():
            raise Cancelado()
    return d, cb, msg


# =============================================================== Paso 1
class ActividadDialog(QDialog):
    def __init__(self, parent, act):
        super().__init__(parent)
        self.setWindowTitle(C.ACTIVIDADES_LABEL[act["tipo"]])
        self.setMinimumWidth(480)
        f = QFormLayout(self)
        self.estado = combo([("REALIZADA", "Realizada"), ("NO_CORRESPONDE", "No corresponde")], act["estado"] or "REALIZADA")
        self.fecha = QLineEdit(act["fecha"])
        self.fecha.setPlaceholderText("dd/mm/aaaa")
        self.fecha.setInputMask("00/00/0000;_")
        self.hora = QLineEdit(act["hora"])
        self.hora.setInputMask("00:00;_")
        self.obs = QPlainTextEdit(act["observaciones"])
        self.obs.setPlaceholderText("Resumen de aclaraciones / asistentes / motivo por el que no corresponde (obligatorio)")
        self.obs.setMinimumHeight(110)
        f.addRow("Estado *", self.estado)
        f.addRow("Fecha *", self.fecha)
        f.addRow("Hora *", self.hora)
        f.addRow("Observaciones / resumen *", self.obs)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def valores(self):
        return (self.fecha.text().replace("_", "").strip("/ "), self.hora.text().replace("_", "").strip(": "), self.estado.currentData(), self.obs.toPlainText().strip())


class RequisitoDialog(QDialog):
    def __init__(self, parent, d=None, unidades=()):
        super().__init__(parent)
        d = d or {"codigo": "", "descripcion": "", "tipo": "CUMPLE", "puntaje_max": 0, "obligatorio": 1, "unidad_id": None}
        self.d = d
        self.setWindowTitle("Requisito / criterio de evaluación")
        self.setMinimumWidth(560)
        f = QFormLayout(self)
        self.cod = QLineEdit(str(d["codigo"]))
        self.desc = QPlainTextEdit(d["descripcion"])
        self.desc.setMinimumHeight(90)
        self.tipo = combo([("CUMPLE", "EE.TT./TDR – CUMPLE / NO CUMPLE"), ("PUNTAJE", "Criterio con puntaje (C-2 / consultoría)")], d["tipo"])
        self.max = QDoubleSpinBox()
        self.max.setRange(0, 100)
        self.max.setValue(float(d["puntaje_max"] or 0))
        self.obl = QCheckBox("Obligatorio (NO CUMPLE ⇒ descalifica)")
        self.obl.setChecked(bool(d["obligatorio"]))
        self.uni = combo([(None, "Todos / total")] + [(u["id"], f"{u['codigo']} – {u['descripcion'][:40]}") for u in unidades], d.get("unidad_id"))
        for et, w in (("Código", self.cod), ("Descripción", self.desc), ("Tipo", self.tipo), ("Puntaje máximo", self.max), ("", self.obl), ("Aplica a", self.uni)):
            f.addRow(et, w)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def valores(self):
        return {**self.d, "codigo": self.cod.text().strip(), "descripcion": self.desc.toPlainText().strip(), "tipo": self.tipo.currentData(),
                "puntaje_max": self.max.value(), "obligatorio": self.obl.isChecked(), "unidad_id": self.uni.currentData()}


class MargenesDialog(QDialog):
    def __init__(self, parent, modelo, factores, confirmado):
        super().__init__(parent)
        self.setWindowTitle("Márgenes de preferencia del proceso")
        self.setMinimumWidth(560)
        v = QVBoxLayout(self)
        v.addWidget(aviso("Verifique cada factor en la sección de evaluación del DBC del proceso. Los factores marcados PROVISIONAL provienen de una "
                          "configuración por defecto y deben confirmarse antes de emitir el informe final."))
        self.spins = {}
        f = QFormLayout()
        if not modelo.margenes:
            v.addWidget(QLabel("Este modelo de DBC no prevé márgenes de preferencia."))
        for k in modelo.margenes:
            m = C.MARGENES[k]
            s = QDoubleSpinBox()
            s.setDecimals(2)
            s.setRange(0.01, 1.00)
            s.setSingleStep(0.01)
            s.setValue(float(factores.get(k, m.factor)))
            self.spins[k] = s
            f.addRow(f"{m.nombre}" + ("" if m.verificado else "  [PROVISIONAL]"), s)
        v.addLayout(f)
        self.conf = QCheckBox("Confirmo que los factores coinciden con el DBC del proceso")
        self.conf.setChecked(confirmado)
        v.addWidget(self.conf)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)


class FormulariosDialog(QDialog):
    def __init__(self, parent, formularios):
        super().__init__(parent)
        self.setWindowTitle("Formularios exigidos por el DBC (Formulario V-1)")
        self.resize(780, 440)
        v = QVBoxLayout(self)
        v.addWidget(aviso("La lista parte del modelo oficial. Ajústela si el DBC del proceso exige formularios distintos."))
        self.t = tabla(["Código", "Nombre", "Obligatorio", "Requiere firma", "Omisión subsanable"], [70, 380, 80, 90, 120], solo_lectura=False, seleccion_fila=True)
        self.base = formularios
        for f in formularios:
            r = self.t.rowCount()
            self.t.insertRow(r)
            self.t.setItem(r, 0, item(f.codigo, editable=True))
            self.t.setItem(r, 1, item(f.nombre, editable=True))
            for c, val in ((2, f.obligatorio), (3, f.firma), (4, f.subsanable)):
                cb = QCheckBox()
                cb.setChecked(val)
                self.t.setCellWidget(r, c, cb)
        v.addWidget(self.t)
        h = QHBoxLayout()
        b = QPushButton("Agregar formulario")
        b.clicked.connect(self._add)
        b2 = QPushButton("Quitar seleccionado")
        b2.clicked.connect(lambda: self.t.removeRow(self.t.currentRow()) if self.t.currentRow() >= 0 else None)
        h.addWidget(b)
        h.addWidget(b2)
        h.addStretch()
        v.addLayout(h)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def _add(self):
        r = self.t.rowCount()
        self.t.insertRow(r)
        self.t.setItem(r, 0, item("", editable=True))
        self.t.setItem(r, 1, item("", editable=True))
        for c, val in ((2, True), (3, False), (4, True)):
            cb = QCheckBox()
            cb.setChecked(val)
            self.t.setCellWidget(r, c, cb)

    def formularios(self):
        orig = {f.codigo: f for f in self.base}
        out = []
        for r in range(self.t.rowCount()):
            cod = self.t.item(r, 0).text().strip()
            if not cod:
                continue
            o = orig.get(cod)
            out.append(C.Formulario(cod, self.t.item(r, 1).text().strip() or cod, self.t.cellWidget(r, 2).isChecked(), self.t.cellWidget(r, 3).isChecked(),
                                    o.firma_subsanable if o else True, self.t.cellWidget(r, 4).isChecked(), o.aplica if o else None, o.metodos if o else None))
        return out


class Paso1(Paso):
    def __init__(self, main):
        super().__init__(main)
        root = QVBoxLayout(self)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        cont = QWidget()
        v = QVBoxLayout(cont)
        sc.setWidget(cont)
        root.addWidget(sc)

        g = QGroupBox("Datos del proceso (DBC)")
        f = QFormLayout(g)
        self.form1 = f
        self.l_cuce, self.l_modelo = QLabel(), QLabel()
        self.entidad, self.objeto, self.unidad_sol = QLineEdit(), QLineEdit(), QLineEdit()
        self.variante = QComboBox()
        self.metodo, self.forma = QComboBox(), QComboBox()
        self.precio = QDoubleSpinBox()
        self.precio.setRange(0, 1e12)
        self.precio.setDecimals(2)
        self.precio.setGroupSeparatorShown(True)
        self.plazo, self.rpa, self.rpa_cargo, self.cite = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.gar_ex = QCheckBox("Garantía de seriedad exceptuada por norma (justificar en el informe)")
        for et, w in (("CUCE", self.l_cuce), ("Modelo de DBC", self.l_modelo), ("Entidad convocante", self.entidad), ("Objeto de la contratación", self.objeto),
                      ("Unidad solicitante (EE.TT./TDR)", self.unidad_sol), ("Variante", self.variante), ("Método de selección y adjudicación", self.metodo),
                      ("Forma de adjudicación", self.forma), ("Precio Referencial (Bs)", self.precio), ("Plazo de entrega / ejecución", self.plazo),
                      ("RPA (nombre)", self.rpa), ("RPA (cargo)", self.rpa_cargo), ("CITE del informe", self.cite), ("", self.gar_ex)):
            f.addRow(et, w)
        v.addWidget(g)
        h = QHBoxLayout()
        for txt, fn in (("💾 Guardar datos", self.guardar), ("📄 Cargar DBC (PDF)…", self.cargar_dbc), ("% Márgenes de preferencia…", self.margenes),
                        ("☰ Formularios exigidos…", self.formularios)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        h.addStretch()
        v.addLayout(h)
        self.btns1 = h

        v.addWidget(QLabel("<b>Actividades administrativas previas</b> (obligatorio: fecha, hora, estado y observaciones; se insertan en los Antecedentes del informe)"))
        self.t_act = tabla(["Actividad", "Fecha", "Hora", "Estado", "Observaciones / resumen de aclaraciones"], [230, 90, 60, 110, 500])
        self.t_act.setMinimumHeight(170)
        self.t_act.cellDoubleClicked.connect(self.editar_actividad)
        v.addWidget(self.t_act)
        b = QPushButton("✎ Registrar / editar actividad seleccionada")
        b.clicked.connect(lambda: self.editar_actividad(self.t_act.currentRow(), 0))
        v.addWidget(b, alignment=Qt.AlignmentFlag.AlignLeft)

        self.g_uni = QGroupBox("Ítems / lotes / tramos / paquetes / ramos")
        gv = QVBoxLayout(self.g_uni)
        self.t_uni = tabla(["Código", "Descripción", "Cantidad", "Unidad", "Precio referencial (Bs)"], [70, 380, 80, 80, 140], solo_lectura=False)
        gv.addWidget(self.t_uni)
        hb = QHBoxLayout()
        for txt, fn in (("+ Agregar fila", self.add_uni), ("Quitar fila", self.del_uni), ("💾 Guardar ítems", self.guardar_unidades)):
            bb = QPushButton(txt)
            bb.clicked.connect(fn)
            hb.addWidget(bb)
        hb.addStretch()
        gv.addLayout(hb)
        v.addWidget(self.g_uni)

        v.addWidget(QLabel("<b>Especificaciones Técnicas / TDR (Parte II) y criterios con puntaje (C-2 / consultoría)</b>"))
        self.t_req = tabla(["Código", "Descripción", "Tipo", "Máx. pts", "Oblig.", "Origen"], [70, 560, 90, 70, 50, 70])
        self.t_req.setMinimumHeight(220)
        self.t_req.cellDoubleClicked.connect(lambda r, c: self.req_editar())
        v.addWidget(self.t_req)
        hb = QHBoxLayout()
        for txt, fn in (("+ Agregar", self.req_agregar), ("✎ Editar", self.req_editar), ("🗑 Eliminar", self.req_eliminar)):
            bb = QPushButton(txt)
            bb.clicked.connect(fn)
            hb.addWidget(bb)
        hb.addStretch()
        v.addLayout(hb)
        self.lbl_dbc = QLabel()
        self.lbl_dbc.setWordWrap(True)
        v.addWidget(self.lbl_dbc)

    def refrescar(self):
        if not self.pid:
            return
        p = self.m.proceso
        mod = C.get_modelo(p["modelo"])
        self.l_cuce.setText(f"<b>{p['cuce']}</b>")
        self.l_modelo.setText(f"<b>{mod.id}. {mod.nombre}</b> — {mod.notas}")
        self.entidad.setText(p["entidad"])
        self.objeto.setText(p["objeto"])
        self.unidad_sol.setText(p["unidad_solicitante"] or "")
        for cb, ops, act in ((self.variante, [("", "—")] + list(mod.variantes), p["variante"]), (self.metodo, [(m, C.METODOS[m]) for m in mod.metodos], p["metodo"]),
                             (self.forma, [(x, C.FORMAS_ADJ[x]) for x in mod.formas_adj], p["forma_adjudicacion"])):
            cb.clear()
            for val, et in ops:
                cb.addItem(et, val)
            cb.setCurrentIndex(max(cb.findData(act), 0))
        self.precio.setValue(p["precio_referencial"])
        self.plazo.setText(p["plazo_referencial"] or "")
        self.rpa.setText(p["rpa"] or "")
        self.rpa_cargo.setText(p["rpa_cargo"] or "")
        self.cite.setText(p["cite"] or "")
        self.gar_ex.setChecked(bool(p["garantia_exceptuada"]))
        self.form1.setRowVisible(self.variante, bool(mod.variantes))
        self._acts()
        self._unis()
        self._reqs()
        docs = [d for d in self.sv.documentos(self.pid) if d["tipo"] == "DBC"]
        self.lbl_dbc.setText(f"DBC cargado: {docs[0]['nombre_archivo']} · {docs[0]['paginas']} pág. · SHA-256 {docs[0]['sha256'][:16]}…" if docs else "Aún no se cargó el DBC en PDF (opcional: puede registrar las EE.TT. manualmente).")
        ed = self.editable
        for i in range(self.btns1.count()):
            w = self.btns1.itemAt(i).widget()
            if w:
                w.setEnabled(ed)

    def _acts(self):
        self.t_act.setRowCount(0)
        for a in self.sv.actividades(self.pid):
            r = self.t_act.rowCount()
            self.t_act.insertRow(r)
            est = {"REALIZADA": "Realizada", "NO_CORRESPONDE": "No corresponde"}.get(a["estado"], "⚠ Pendiente de registrar")
            col = VERDE if a["estado"] else AMBAR
            self.t_act.setItem(r, 0, item(C.ACTIVIDADES_LABEL[a["tipo"]], dato=a["tipo"], negrita=True))
            for c, val in ((1, a["fecha"]), (2, a["hora"]), (3, est), (4, a["observaciones"])):
                self.t_act.setItem(r, c, item(val, col if c == 3 else None))
            self.t_act.resizeRowToContents(r)

    def _unis(self):
        multi = self.m.proceso["forma_adjudicacion"] != C.TOTAL
        self.g_uni.setVisible(multi)
        self.t_uni.setRowCount(0)
        for u in self.sv.unidades(self.pid):
            self.add_uni(u)

    def _reqs(self):
        self.t_req.setRowCount(0)
        for q in self.sv.requisitos(self.pid):
            r = self.t_req.rowCount()
            self.t_req.insertRow(r)
            vals = [q["codigo"], q["descripcion"], "CUMPLE/NO CUMPLE" if q["tipo"] == "CUMPLE" else "PUNTAJE", q["puntaje_max"] if q["tipo"] == "PUNTAJE" else "", "Sí" if q["obligatorio"] else "No", q["origen"]]
            for c, v in enumerate(vals):
                self.t_req.setItem(r, c, item(v, dato=q["id"] if c == 0 else None))
            self.t_req.resizeRowToContents(r)

    # ---- acciones
    @seguro
    def guardar(self, *_):
        self.sv.actualizar_proceso(self.pid, {"entidad": self.entidad.text(), "objeto": self.objeto.text(), "unidad_solicitante": self.unidad_sol.text(),
                                              "variante": self.variante.currentData() or "", "metodo": self.metodo.currentData(), "forma_adjudicacion": self.forma.currentData(),
                                              "precio_referencial": self.precio.value(), "plazo_referencial": self.plazo.text(), "rpa": self.rpa.text(),
                                              "rpa_cargo": self.rpa_cargo.text(), "cite": self.cite.text(), "garantia_exceptuada": int(self.gar_ex.isChecked())})
        self.m.recargar_proceso()
        self.refrescar()
        self.m.status("Datos del proceso guardados.")

    @seguro
    def editar_actividad(self, row, col):
        if row < 0 or not self.editable:
            return
        tipo = self.t_act.item(row, 0).data(Qt.ItemDataRole.UserRole)
        act = next(a for a in self.sv.actividades(self.pid) if a["tipo"] == tipo)
        d = ActividadDialog(self, act)
        if d.exec():
            self.sv.guardar_actividad(self.pid, tipo, *d.valores()[:2], d.valores()[2], d.valores()[3])
            self._acts()

    @seguro
    def cargar_dbc(self, *_):
        ruta, _ = QFileDialog.getOpenFileName(self, "Seleccione el DBC (PDF)", "", "PDF (*.pdf)")
        if not ruta:
            return
        dlg, cb, _m = _progreso(self, "Leyendo el DBC (texto, tablas y OCR si es necesario)…")
        info = self.sv.cargar_dbc(self.pid, ruta, "auto", cb)
        dlg.close()
        p = self.m.proceso
        avisos = list(info.advertencias)
        if info.cuce and info.cuce != p["cuce"]:
            avisos.append(f"⚠ El CUCE del DBC ({info.cuce}) no coincide con el del proceso ({p['cuce']}).")
        if info.precio_referencial and abs(info.precio_referencial - p["precio_referencial"]) > 0.005:
            avisos.append(f"⚠ Precio referencial del DBC: Bs {fmt(info.precio_referencial)}; registrado: Bs {fmt(p['precio_referencial'])}.")
        if info.modelo_sugerido and info.modelo_sugerido != p["modelo"]:
            avisos.append(f"⚠ El DBC parece corresponder al modelo «{C.MODELOS[info.modelo_sugerido].nombre}».")
        if info.metodo_sugerido and info.metodo_sugerido != p["metodo"]:
            avisos.append(f"⚠ Método detectado en el DBC: {C.METODOS[info.metodo_sugerido]}.")
        msg = (f"Se detectaron {len(info.requisitos)} especificaciones técnicas / TDR y {len(info.criterios_c2)} criterios del Formulario C-2.\n"
               f"Cronograma: {len(info.cronograma)} actividades.\n\n" + "\n".join(avisos) + "\n\n¿Importar? (reemplaza lo importado antes del DBC; lo cargado manualmente se conserva). "
               "Revise y corrija el resultado: la extracción automática es una ayuda.")
        if QMessageBox.question(self, "Resultado de la lectura del DBC", msg) == QMessageBox.StandardButton.Yes:
            self.sv.aplicar_dbc(self.pid, info)
        self.refrescar()

    @seguro
    def margenes(self, *_):
        p = self.m.proceso
        d = MargenesDialog(self, C.get_modelo(p["modelo"]), {k: Decimal(v) for k, v in json.loads(p["margenes_json"] or "{}").items()}, bool(p["margenes_confirmados"]))
        if d.exec():
            self.sv.guardar_margenes(self.pid, {k: s.value() for k, s in d.spins.items()}, d.conf.isChecked())
            self.m.recargar_proceso()

    @seguro
    def formularios(self, *_):
        d = FormulariosDialog(self, self.sv.formularios(self.pid))
        if d.exec():
            self.sv.guardar_formularios(self.pid, d.formularios())
            QMessageBox.information(self, "Formularios", "Lista actualizada. Revise el Paso 2 de cada proponente.")

    def add_uni(self, u=None):
        u = u if isinstance(u, dict) else {"codigo": str(self.t_uni.rowCount() + 1), "descripcion": "", "cantidad": 1, "unidad_medida": "", "precio_referencial": 0}
        r = self.t_uni.rowCount()
        self.t_uni.insertRow(r)
        for c, k in enumerate(("codigo", "descripcion", "cantidad", "unidad_medida", "precio_referencial")):
            self.t_uni.setItem(r, c, item(u[k], editable=True))

    def del_uni(self):
        if self.t_uni.currentRow() >= 0:
            self.t_uni.removeRow(self.t_uni.currentRow())

    @seguro
    def guardar_unidades(self, *_):
        filas = []
        for r in range(self.t_uni.rowCount()):
            g = lambda c: self.t_uni.item(r, c).text().strip()
            filas.append({"codigo": g(0), "descripcion": g(1), "cantidad": g(2) or 1, "unidad_medida": g(3), "precio_referencial": g(4).replace(",", ".") or 0})
        self.sv.guardar_unidades(self.pid, filas)
        total = sum(float(f["precio_referencial"]) for f in filas)
        if abs(total - self.precio.value()) > 0.005:
            QMessageBox.information(self, "Verifique", f"La suma de los precios referenciales de los ítems (Bs {fmt(total)}) difiere del Precio Referencial del proceso (Bs {fmt(self.precio.value())}).")
        self._unis()

    @seguro
    def req_agregar(self, *_):
        d = RequisitoDialog(self, None, self.sv.unidades(self.pid) if self.m.proceso["forma_adjudicacion"] != C.TOTAL else ())
        if d.exec():
            self.sv.guardar_requisito(self.pid, d.valores())
            self._reqs()

    @seguro
    def req_editar(self, *_):
        r = self.t_req.currentRow()
        if r < 0 or not self.editable:
            return
        rid = self.t_req.item(r, 0).data(Qt.ItemDataRole.UserRole)
        q = next(x for x in self.sv.requisitos(self.pid) if x["id"] == rid)
        d = RequisitoDialog(self, q, self.sv.unidades(self.pid) if self.m.proceso["forma_adjudicacion"] != C.TOTAL else ())
        if d.exec():
            self.sv.guardar_requisito(self.pid, d.valores())
            self._reqs()

    @seguro
    def req_eliminar(self, *_):
        r = self.t_req.currentRow()
        if r >= 0 and QMessageBox.question(self, "Eliminar", "¿Eliminar el requisito (y su evaluación en todos los proponentes)?") == QMessageBox.StandardButton.Yes:
            self.sv.eliminar_requisito(self.pid, self.t_req.item(r, 0).data(Qt.ItemDataRole.UserRole))
            self._reqs()


# =============================================================== Paso 2
class Paso2(Paso):
    def __init__(self, main):
        super().__init__(main)
        self.prop_id = None
        sp = QSplitter(Qt.Orientation.Horizontal)
        lay = QVBoxLayout(self)
        lay.addWidget(sp)
        izq = QWidget()
        li = QVBoxLayout(izq)
        li.addWidget(QLabel("<b>Proponentes (orden de recepción)</b>"))
        self.lista = QListWidget()
        self.lista.currentRowChanged.connect(self._sel)
        li.addWidget(self.lista)
        self.btns = []
        for txt, fn in (("+ Agregar proponente", self.agregar), ("📄 Cargar propuesta(s) PDF…", self.cargar_pdf), ("📁 Carga masiva (carpeta)…", self.carga_masiva), ("📂 Cargar carpeta del proponente…", self.carga_carpeta_proponente),
                        ("🗑 Eliminar proponente", self.eliminar)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            li.addWidget(b)
            self.btns.append(b)
        sp.addWidget(izq)

        sc = QScrollArea()
        sc.setWidgetResizable(True)
        der = QWidget()
        sc.setWidget(der)
        v = QVBoxLayout(der)
        g = QGroupBox("Identificación del proponente")
        f = QFormLayout(g)
        self.nombre, self.nit, self.rep = QLineEdit(), QLineEdit(), QLineEdit()
        self.tipo = QComboBox()
        for k, et in C.TIPOS_PROPONENTE.items():
            self.tipo.addItem(et, k)
        self.recep = QLineEdit()
        for et, w in (("Razón social / nombre", self.nombre), ("NIT", self.nit), ("Tipo de proponente", self.tipo), ("Representante legal", self.rep), ("Recepción (fecha hora)", self.recep)):
            f.addRow(et, w)
        v.addWidget(g)
        v.addWidget(QLabel("<b>Acto de apertura – Formulario V-1:</b> PRESENTÓ / NO PRESENTÓ (marcado automático según el PDF; verifique)"))
        self.t_v1 = tabla(["Documento / formulario", "PRESENTÓ", "Firma", "Vigente", "Subsanado", "Pág.", "Observación"], [330, 80, 160, 60, 80, 40, 200], solo_lectura=False)
        self.t_v1.setMinimumHeight(260)
        v.addWidget(self.t_v1)
        self.alerta_firma = aviso(f"Firma digital: valide cada documento firmado digitalmente en {URL_VALIDACION}. La aplicación solo detecta que existe una firma embebida; "
                                  "no valida la cadena de confianza. Para firmas escaneadas verifique visualmente en A-1, C-2, A-4 y A-5/A-6.")
        v.addWidget(self.alerta_firma)
        self.l_adv = QLabel()
        self.l_adv.setWordWrap(True)
        v.addWidget(self.l_adv)

        gg = QGroupBox("Garantía de Seriedad de Propuesta")
        fg = QFormLayout(gg)
        self.l_gar = QLabel()
        self.g_pres = QCheckBox("Presentada")
        self.g_monto = QDoubleSpinBox()
        self.g_monto.setRange(0, 1e12)
        self.g_monto.setGroupSeparatorShown(True)
        self.g_vig = QCheckBox("Vigente")
        self.g_vig.setChecked(True)
        self.g_tipo = QLineEdit()
        fg.addRow("Exigibilidad", self.l_gar)
        fg.addRow("", self.g_pres)
        fg.addRow("Monto (Bs)", self.g_monto)
        fg.addRow("", self.g_vig)
        fg.addRow("Tipo / emisor", self.g_tipo)
        v.addWidget(gg)

        gb = QGroupBox("Banderas de la evaluación preliminar")
        fb = QFormLayout(gb)
        self.dj = QCheckBox("Cumple la Declaración Jurada del Formulario A-1")
        self.borr = QCheckBox("Presenta borrones / tachaduras / enmiendas sin salvar")
        self.alt = QCheckBox("Presenta dos o más alternativas")
        self.errs = QLineEdit()
        self.errs.setPlaceholderText("Otros errores NO subsanables (separe con «;»)")
        self.venc = QCheckBox("Venció el plazo de subsanación sin que subsane las observaciones")
        self.plazo = QLineEdit()
        for et, w in (("", self.dj), ("", self.borr), ("", self.alt), ("Otros errores no subsanables", self.errs), ("", self.venc), ("Plazo ofertado", self.plazo)):
            fb.addRow(et, w)
        self.box_pref = QGroupBox("Márgenes de preferencia acreditados por el proponente")
        self.lay_pref = QVBoxLayout(self.box_pref)
        self.chk_pref = {}
        v.addWidget(gb)
        v.addWidget(self.box_pref)
        self.b_guardar = QPushButton("💾 Guardar proponente y V-1")
        self.b_guardar.clicked.connect(self.guardar)
        v.addWidget(self.b_guardar)
        v.addStretch()
        sp.addWidget(sc)
        sp.setSizes([300, 900])

    def refrescar(self):
        if not self.pid:
            return
        mod = C.get_modelo(self.m.proceso["modelo"])
        for k in list(self.chk_pref):
            self.chk_pref.pop(k).deleteLater()
        for k in mod.margenes:
            cb = QCheckBox(C.MARGENES[k].nombre)
            self.lay_pref.addWidget(cb)
            self.chk_pref[k] = cb
        self.box_pref.setVisible(bool(mod.margenes))
        sel = self.prop_id
        self.lista.blockSignals(True)
        self.lista.clear()
        for p in self.sv.proponentes(self.pid):
            it = QListWidgetItem(f"{p['orden']}. {p['nombre']}")
            it.setData(Qt.ItemDataRole.UserRole, p["id"])
            self.lista.addItem(it)
        self.lista.blockSignals(False)
        ids = [self.lista.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lista.count())]
        if ids:
            self.lista.setCurrentRow(ids.index(sel) if sel in ids else 0)
            self._sel(self.lista.currentRow())
        else:
            self.prop_id = None
            self.t_v1.setRowCount(0)
        for b in self.btns + [self.b_guardar]:
            b.setEnabled(self.editable)

    @seguro
    def _sel(self, row):
        if row < 0:
            return
        self.prop_id = self.lista.item(row).data(Qt.ItemDataRole.UserRole)
        p = next(x for x in self.sv.proponentes(self.pid) if x["id"] == self.prop_id)
        self.nombre.setText(p["nombre"])
        self.nit.setText(p["nit"] or "")
        self.rep.setText(p["representante"] or "")
        self.tipo.setCurrentIndex(max(self.tipo.findData(p["tipo"]), 0))
        self.recep.setText(f"{p['fecha_recepcion'] or ''} {p['hora_recepcion'] or ''}")
        self.dj.setChecked(bool(p["dj_cumple"]))
        self.borr.setChecked(bool(p["borrones"]))
        self.alt.setChecked(bool(p["alternativas"]))
        self.errs.setText("; ".join(json.loads(p["errores_json"] or "[]")))
        self.venc.setChecked(bool(p["subsanacion_vencida"]))
        self.plazo.setText(p["plazo_ofertado"] or "")
        prefs = set(json.loads(p["preferencias_json"] or "[]"))
        for k, cb in self.chk_pref.items():
            cb.setChecked(k in prefs)
        g = self.sv.garantia(self.prop_id)
        self.g_pres.setChecked(bool(g["presentada"]))
        self.g_monto.setValue(g["monto"] or 0)
        self.g_vig.setChecked(bool(g["vigente"]))
        self.g_tipo.setText(g["tipo"] or "")
        req, monto = self.sv.garantia_exigida(self.pid, self.prop_id)
        pct = C.get_modelo(self.m.proceso["modelo"]).garantia_pct * 100
        self.l_gar.setText(f"<b>EXIGIBLE</b>: {pct:g} % del Precio Referencial = Bs {fmt(monto)}" if req else
                           f"No exigible (Precio Referencial ≤ Bs 200.000{' o exceptuada' if self.m.proceso['garantia_exceptuada'] else ''})")
        self._v1()
        docs = [d for d in self.sv.documentos(self.pid) if d["proponente_id"] == self.prop_id]
        adv = []
        for d in docs:
            adv += [f"{d['nombre_archivo']}: {a}" for a in json.loads(d["advertencias_json"] or "[]")]
            if d["ocr_usado"]:
                adv.append(f"{d['nombre_archivo']}: se aplicó OCR (verifique el texto leído).")
        self.l_adv.setText("<br>".join("• " + a for a in adv) if adv else ("Sin propuesta PDF cargada." if not docs else ""))

    def _v1(self):
        self.t_v1.setRowCount(0)
        self._v1_filas = []
        for d in self.sv.v1(self.prop_id):
            r = self.t_v1.rowCount()
            self.t_v1.insertRow(r)
            self.t_v1.setItem(r, 0, item(f"{d['codigo']} – {d['nombre']}" + ("" if d["obligatorio"] else " (opcional)"), VERDE if d["presento"] else (ROJO if d["obligatorio"] else None)))
            cb = QCheckBox()
            cb.setChecked(bool(d["presento"]))
            self.t_v1.setCellWidget(r, 1, cb)
            fi = combo(FIRMAS, d["firma"] if d["requiere_firma"] else "NO_APLICA")
            fi.setEnabled(d["requiere_firma"])
            self.t_v1.setCellWidget(r, 2, fi)
            vi, su = QCheckBox(), QCheckBox()
            vi.setChecked(bool(d["vigente"]))
            su.setChecked(bool(d["subsanado"]))
            vi.setEnabled(d.get("vigencia", False))
            su.setEnabled(d["subsanable"])
            self.t_v1.setCellWidget(r, 3, vi)
            self.t_v1.setCellWidget(r, 4, su)
            self.t_v1.setItem(r, 5, item(d["pagina"] or ""))
            self.t_v1.setItem(r, 6, item(d["observacion"] or "", editable=True))
            self._v1_filas.append((d["codigo"], cb, fi, vi, su))
            self.t_v1.resizeRowToContents(r)

    # ---- acciones
    @seguro
    def agregar(self, *_):
        mod = C.get_modelo(self.m.proceso["modelo"])
        tipos = mod.tipos_para(self.m.proceso["variante"])
        nombre, ok = self._pedir("Nuevo proponente", "Razón social / nombre:")
        if ok and nombre:
            self.prop_id = self.sv.agregar_proponente(self.pid, nombre, tipos[0])
            self.refrescar()

    def _pedir(self, titulo, etiqueta):
        from PyQt6.QtWidgets import QInputDialog
        return QInputDialog.getText(self, titulo, etiqueta)

    @seguro
    def eliminar(self, *_):
        if self.prop_id and QMessageBox.question(self, "Eliminar", "¿Eliminar el proponente y toda su evaluación?") == QMessageBox.StandardButton.Yes:
            self.sv.eliminar_proponente(self.prop_id)
            self.prop_id = None
            self.refrescar()

    @seguro
    def cargar_pdf(self, *_):
        if not self.prop_id:
            raise ValueError("Seleccione o agregue un proponente.")
        rutas, _ = QFileDialog.getOpenFileNames(self, "Propuesta(s) del proponente (PDF)", "", "PDF (*.pdf)")
        for ruta in rutas:
            dlg, cb, _m = _progreso(self, f"Leyendo {ruta.split('/')[-1]}…")
            try:
                info = self.sv.importar_propuesta(self.prop_id, ruta, "auto", cb)
            except Exception as e:
                dlg.close()
                if type(e).__name__ == "Cancelado":
                    break
                raise
            dlg.close()
            self.m.status(f"Propuesta leída: {len(info.formularios)} formularios detectados.")
        self.refrescar()

    @seguro
    def carga_masiva(self, *_):
        carp = QFileDialog.getExistingDirectory(self, "Carpeta que CONTIENE las carpetas de los proponentes (una subcarpeta por proponente)")
        if not carp:
            return
        grupos = self.sv.explorar_carpeta(carp)
        if not grupos:
            QMessageBox.information(self, "Carga masiva", "No se encontraron PDF en subcarpetas ni sueltos en la carpeta elegida.")
            return

        def mb(rutas):
            return sum(os.path.getsize(r) for r in rutas) / 1e6
        det = "\n".join(f"• {n}: {len(p)} PDF ({mb(p):,.0f} MB)" + (f", {len(o)} archivo(s) no PDF" if o else "") for n, p, o in grupos)
        if QMessageBox.question(self, "Confirmar carga masiva",
                                f"Se crearán {len(grupos)} proponente(s), uno por subcarpeta (se leen todas las subcarpetas internas):\n\n{det}\n\n"
                                "La lectura de PDF grandes puede tardar varios minutos. ¿Continuar?") != QMessageBox.StandardButton.Yes:
            return
        dlg, cb, msg = _progreso(self, "Procesando propuestas…")
        try:
            res = self.sv.importar_masivo(self.pid, [carp], "auto", cb, msg)
        finally:
            dlg.close()
        self._informe_carga(res)
        self.refrescar()

    @seguro
    def carga_carpeta_proponente(self, *_):
        if not self.prop_id:
            raise ValueError("Seleccione o agregue primero el proponente al que pertenece la carpeta.")
        carp = QFileDialog.getExistingDirectory(self, "Carpeta de UN proponente (se leen todos sus PDF y subcarpetas)")
        if not carp:
            return
        dlg, cb, msg = _progreso(self, "Leyendo carpeta del proponente…")
        try:
            avis = self.sv.importar_carpeta_proponente(self.prop_id, carp, "auto", cb, msg)
        finally:
            dlg.close()
        self._informe_carga([(self.prop_id, self.nombre.text() or "Proponente", avis)])
        self.refrescar()

    def _informe_carga(self, res):
        cuerpo = []
        for _, n, av in res:
            fallos = [a for a in av if "NO SE PUDO LEER" in a]
            cuerpo.append(f"• {n}" + (f"  —  {len(fallos)} archivo(s) con error" if fallos else "  —  OK"))
            cuerpo += [f"      ⚠ {a}" for a in fallos[:5]]
        cancel = any(a == "CANCELADO" for _, _, av in res for a in av)
        QMessageBox.information(self, "Carga terminada" + (" (cancelada)" if cancel else ""),
                                f"Proponentes procesados: {len(res)}\n\n" + "\n".join(cuerpo) +
                                "\n\nVerifique tipo de proponente, firmas y V-1 de cada uno. Los formularios detectados solo por nombre de archivo llevan observación.")

    @seguro
    def guardar(self, *_):
        if not self.prop_id:
            return
        self.sv.actualizar_proponente(self.prop_id, nombre=self.nombre.text(), nit=self.nit.text(), representante=self.rep.text(), tipo=self.tipo.currentData(),
                                      dj_cumple=self.dj.isChecked(), borrones=self.borr.isChecked(), alternativas=self.alt.isChecked(),
                                      errores=[e.strip() for e in self.errs.text().split(";") if e.strip()], subsanacion_vencida=self.venc.isChecked(),
                                      plazo_ofertado=self.plazo.text(), preferencias={k for k, c in self.chk_pref.items() if c.isChecked()})
        for r, (cod, cb, fi, vi, su) in enumerate(self._v1_filas):
            self.sv.guardar_v1(self.prop_id, cod, presento=cb.isChecked(), firma=fi.currentData() if fi.isEnabled() else "NO_APLICA", vigente=vi.isChecked(),
                               subsanado=su.isChecked(), observacion=self.t_v1.item(r, 6).text())
        self.sv.guardar_garantia(self.prop_id, self.g_pres.isChecked(), self.g_monto.value(), self.g_vig.isChecked(), self.g_tipo.text())
        self.m.status("Proponente y V-1 guardados.")
        self.refrescar()


# =============================================================== Paso 3
class OverrideDialog(QDialog):
    def __init__(self, parent, nombre):
        super().__init__(parent)
        self.setWindowTitle(f"Decisión motivada – {nombre}")
        self.setMinimumWidth(520)
        f = QFormLayout(self)
        self.est = combo([(E.CONTINUA, "CONTINÚA (habilitar)"), (E.DESCALIFICA, "DESCALIFICA"), ("", "Quitar decisión manual")])
        self.just = QPlainTextEdit()
        self.just.setPlaceholderText("Justificación motivada con el fundamento normativo (mín. 15 caracteres). Quedará en la bitácora y en el informe.")
        f.addRow("Estado", self.est)
        f.addRow("Justificación", self.just)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)


class Paso3(Paso):
    def __init__(self, main):
        super().__init__(main)
        v = QVBoxLayout(self)
        v.addWidget(aviso("Sesión reservada: se aplican los criterios de subsanabilidad y las causales de descalificación (Declaración Jurada A-1, firmas, garantía, "
                          "precio > referencial, error aritmético > 2 %, borrones, alternativas, errores no subsanables)."))
        h = QHBoxLayout()
        b = QPushButton("▶ Ejecutar evaluación preliminar")
        b.clicked.connect(self.ejecutar)
        b2 = QPushButton("⚖ Decisión motivada de la Comisión…")
        b2.clicked.connect(self.override)
        h.addWidget(b)
        h.addWidget(b2)
        h.addStretch()
        v.addLayout(h)
        self.t = tabla(["N°", "Proponente", "Estado", "Justificación normativa", "Observaciones subsanables"], [40, 220, 100, 520, 300])
        v.addWidget(self.t)
        self.res = None

    @seguro
    def ejecutar(self, *_):
        if not self.pid:
            return
        cfg, props, reqs, tec = self.sv.construir_entrada(self.pid)
        self.res = E.evaluar(cfg, props, reqs, tec)
        self.t.setRowCount(0)
        for p in props:
            rp = self.res.preliminar[p.id]
            r = self.t.rowCount()
            self.t.insertRow(r)
            self.t.setItem(r, 0, item(p.orden, dato=p.id))
            self.t.setItem(r, 1, item(p.nombre, negrita=True))
            self.t.setItem(r, 2, item(rp.estado, color_estado(rp.estado), negrita=True))
            self.t.setItem(r, 3, item("\n".join(c.completo() for c in rp.causales) or "Cumple los requisitos de la evaluación preliminar."))
            self.t.setItem(r, 4, item("\n".join(rp.subsanables) or "—", AMBAR if rp.subsanables else None))
            self.t.resizeRowToContents(r)

    refrescar = ejecutar

    @seguro
    def override(self, *_):
        r = self.t.currentRow()
        if r < 0 or not self.editable:
            raise ValueError("Seleccione un proponente.")
        pid = self.t.item(r, 0).data(Qt.ItemDataRole.UserRole)
        d = OverrideDialog(self, self.t.item(r, 1).text())
        if d.exec():
            self.sv.set_override(pid, d.est.currentData(), d.just.toPlainText())
            self.ejecutar()


# =============================================================== Paso 4
class Paso4(Paso):
    def __init__(self, main):
        super().__init__(main)
        v = QVBoxLayout(self)
        self.tabs = QTabWidget()
        v.addWidget(self.tabs)
        # --- económica
        w = QWidget()
        lw = QVBoxLayout(w)
        h = QHBoxLayout()
        self.cb_e = QComboBox()
        self.cb_e.currentIndexChanged.connect(self._cargar_oferta)
        h.addWidget(QLabel("Proponente:"))
        h.addWidget(self.cb_e, 1)
        for txt, fn in (("+ Línea", self.add_linea), ("Quitar línea", self.del_linea), ("💾 Guardar propuesta económica", self.guardar_oferta), ("🧮 Calcular evaluación económica", self.calcular)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        lw.addLayout(h)
        lw.addWidget(QLabel("Líneas de la propuesta económica (Reporte Electrónico / B-1). Prevalece el precio unitario; la cantidad × P.U. corrige el total."))
        self.t_lin = tabla(["Ítem / lote", "Descripción", "Cantidad", "Precio unitario", "Total declarado"], [160, 380, 90, 110, 120], solo_lectura=False)
        self.t_lin.setMaximumHeight(210)
        lw.addWidget(self.t_lin)
        lw.addWidget(QLabel("Monto total declarado: numeral y literal (puede pegar el literal en letras: «Ciento cuarenta mil 00/100 Bolivianos»)"))
        self.t_tot = tabla(["Ítem / lote", "Monto numeral (Bs)", "Monto literal (número o letras)"], [200, 160, 400], solo_lectura=False)
        self.t_tot.setMaximumHeight(130)
        lw.addWidget(self.t_tot)
        self.t_eco = tabla(["Proponente", "Ítem", "Numeral", "Literal", "Corregido", "Dif. arit. %", "Margen", "Factor", "Precio ajustado", "Puntaje econ.", "Estado", "Observaciones"],
                           [170, 110, 90, 90, 90, 70, 150, 50, 100, 80, 100, 300])
        lw.addWidget(self.t_eco, 1)
        self.tabs.addTab(w, "A. Propuesta económica")
        # --- técnica
        w = QWidget()
        lt = QVBoxLayout(w)
        h = QHBoxLayout()
        self.cb_t = QComboBox()
        self.cb_t.currentIndexChanged.connect(self._cargar_tec)
        h.addWidget(QLabel("Proponente:"))
        h.addWidget(self.cb_t, 1)
        for txt, fn in (("🔍 Cruce automático EE.TT. ↔ propuesta", self.cruce), ("✔ Aceptar sugerencias (≥ 60 %)", self.aceptar), ("💾 Guardar evaluación técnica", self.guardar_tec)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        lt.addLayout(h)
        lt.addWidget(aviso("El cruce automático compara cada requisito del DBC con el texto de la propuesta (mínimos/máximos con unidades, mejoras superiores al requerido). "
                           "Es una SUGERENCIA con su evidencia: la Comisión decide CUMPLE / NO CUMPLE. Los criterios con puntaje (C-2, experiencia, metodología) se califican manualmente.",
                           "#1f3864", "#e8eefc"))
        self.t_tec = tabla(["Código", "Requisito del DBC (EE.TT./TDR)", "Tipo", "Máx.", "Resultado", "Puntaje", "Mejora", "Sugerido", "Conf.", "Evidencia hallada en la propuesta", "Observación"],
                           [60, 330, 70, 45, 110, 70, 55, 90, 50, 300, 200], solo_lectura=False)
        lt.addWidget(self.t_tec, 1)
        self.l_tec = QLabel()
        lt.addWidget(self.l_tec)
        self.tabs.addTab(w, "B. Evaluación técnica (EE.TT./TDR – V-2 / V-3)")
        self._filas_tec = []

    def refrescar(self):
        if not self.pid:
            return
        props = self.sv.proponentes(self.pid)
        for cb in (self.cb_e, self.cb_t):
            act = cb.currentData()
            cb.blockSignals(True)
            cb.clear()
            for p in props:
                cb.addItem(f"{p['orden']}. {p['nombre']}", p["id"])
            cb.setCurrentIndex(max(cb.findData(act), 0))
            cb.blockSignals(False)
        self._cargar_oferta()
        self._cargar_tec()

    # ---- económica
    def add_linea(self, vals=None):
        r = self.t_lin.rowCount()
        self.t_lin.insertRow(r)
        vals = vals or {}
        unis = self.sv.unidades(self.pid) if self.m.proceso["forma_adjudicacion"] != C.TOTAL else []
        if unis:
            self.t_lin.setCellWidget(r, 0, combo([(u["id"], f"{u['codigo']} – {u['descripcion'][:30]}") for u in unis], vals.get("unidad_id")))
        else:
            self.t_lin.setItem(r, 0, item("Total", dato=0))
        for c, k in enumerate(("descripcion", "cantidad", "precio_unitario", "total"), 1):
            v = vals.get(k)
            self.t_lin.setItem(r, c, item(num(v), editable=True))

    def del_linea(self):
        if self.t_lin.currentRow() >= 0:
            self.t_lin.removeRow(self.t_lin.currentRow())

    def _cargar_oferta(self, *_):
        pid = self.cb_e.currentData()
        self.t_lin.setRowCount(0)
        self.t_tot.setRowCount(0)
        if not pid:
            return
        for o in self.sv.ofertas(pid):
            self.add_linea({**o, "unidad_id": o["unidad_id"]})
        tot = self.sv.totales(pid)
        unis = self.sv.unidades(self.pid) if self.m.proceso["forma_adjudicacion"] != C.TOTAL else [{"id": 0, "codigo": "Total", "descripcion": ""}]
        for u in unis:
            r = self.t_tot.rowCount()
            self.t_tot.insertRow(r)
            t = tot.get(u["id"], {})
            self.t_tot.setItem(r, 0, item(f"{u['codigo']} {u['descripcion'][:30]}", dato=u["id"]))
            self.t_tot.setItem(r, 1, item(num(t.get("numeral")), editable=True))
            lit = t.get("literal_texto") or ("" if t.get("literal") is None else t["literal"])
            self.t_tot.setItem(r, 2, item(lit, editable=True))
        self.calcular()

    @seguro
    def guardar_oferta(self, *_):
        pid = self.cb_e.currentData()
        if not pid:
            return
        lineas = []
        for r in range(self.t_lin.rowCount()):
            w = self.t_lin.cellWidget(r, 0)
            uid = w.currentData() if w else 0
            g = lambda c: (self.t_lin.item(r, c).text().strip().replace(",", ".") if self.t_lin.item(r, c) else "")
            lineas.append({"unidad_id": uid or None, "descripcion": self.t_lin.item(r, 1).text(), "cantidad": g(2) or None, "precio_unitario": g(3) or None, "total": g(4) or None})
        tot = {}
        for r in range(self.t_tot.rowCount()):
            uid = self.t_tot.item(r, 0).data(Qt.ItemDataRole.UserRole)
            num = self.t_tot.item(r, 1).text().strip().replace(".", "").replace(",", ".") if self.t_tot.item(r, 1).text().count(",") else self.t_tot.item(r, 1).text().strip()
            lit = self.t_tot.item(r, 2).text().strip()
            d = {"numeral": num or None}
            try:
                d["literal"] = float(lit.replace(",", ".")) if lit else None
            except ValueError:
                d["literal_texto"] = lit
            tot[uid] = d
        self.sv.guardar_ofertas(pid, lineas, tot)
        self.m.status("Propuesta económica guardada.")
        self._cargar_oferta()

    @seguro
    def calcular(self, *_):
        if not self.pid:
            return
        cfg, props, reqs, tec = self.sv.construir_entrada(self.pid)
        res = E.evaluar(cfg, props, reqs, tec)
        nom = {p.id: p.nombre for p in props}
        un = {u.id: u.descripcion for u in cfg.unidades_efectivas()}
        self.t_eco.setRowCount(0)
        for (pid, uid), e in res.economica.items():
            r = self.t_eco.rowCount()
            self.t_eco.insertRow(r)
            vals = [nom[pid], un[uid], fmt(e.total_numeral), fmt(e.total_literal) if e.total_literal is not None else "—", fmt(e.total_corregido), fmt(e.dif_arit_pct),
                    C.MARGENES[e.margen].nombre if e.margen else "—", e.factor, fmt(e.precio_ajustado), fmt(e.puntaje_econ) if cfg.metodo == C.CPTC else "—", e.estado,
                    "; ".join(e.correcciones + [c.completo() for c in e.causales])]
            for c, val in enumerate(vals):
                self.t_eco.setItem(r, c, item(val, color_estado(e.estado) if c == 10 else None))
            self.t_eco.resizeRowToContents(r)
        for p in props:
            if res.preliminar[p.id].estado == E.DESCALIFICA:
                r = self.t_eco.rowCount()
                self.t_eco.insertRow(r)
                for c, val in enumerate([p.nombre, "—", "", "", "", "", "", "", "", "", "DESCALIFICA (preliminar)", "; ".join(x.completo() for x in res.preliminar[p.id].causales)]):
                    self.t_eco.setItem(r, c, item(val, ROJO if c == 10 else None))
        if res.advertencias:
            self.m.status("⚠ " + " | ".join(res.advertencias)[:300])

    # ---- técnica
    def _cargar_tec(self, *_):
        pid = self.cb_t.currentData()
        self.t_tec.setRowCount(0)
        self._filas_tec = []
        if not pid:
            return
        ev = self.sv.tecnica(pid)
        for q in self.sv.requisitos(self.pid):
            e = ev.get(q["id"], {})
            r = self.t_tec.rowCount()
            self.t_tec.insertRow(r)
            self.t_tec.setItem(r, 0, item(q["codigo"], dato=q["id"]))
            self.t_tec.setItem(r, 1, item(q["descripcion"]))
            self.t_tec.setItem(r, 2, item("CUMPLE" if q["tipo"] == "CUMPLE" else "PUNTAJE"))
            self.t_tec.setItem(r, 3, item(q["puntaje_max"] if q["tipo"] == "PUNTAJE" else ""))
            cb = combo([("PENDIENTE", "PENDIENTE"), ("CUMPLE", "CUMPLE"), ("NO CUMPLE", "NO CUMPLE")], e.get("resultado", "PENDIENTE"))
            self.t_tec.setCellWidget(r, 4, cb)
            sp = QDoubleSpinBox()
            sp.setRange(0, float(q["puntaje_max"] or 0))
            sp.setValue(float(e.get("puntaje") or 0))
            sp.setEnabled(q["tipo"] == "PUNTAJE")
            self.t_tec.setCellWidget(r, 5, sp)
            mj = QCheckBox()
            mj.setChecked(bool(e.get("mejora")))
            self.t_tec.setCellWidget(r, 6, mj)
            sug = e.get("sugerido") or ""
            self.t_tec.setItem(r, 7, item(sug, color_estado(sug) if sug != "REVISAR" else AMBAR))
            self.t_tec.setItem(r, 8, item(f"{int((e.get('confianza') or 0) * 100)}%" if sug else ""))
            self.t_tec.setItem(r, 9, item(e.get("evidencia") or ""))
            self.t_tec.setItem(r, 10, item(e.get("observacion") or "", editable=True))
            self.t_tec.resizeRowToContents(r)
            self._filas_tec.append((q["id"], cb, sp, mj))
        self._resumen_tec()

    def _resumen_tec(self):
        pid = self.cb_t.currentData()
        if not pid:
            return
        cfg, props, reqs, tec = self.sv.construir_entrada(self.pid)
        res = E.evaluar(cfg, props, reqs, tec)
        txt = []
        for (p, u), t in res.tecnica.items():
            if p == pid:
                txt.append(f"<b>{t.estado}</b> · puntaje técnico {fmt(t.puntaje_tec)}" + (f" · NO CUMPLE: {', '.join(t.no_cumple)}" if t.no_cumple else "") +
                           (f" · pendientes: {', '.join(t.pendientes)}" if t.pendientes else ""))
        self.l_tec.setText("<br>".join(txt) or "Proponente sin evaluación técnica (descalificado en una etapa previa).")

    @seguro
    def cruce(self, *_):
        pid = self.cb_t.currentData()
        if not pid:
            return
        self.sv.sugerir_tecnica(pid)
        self._cargar_tec()
        self.m.status("Cruce completado: revise las sugerencias y la evidencia.")

    @seguro
    def aceptar(self, *_):
        pid = self.cb_t.currentData()
        n = self.sv.aceptar_sugerencias(pid)
        self._cargar_tec()
        QMessageBox.information(self, "Sugerencias", f"{n} requisito(s) marcados según la sugerencia. Los «REVISAR» y los de baja confianza quedan PENDIENTES para su decisión.")

    @seguro
    def guardar_tec(self, *_):
        pid = self.cb_t.currentData()
        if not pid:
            return
        for r, (rid, cb, sp, mj) in enumerate(self._filas_tec):
            self.sv.guardar_tecnica(pid, rid, cb.currentData(), sp.value(), mj.isChecked(), self.t_tec.item(r, 10).text())
        self.m.status("Evaluación técnica guardada.")
        self._cargar_tec()


# =============================================================== Paso 5
class Paso5(Paso):
    def __init__(self, main):
        super().__init__(main)
        v = QVBoxLayout(self)
        h = QHBoxLayout()
        b = QPushButton("▶ Calcular puntajes y recomendación")
        b.clicked.connect(self.calcular)
        h.addWidget(b)
        h.addStretch()
        v.addLayout(h)
        self.t = tabla(["Orden", "Ítem", "Proponente", "Precio ofertado", "Precio ajustado", "P. econ.", "P. técnico", "TOTAL", "Estado", "Motivo"], [50, 120, 220, 100, 100, 70, 70, 70, 100, 400])
        v.addWidget(self.t, 2)
        self.dec = QTextEdit()
        self.dec.setReadOnly(True)
        v.addWidget(QLabel("<b>Recomendación del sistema</b>"))
        v.addWidget(self.dec, 1)

    def refrescar(self):
        if self.pid:
            self.calcular()

    @seguro
    def calcular(self, *_):
        if not self.pid:
            return
        try:
            res = self.sv.evaluar(self.pid) if self.sv.u.puede("evaluar") else None
        except ValueError as e:
            self.dec.setHtml(f"<p style='color:#a00'><b>No se puede calcular:</b> {e}</p>")
            res = None
            cfg, props, reqs, tec = self.sv.construir_entrada(self.pid)
            res = E.evaluar(cfg, props, reqs, tec)
        if res is None:
            cfg, props, reqs, tec = self.sv.construir_entrada(self.pid)
            res = E.evaluar(cfg, props, reqs, tec)
        cfg = self.sv.construir_entrada(self.pid)[0]
        un = {u.id: u.descripcion for u in cfg.unidades_efectivas()}
        self.t.setRowCount(0)
        for f in res.resumen:
            r = self.t.rowCount()
            self.t.insertRow(r)
            vals = [f.orden or "—", un.get(f.unidad_id, ""), f.nombre, fmt(f.precio_ofertado), fmt(f.precio_ajustado), fmt(f.puntaje_econ) if cfg.metodo == C.CPTC else "—",
                    fmt(f.puntaje_tec) if cfg.metodo != C.PEMB else "—", fmt(f.puntaje_total) if f.puntaje_total is not None else "—", f.estado, f.motivo]
            for c, val in enumerate(vals):
                self.t.setItem(r, c, item(val, color_estado(f.estado) if c == 8 else None, negrita=(c == 0)))
            self.t.resizeRowToContents(r)
        html = []
        for d in res.decisiones:
            et = f"<b>{d.unidad}</b>: " if cfg.multi else ""
            if d.tipo == E.ADJUDICAR:
                html.append(f"<p style='color:#006100'>{et}<b>ADJUDICACIÓN</b> a <b>{d.proponente}</b> por <b>Bs {fmt(d.monto)}</b>"
                            f"{' · plazo ' + d.plazo if d.plazo else ''}.<br>{d.fundamento}</p>")
            elif d.tipo == E.DESIERTA:
                html.append(f"<p style='color:#9c0006'>{et}<b>DECLARATORIA DESIERTA</b> – causal ({d.causal}): {d.fundamento}</p>")
            else:
                html.append(f"<p style='color:#9c5700'>{et}<b>PENDIENTE</b>: {d.fundamento}</p>")
        if res.advertencias:
            html.append("<p><b>Advertencias:</b><br>" + "<br>".join("⚠ " + a for a in res.advertencias) + "</p>")
        self.dec.setHtml("".join(html))


# =============================================================== Informes
class PasoInformes(Paso):
    def __init__(self, main):
        super().__init__(main)
        v = QVBoxLayout(self)
        v.addWidget(aviso("Se generan dos archivos listos para la firma, dirigidos al RPA: el Informe de Evaluación y Recomendación (.docx) y el Libro de Tablas de Evaluación (.xlsx, con fórmulas). "
                          "Al emitir el informe FINAL el proceso queda CERRADO (un Responsable puede reabrirlo con justificación). La Comisión genera solo borradores.",
                          "#1f3864", "#e8eefc"))
        f = QFormLayout()
        self.firmantes = QPlainTextEdit()
        self.firmantes.setPlaceholderText("Una línea por firmante:  Nombre | Cargo")
        self.firmantes.setMaximumHeight(110)
        self.carpeta = QLineEdit()
        b = QPushButton("Examinar…")
        b.clicked.connect(self._elegir)
        h = QHBoxLayout()
        h.addWidget(self.carpeta)
        h.addWidget(b)
        f.addRow("Firmantes (Responsable de Evaluación / Comisión)", self.firmantes)
        f.addRow("Carpeta de salida", h)
        v.addLayout(f)
        hb = QHBoxLayout()
        self.b_final = QPushButton("📑 Generar informe FINAL (.docx + .xlsx)")
        self.b_final.clicked.connect(lambda: self.generar(False))
        self.b_borr = QPushButton("📝 Generar BORRADOR")
        self.b_borr.clicked.connect(lambda: self.generar(True))
        self.b_reabrir = QPushButton("🔓 Reabrir proceso…")
        self.b_reabrir.clicked.connect(self.reabrir)
        for x in (self.b_final, self.b_borr, self.b_reabrir):
            hb.addWidget(x)
        hb.addStretch()
        v.addLayout(hb)
        self.t = tabla(["Versión", "Tipo", "Generado", "Por", "Archivo", "SHA-256"], [60, 60, 140, 90, 400, 200])
        v.addWidget(self.t)

    def _elegir(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta de salida")
        if d:
            self.carpeta.setText(d)

    def refrescar(self):
        if not self.pid:
            return
        if not self.firmantes.toPlainText().strip():
            u = self.sv.u
            self.firmantes.setPlainText(f"{u.nombre} | {u.cargo or 'Responsable de Evaluación'}")
        self.t.setRowCount(0)
        for i in self.sv.historial_informes(self.pid):
            r = self.t.rowCount()
            self.t.insertRow(r)
            for c, val in enumerate([i["version"], i["tipo"], i["generado"], i["generado_por"], i["ruta"], i["sha256"][:24] + "…"]):
                self.t.setItem(r, c, item(val))
        self.b_final.setEnabled(self.sv.u.puede("informe") and self.m.proceso["estado"] != "CERRADO")
        self.b_borr.setEnabled(self.sv.u.puede("informe") or self.sv.u.puede("informe.borrador"))
        self.b_reabrir.setEnabled(self.sv.u.puede("decidir") and self.m.proceso["estado"] == "CERRADO")

    @seguro
    def generar(self, borrador):
        if not self.carpeta.text():
            self._elegir()
        if not self.carpeta.text():
            return
        firm = [tuple(x.strip() for x in (ln.split("|") + [""])[:2]) for ln in self.firmantes.toPlainText().splitlines() if ln.strip()]
        if borrador is False and QMessageBox.question(self, "Emitir informe final", "El proceso quedará CERRADO. ¿Emitir el informe final?") != QMessageBox.StandardButton.Yes:
            return
        docx, xlsx = self.sv.exportar_informes(self.pid, self.carpeta.text(), firm, forzar_borrador=borrador)
        self.m.recargar_proceso()
        self.refrescar()
        QMessageBox.information(self, "Informes generados", f"Informe: {docx}\nLibro de tablas: {xlsx}")

    @seguro
    def reabrir(self, *_):
        from PyQt6.QtWidgets import QInputDialog
        txt, ok = QInputDialog.getMultiLineText(self, "Reabrir proceso", "Justificación (queda en la bitácora):")
        if ok:
            self.sv.reabrir(self.pid, txt)
            self.m.recargar_proceso()
            self.m.refrescar_todo()
