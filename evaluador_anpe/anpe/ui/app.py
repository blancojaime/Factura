"""Ventana principal, acceso, administración de usuarios y bitácora."""
from __future__ import annotations

import logging
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (QApplication, QComboBox, QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout, QInputDialog, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSplitter, QTabWidget, QVBoxLayout, QWidget)

from .. import seguridad as S
from ..db.securedb import ClaveIncorrecta, SecureDB
from ..rules import catalogo as C
from ..servicios import Servicio
from .comun import ESTILO, ROJO, VERDE, combo, item, seguro, tabla
from .pasos import Paso1, Paso2, Paso3, Paso4, Paso5, PasoInformes

APP = "Evaluador ANPE – D.S. N° 0181"


def datos_app() -> Path:
    base = Path(os.environ.get("APPDATA") or Path.home() / ".local/share") / "EvaluadorANPE"
    base.mkdir(parents=True, exist_ok=True)
    return base


# ====================================================================== Acceso
class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP} – Acceso")
        self.setMinimumWidth(520)
        self.cfg = QSettings("EvaluadorANPE", "app")
        self.db = self.us = self.usuario = None
        v = QVBoxLayout(self)
        t = QLabel("<h2 style='color:#12304f'>Evaluador de Propuestas ANPE</h2><span style='color:#4a5b6c'>Apoyo Nacional a la Producción y Empleo · SICOES / RUPE · D.S. N° 0181 (NB-SABS)</span>")
        v.addWidget(t)
        f = QFormLayout()
        self.ruta = QLineEdit(self.cfg.value("ruta", str(datos_app() / "evaluaciones.anpedb")))
        b = QPushButton("…")
        b.setMaximumWidth(30)
        b.clicked.connect(self._abrir)
        h = QHBoxLayout()
        h.addWidget(self.ruta)
        h.addWidget(b)
        self.clave = QLineEdit()
        self.clave.setEchoMode(QLineEdit.EchoMode.Password)
        self.user = QLineEdit(self.cfg.value("usuario", ""))
        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        f.addRow("Base de datos cifrada", h)
        f.addRow("Clave de la base de datos", self.clave)
        f.addRow("Usuario", self.user)
        f.addRow("Contraseña", self.pwd)
        v.addLayout(f)
        self.msg = QLabel()
        self.msg.setStyleSheet("color:#a40000;font-weight:bold")
        self.msg.setWordWrap(True)
        v.addWidget(self.msg)
        h = QHBoxLayout()
        bn = QPushButton("Crear nueva base de datos…")
        bn.clicked.connect(self.crear)
        bi = QPushButton("Ingresar")
        bi.setDefault(True)
        bi.clicked.connect(self.ingresar)
        h.addWidget(bn)
        h.addStretch()
        h.addWidget(bi)
        v.addLayout(h)
        self.pwd.returnPressed.connect(self.ingresar)

    def _abrir(self):
        r, _ = QFileDialog.getOpenFileName(self, "Base de datos", str(datos_app()), "Base ANPE (*.anpedb)")
        if r:
            self.ruta.setText(r)

    def ingresar(self):
        try:
            if not Path(self.ruta.text()).exists():
                raise FileNotFoundError("La base de datos no existe. Use «Crear nueva base de datos…».")
            db = SecureDB(self.ruta.text(), self.clave.text())
            us = S.Usuarios(db, S.Bitacora(db))
            u = us.autenticar(self.user.text(), self.pwd.text())
        except ClaveIncorrecta as e:
            self.msg.setText(str(e))
            return
        except (S.AuthError, FileNotFoundError, ValueError) as e:
            self.msg.setText(str(e))
            return
        self.db, self.us, self.usuario = db, us, u
        self.cfg.setValue("ruta", self.ruta.text())
        self.cfg.setValue("usuario", self.user.text())
        self.accept()

    def crear(self):
        ruta, _ = QFileDialog.getSaveFileName(self, "Nueva base de datos", str(datos_app() / "evaluaciones.anpedb"), "Base ANPE (*.anpedb)")
        if not ruta:
            return
        d = QDialog(self)
        d.setWindowTitle("Crear base de datos y administrador")
        f = QFormLayout(d)
        c1, c2, u, n, p1, p2 = (QLineEdit() for _ in range(6))
        for w in (c1, c2, p1, p2):
            w.setEchoMode(QLineEdit.EchoMode.Password)
        for et, w in (("Clave de la base de datos (mín. 10)", c1), ("Repita la clave", c2), ("Usuario administrador", u), ("Nombre completo", n),
                      ("Contraseña (mín. 8, letras y números)", p1), ("Repita la contraseña", p2)):
            f.addRow(et, w)
        chk = QCheckBox("Crear también un usuario Responsable de Evaluación (necesario para registrar procesos)")
        chk.setChecked(True)
        ur = QLineEdit()
        ur.setPlaceholderText("usuario del responsable (ej.: responsable)")
        f.addRow(chk)
        f.addRow("Usuario Responsable (misma contraseña inicial)", ur)
        chk.toggled.connect(ur.setEnabled)
        aviso = QLabel("⚠ La clave de la base de datos cifra TODO el archivo. Si la pierde, los datos no se pueden recuperar.")
        aviso.setWordWrap(True)
        f.addRow(aviso)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept)
        bb.rejected.connect(d.reject)
        f.addRow(bb)
        if not d.exec():
            return
        try:
            if len(c1.text()) < 10 or c1.text() != c2.text() or p1.text() != p2.text():
                raise ValueError("La clave de la BD (mín. 10 caracteres) o la contraseña no coinciden.")
            db = SecureDB(ruta, c1.text(), crear=True)
            us = S.Usuarios(db, S.Bitacora(db))
            us.crear(u.text(), n.text() or u.text(), "ADMIN", p1.text(), "Administrador")
            if chk.isChecked():
                nombre_r = ur.text().strip() or "responsable"
                us.crear(nombre_r, n.text() or nombre_r, "RESPONSABLE", p1.text(), "Responsable de Evaluación")
            db.close()
        except (ValueError, FileExistsError) as e:
            QMessageBox.warning(self, "No se pudo crear", str(e))
            return
        self.ruta.setText(ruta)
        self.user.setText(u.text())
        self.msg.setText("Base creada. Ingrese con la clave de la base de datos y su usuario. " + ("Para registrar procesos use el usuario Responsable (misma contraseña inicial; cámbiela en Archivo → Cambiar mi contraseña)." if chk.isChecked() else "Cree un usuario Responsable en Administración → Usuarios y roles."))


# ====================================================================== Nuevo proceso
class NuevoProcesoDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Nuevo proceso de contratación ANPE")
        self.setMinimumWidth(620)
        f = QFormLayout(self)
        self.modelo = combo([(m.clave, f"{m.id}. {m.nombre}") for m in sorted(C.MODELOS.values(), key=lambda m: m.id)])
        self.variante, self.metodo, self.forma = QComboBox(), QComboBox(), QComboBox()
        self.cuce, self.entidad, self.objeto = QLineEdit(), QLineEdit(), QLineEdit()
        self.cuce.setPlaceholderText("24-0123-00-1234567-1-1")
        self.precio = QDoubleSpinBox()
        self.precio.setRange(0, 1e12)
        self.precio.setGroupSeparatorShown(True)
        self.nota = QLabel()
        self.nota.setWordWrap(True)
        self.nota.setStyleSheet("color:#444;font-style:italic")
        for et, w in (("Modelo de DBC ANPE", self.modelo), ("", self.nota), ("Variante", self.variante), ("CUCE", self.cuce), ("Entidad convocante", self.entidad),
                      ("Objeto", self.objeto), ("Precio Referencial (Bs)", self.precio), ("Método de selección y adjudicación", self.metodo), ("Forma de adjudicación", self.forma)):
            f.addRow(et, w)
        self.modelo.currentIndexChanged.connect(self._modelo)
        self._modelo()
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def _modelo(self):
        m = C.MODELOS[self.modelo.currentData()]
        self.nota.setText(m.notas)
        for cb, ops in ((self.variante, [("", "—")] + list(m.variantes)), (self.metodo, [(k, C.METODOS[k]) for k in m.metodos]), (self.forma, [(k, C.FORMAS_ADJ[k]) for k in m.formas_adj])):
            cb.clear()
            for v, e in ops:
                cb.addItem(e, v)

    def datos(self):
        return {"modelo": self.modelo.currentData(), "variante": self.variante.currentData() or "", "cuce": self.cuce.text(), "entidad": self.entidad.text(),
                "objeto": self.objeto.text(), "precio_referencial": self.precio.value(), "metodo": self.metodo.currentData(), "forma_adjudicacion": self.forma.currentData()}


# ====================================================================== Administración
class UsuariosDialog(QDialog):
    def __init__(self, parent, us: S.Usuarios, actual: S.Usuario):
        super().__init__(parent)
        self.us, self.actual = us, actual
        self.setWindowTitle("Usuarios y roles")
        self.resize(700, 420)
        v = QVBoxLayout(self)
        self.t = tabla(["Usuario", "Nombre", "Cargo", "Rol", "Activo"], [120, 200, 180, 170, 60])
        v.addWidget(self.t)
        h = QHBoxLayout()
        for txt, fn in (("+ Nuevo usuario", self.nuevo), ("Restablecer contraseña", self.reset), ("Activar / desactivar", self.toggle)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        h.addStretch()
        v.addLayout(h)
        self.cargar()

    def cargar(self):
        self.t.setRowCount(0)
        for u in self.us.listar():
            r = self.t.rowCount()
            self.t.insertRow(r)
            for c, val in enumerate([u["usuario"], u["nombre"], u["cargo"], S.ROLES[u["rol"]], "Sí" if u["activo"] else "No"]):
                self.t.setItem(r, c, item(val, VERDE if (c == 4 and u["activo"]) else (ROJO if c == 4 else None)))

    @seguro
    def nuevo(self, *_):
        d = QDialog(self)
        d.setWindowTitle("Nuevo usuario")
        f = QFormLayout(d)
        u, n, cg, p = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        p.setEchoMode(QLineEdit.EchoMode.Password)
        rol = combo([(k, v) for k, v in S.ROLES.items()], "COMISION")
        for et, w in (("Usuario", u), ("Nombre completo", n), ("Cargo", cg), ("Rol", rol), ("Contraseña inicial", p)):
            f.addRow(et, w)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept)
        bb.rejected.connect(d.reject)
        f.addRow(bb)
        if d.exec():
            self.us.crear(u.text(), n.text(), rol.currentData(), p.text(), cg.text(), self.actual.usuario)
            self.cargar()

    def _sel(self):
        r = self.t.currentRow()
        if r < 0:
            raise ValueError("Seleccione un usuario.")
        return self.t.item(r, 0).text()

    @seguro
    def reset(self, *_):
        u = self._sel()
        p, ok = QInputDialog.getText(self, "Nueva contraseña", f"Nueva contraseña para {u}:", QLineEdit.EchoMode.Password)
        if ok:
            self.us.cambiar_password(u, p, self.actual.usuario)
            QMessageBox.information(self, "Listo", "Contraseña actualizada.")

    @seguro
    def toggle(self, *_):
        u = self._sel()
        act = [x for x in self.us.listar() if x["usuario"] == u][0]["activo"]
        self.us.activar(u, not act, self.actual.usuario)
        self.cargar()


class BitacoraDialog(QDialog):
    def __init__(self, parent, bit: S.Bitacora, solo_usuario=None):
        super().__init__(parent)
        self.setWindowTitle("Bitácora de auditoría")
        self.resize(980, 520)
        v = QVBoxLayout(self)
        ok, malo = bit.verificar_cadena()
        l = QLabel("✔ Cadena de hashes íntegra: ningún registro fue alterado." if ok else f"✖ ALERTA: la bitácora fue alterada (primer registro inconsistente: #{malo}).")
        l.setStyleSheet(f"font-weight:bold;color:{'#006100' if ok else '#a00'}")
        v.addWidget(l)
        t = tabla(["#", "Fecha", "Usuario", "Acción", "Entidad", "Detalle"], [50, 140, 90, 190, 90, 400])
        for r in bit.listar(1000, solo_usuario):
            i = t.rowCount()
            t.insertRow(i)
            for c, val in enumerate([r["id"], r["fecha"], r["usuario"], r["accion"], f"{r['entidad']} {r['entidad_id'] or ''}", r["detalle"]]):
                t.setItem(i, c, item(val, ROJO if "FALLIDO" in r["accion"] else None))
        v.addWidget(t)


# ====================================================================== Ventana principal
class MainWindow(QMainWindow):
    def __init__(self, db: SecureDB, us: S.Usuarios, usuario: S.Usuario):
        super().__init__()
        self.db, self.us, self.usuario = db, us, usuario
        self.sv = Servicio(db, usuario)
        self.pid = None
        self.proceso = None
        self.setWindowTitle(f"{APP} – {usuario.nombre} ({S.ROLES[usuario.rol]})")
        self.resize(1400, 860)
        sp = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(sp)
        izq = QWidget()
        li = QVBoxLayout(izq)
        li.addWidget(QLabel("<b>Procesos</b>"))
        self.lista = QListWidget()
        self.lista.currentRowChanged.connect(self._sel)
        li.addWidget(self.lista)
        self.b_nuevo = QPushButton("+ Nuevo proceso")
        self.b_nuevo.clicked.connect(self.nuevo)
        li.addWidget(self.b_nuevo)
        self.b_resp = QPushButton("Crear usuario Responsable…")
        self.b_resp.setToolTip("El Administrador no registra procesos: cree un usuario con rol Responsable de Evaluación")
        self.b_resp.clicked.connect(self.usuarios)
        self.b_resp.setVisible(self.usuario.puede("usuarios"))
        li.addWidget(self.b_resp)
        sp.addWidget(izq)
        der = QWidget()
        lv = QVBoxLayout(der)
        self.cab = QLabel(self._texto_inicial())
        self.cab.setStyleSheet("font-size:13px;padding:8px;background:#ffffff;border:1px solid #b8c4d2;border-left:5px solid #1f6fb2;border-radius:3px")
        self.cab.setWordWrap(True)
        lv.addWidget(self.cab)
        self.tabs = QTabWidget()
        self.pasos = [Paso1(self), Paso2(self), Paso3(self), Paso4(self), Paso5(self), PasoInformes(self)]
        for p, nombre in zip(self.pasos, ["1 · Proceso y actividades previas", "2 · Propuestas y apertura (V-1)", "3 · Evaluación preliminar",
                                          "4 · Evaluación económica y técnica", "5 · Recomendación", "6 · Informes"]):
            self.tabs.addTab(p, nombre)
        self.tabs.currentChanged.connect(lambda i: self.pasos[i].refrescar())
        lv.addWidget(self.tabs)
        sp.addWidget(der)
        sp.setSizes([280, 1120])
        self.statusBar().showMessage("Listo.")
        self._menu()
        self.cargar_lista()
        self.tabs.setEnabled(False)

    def _menu(self):
        m = self.menuBar()
        a = m.addMenu("&Archivo")
        for txt, fn, perm in (("Nuevo proceso…", self.nuevo, "proceso.crear"), ("Cambiar mi contraseña…", self.cambiar_pwd, None), ("Respaldo de la base…", self.respaldo, None),
                              ("Salir", self.close, None)):
            act = QAction(txt, self)
            act.triggered.connect(fn)
            if perm and not self.usuario.puede(perm):
                act.setEnabled(False)
            a.addAction(act)
        if self.usuario.puede("usuarios"):
            ad = m.addMenu("&Administración")
            for txt, fn in (("Usuarios y roles…", self.usuarios), ("Bitácora de auditoría…", self.bitacora)):
                act = QAction(txt, self)
                act.triggered.connect(fn)
                ad.addAction(act)
        elif self.usuario.puede("bitacora.propia"):
            act = QAction("Mi actividad (bitácora)…", self)
            act.triggered.connect(lambda: BitacoraDialog(self, S.Bitacora(self.db), self.usuario.usuario).exec())
            m.addAction(act)
        ay = m.addMenu("A&yuda")
        act = QAction("Acerca de / aviso normativo", self)
        act.triggered.connect(lambda: QMessageBox.information(self, "Aviso", (
            "Herramienta de apoyo a la Comisión de Calificación / Responsable de Evaluación.\n\n"
            "Las decisiones (descalificación, adjudicación o declaratoria desierta) son responsabilidad de los servidores públicos que firman el informe. "
            "Verifique los parámetros contra el DBC vigente del proceso (formularios, márgenes de preferencia, ponderaciones).\n\n"
            "La firma digital se valida en https://validar.firmadigital.bo")))
        ay.addAction(act)

    # ---- util
    def status(self, txt):
        self.statusBar().showMessage(txt, 12000)

    def _texto_inicial(self):
        if not self.usuario.puede("proceso.crear"):
            if self.usuario.puede("usuarios"):
                return ("<b>Sesión de Administrador.</b> Por separación de funciones, el Administrador gestiona usuarios y auditoría, pero no registra ni evalúa procesos.<br>"
                        "Para comenzar: <b>Administración → Usuarios y roles → «+ Nuevo usuario»</b>, cree un usuario con rol <b>Responsable de Evaluación</b>, "
                        "cierre sesión e ingrese con ese usuario.")
            return "Seleccione un proceso de la lista para evaluarlo. Su rol no permite crear procesos."
        return "Seleccione un proceso o pulse <b>«+ Nuevo proceso»</b> para comenzar."

    def cargar_lista(self, seleccionar=None):
        self.lista.blockSignals(True)
        self.lista.clear()
        for p in self.sv.listar_procesos():
            it = QListWidgetItem(f"{p['cuce']}\n{p['objeto'][:44]}" + ("  🔒" if p["estado"] == "CERRADO" else ""))
            it.setData(Qt.ItemDataRole.UserRole, p["id"])
            self.lista.addItem(it)
        self.lista.blockSignals(False)
        self.b_nuevo.setEnabled(self.usuario.puede("proceso.crear"))
        if seleccionar:
            for i in range(self.lista.count()):
                if self.lista.item(i).data(Qt.ItemDataRole.UserRole) == seleccionar:
                    self.lista.setCurrentRow(i)
                    return

    def _sel(self, row):
        if row < 0:
            return
        self.pid = self.lista.item(row).data(Qt.ItemDataRole.UserRole)
        self.recargar_proceso()
        self.tabs.setEnabled(True)
        self.refrescar_todo()

    def recargar_proceso(self):
        self.proceso = self.sv.obtener_proceso(self.pid)
        p = self.proceso
        mod = C.get_modelo(p["modelo"])
        est = "🔒 CERRADO" if p["estado"] == "CERRADO" else "En proceso"
        self.cab.setText(f"<b>CUCE {p['cuce']}</b> · {mod.id}. {mod.nombre} · {C.METODOS[p['metodo']]} · {C.FORMAS_ADJ[p['forma_adjudicacion']]} · "
                         f"Precio referencial <b>Bs {p['precio_referencial']:,.2f}</b> · {est}<br>{p['objeto']}")

    def refrescar_todo(self):
        self.pasos[self.tabs.currentIndex()].refrescar()

    @seguro
    def nuevo(self, *_):
        d = NuevoProcesoDialog(self)
        if d.exec():
            pid = self.sv.crear_proceso({**d.datos()})
            self.cargar_lista(pid)
            self.tabs.setCurrentIndex(0)

    @seguro
    def cambiar_pwd(self, *_):
        p, ok = QInputDialog.getText(self, "Cambiar contraseña", "Nueva contraseña (mín. 8, letras y números):", QLineEdit.EchoMode.Password)
        if ok:
            self.us.cambiar_password(self.usuario.usuario, p, self.usuario.usuario)
            QMessageBox.information(self, "Listo", "Contraseña actualizada.")

    @seguro
    def respaldo(self, *_):
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar respaldo cifrado", f"respaldo_{datetime.now():%Y%m%d_%H%M}.anpedb", "Base ANPE (*.anpedb)")
        if ruta:
            self.db.flush()
            shutil.copyfile(self.db.ruta, ruta)
            self.sv._log("RESPALDO", detalle=ruta)
            QMessageBox.information(self, "Respaldo", "Respaldo cifrado creado (requiere la misma clave de base de datos).")

    def usuarios(self, *_):
        UsuariosDialog(self, self.us, self.usuario).exec()

    def bitacora(self, *_):
        BitacoraDialog(self, S.Bitacora(self.db)).exec()

    def closeEvent(self, e):
        try:
            self.sv._log("LOGOUT")
            self.db.close()
        finally:
            e.accept()


def main():
    logging.basicConfig(filename=str(datos_app() / "evaluador.log"), level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(ESTILO)
    app.setFont(QFont("Segoe UI", 10))
    app.setApplicationName(APP)
    while True:
        dlg = LoginDialog()
        if not dlg.exec():
            return 0
        w = MainWindow(dlg.db, dlg.us, dlg.usuario)
        w.show()
        return app.exec()


if __name__ == "__main__":
    sys.exit(main())
