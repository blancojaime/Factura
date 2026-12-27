"""Interfaz gráfica del Emisor de Licencias."""
import os
import subprocess
import sys
from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (QInputDialog, QApplication, QCheckBox, QComboBox, QDateEdit, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
                               QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget, QHeaderView, QAbstractItemView)

from . import APP_NAME, __version__, core

QSS = """
* { font-family: "Segoe UI", "Noto Sans", Arial; font-size: 10pt; color: #1B2430; }
QMainWindow, QWidget#page { background: #F3F5F8; }
QLabel#titulo { font-size: 15pt; font-weight: 600; color: #1F3A5F; }
QLabel#ok { color: #2E7D5B; font-weight: 600; } QLabel#bad { color: #B3392F; font-weight: 600; } QLabel#warn { color: #B7791F; font-weight: 600; }
QPushButton { background: white; border: 1px solid #C9D2DE; border-radius: 4px; padding: 7px 16px; }
QPushButton:hover { border-color: #2F5D8A; background: #EEF3F9; }
QPushButton#primary { background: #2F5D8A; color: white; border: 1px solid #1F3A5F; font-weight: 600; }
QPushButton#primary:hover { background: #1F3A5F; }
QLineEdit, QComboBox, QDateEdit, QSpinBox, QPlainTextEdit { background: white; border: 1px solid #C9D2DE; border-radius: 4px; padding: 5px 7px; }
QTableWidget { background: white; alternate-background-color: #F6F8FB; border: 1px solid #C9D2DE; }
QHeaderView::section { background: #1F3A5F; color: white; padding: 5px; border: none; font-weight: 600; }
QTabWidget::pane { border: 1px solid #C9D2DE; background: white; top: -1px; }
QTabBar::tab { background: #E3E9F1; padding: 8px 18px; border: 1px solid #C9D2DE; border-bottom: none; margin-right: 2px; }
QTabBar::tab:selected { background: white; font-weight: 600; color: #1F3A5F; }
"""


def open_path(p):
    p = str(p)
    if os.name == "nt":
        os.startfile(p)  # noqa
    else:
        subprocess.Popen(["xdg-open", p])


def titulo(t, s=""):
    w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(0, 0, 0, 6)
    a = QLabel(t); a.setObjectName("titulo"); l.addWidget(a)
    if s:
        b = QLabel(s); b.setWordWrap(True); b.setStyleSheet("color:#5B6573"); l.addWidget(b)
    return w


def msg(parent, texto, error=False):
    (QMessageBox.warning if error else QMessageBox.information)(parent, APP_NAME, texto)


class Ventana(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{__version__}")
        self.resize(980, 700)
        self.priv = core.load_private()
        tabs = QTabWidget()
        self.setCentralWidget(tabs)
        tabs.addTab(self._emitir(), "1. Emitir licencia")
        tabs.addTab(self._historial(), "2. Historial")
        tabs.addTab(self._verificar(), "3. Verificar")
        tabs.addTab(self._clave(), "4. Clave de firma")
        self.tabs = tabs
        self.auto_clave(silencioso=True)
        self.pintar_clave()
        if self.priv is None or not self.clave_ok():
            tabs.setCurrentIndex(3)

    # ------------------------------------------------------------------ emitir
    def _emitir(self):
        w = QWidget(); w.setObjectName("page"); l = QVBoxLayout(w)
        l.addWidget(titulo("Emitir licencia", "Pida al cliente el CÓDIGO DE INSTALACIÓN que muestra SIIM 2026 (pantalla de Activación) y escríbalo aquí."))
        self.estado = QLabel(); l.addWidget(self.estado)
        f = QFormLayout(); f.setVerticalSpacing(10)
        self.codigo = QLineEdit(); self.codigo.setPlaceholderText("XXXX-XXXX-XXXX-XXXX"); self.codigo.setMaxLength(19); self.codigo.setStyleSheet("font-size:15pt;font-weight:700;letter-spacing:2px;")
        self.cliente = QLineEdit(); self.cliente.setPlaceholderText("GAM de …")
        self.tipo = QComboBox()
        for k, v in (("dias", "Por días (desde hoy)"), ("fecha", "Hasta una fecha"), ("perpetua", "Perpetua (sin vencimiento)")):
            self.tipo.addItem(v, k)
        self.dias = QSpinBox(); self.dias.setRange(1, 3650); self.dias.setValue(365); self.dias.setSuffix(" días")
        self.fecha = QDateEdit(); self.fecha.setCalendarPopup(True); self.fecha.setDisplayFormat("dd/MM/yyyy"); self.fecha.setDate(QDate.currentDate().addYears(1))
        self.universal = QCheckBox("Licencia institucional (válida en cualquier equipo; sólo bajo contrato)")
        self.plan = QLineEdit("COMPLETO")
        for t, x in (("Código de instalación", self.codigo), ("Cliente / municipio", self.cliente), ("Vigencia", self.tipo), ("Días", self.dias), ("Vence el", self.fecha), ("", self.universal), ("Observación / plan", self.plan)):
            f.addRow(t, x)
        l.addLayout(f)
        self.tipo.currentIndexChanged.connect(self.vig)
        self.universal.toggled.connect(lambda v: self.codigo.setEnabled(not v))
        self.vig()
        h = QHBoxLayout()
        b = QPushButton("Emitir licencia"); b.setObjectName("primary"); b.clicked.connect(self.emitir); h.addWidget(b); h.addStretch(1)
        l.addLayout(h)
        self.salida = QPlainTextEdit(); self.salida.setReadOnly(True); self.salida.setPlaceholderText("Aquí aparecerá el texto de la licencia generada."); self.salida.setMaximumHeight(120)
        l.addWidget(self.salida)
        h2 = QHBoxLayout()
        self.b_copiar = QPushButton("Copiar texto de la licencia"); self.b_copiar.clicked.connect(lambda: QApplication.clipboard().setText(self.salida.toPlainText()))
        self.b_carpeta = QPushButton("Abrir carpeta del archivo .siimlic"); self.b_carpeta.clicked.connect(lambda: self.ultimo and open_path(self.ultimo.parent))
        self.b_guardar = QPushButton("Guardar copia en…"); self.b_guardar.clicked.connect(self.guardar_en)
        for x in (self.b_copiar, self.b_carpeta, self.b_guardar):
            h2.addWidget(x)
        h2.addStretch(1)
        l.addLayout(h2)
        self.ultimo = None
        l.addStretch(1)
        return w

    def vig(self):
        k = self.tipo.currentData()
        self.dias.setEnabled(k == "dias"); self.fecha.setEnabled(k == "fecha")

    def emitir(self):
        try:
            if self.priv is None:
                raise core.LicError("No hay clave de firma. Vaya a la pestaña «4. Clave de firma» e importe su clave privada.")
            k = self.tipo.currentData()
            texto, arch = core.emitir(self.priv, self.codigo.text(), self.cliente.text(), dias=self.dias.value() if k == "dias" else None,
                                      vence=self.fecha.date().toString("yyyy-MM-dd") if k == "fecha" else None, perpetua=(k == "perpetua"), universal=self.universal.isChecked(), plan=self.plan.text() or "COMPLETO")
        except (core.LicError, ValueError) as e:
            msg(self, str(e), True); return
        self.ultimo = arch
        self.salida.setPlainText(texto)
        self.cargar_historial()
        msg(self, f"Licencia emitida para {self.cliente.text().strip()}.\n\nArchivo: {arch}\n\nEnvíe al cliente el archivo .siimlic (o el texto) por correo o WhatsApp.")

    def guardar_en(self):
        if not self.ultimo:
            return
        fn, _ = QFileDialog.getSaveFileName(self, "Guardar licencia", self.ultimo.name, "Licencia SIIM (*.siimlic)")
        if fn:
            open(fn, "w", encoding="utf-8").write(self.salida.toPlainText())

    # ------------------------------------------------------------------ historial
    def _historial(self):
        w = QWidget(); w.setObjectName("page"); l = QVBoxLayout(w)
        l.addWidget(titulo("Historial de licencias emitidas", "Se guarda en su computadora (registro.csv). Haga doble clic para abrir el archivo."))
        self.tabla = QTableWidget(0, 5)
        self.tabla.setHorizontalHeaderLabels(["Fecha", "Cliente", "Código de instalación", "Vence", "Archivo"])
        self.tabla.setAlternatingRowColors(True); self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers); self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.horizontalHeader().setStretchLastSection(True); self.tabla.verticalHeader().setVisible(False)
        self.tabla.itemDoubleClicked.connect(lambda it: self.abrir_fila(it.row()))
        l.addWidget(self.tabla)
        self.cargar_historial()
        return w

    def cargar_historial(self):
        rows = core.registro()
        self.tabla.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for j, k in enumerate(("fecha_emision", "cliente", "codigo", "vence", "archivo")):
                self.tabla.setItem(i, j, QTableWidgetItem(r.get(k, "")))
        self.tabla.resizeColumnsToContents()

    def abrir_fila(self, i):
        p = self.tabla.item(i, 4).text()
        if os.path.exists(p):
            open_path(os.path.dirname(p))

    # ------------------------------------------------------------------ verificar
    def _verificar(self):
        w = QWidget(); w.setObjectName("page"); l = QVBoxLayout(w)
        l.addWidget(titulo("Verificar una licencia", "Compruebe que un archivo .siimlic fue firmado con su clave y vea a quién y hasta cuándo está emitido."))
        b = QPushButton("Elegir archivo .siimlic…"); b.clicked.connect(self.verificar); l.addWidget(b, 0, Qt.AlignLeft)
        self.ver = QPlainTextEdit(); self.ver.setReadOnly(True); l.addWidget(self.ver)
        return w

    def verificar(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Licencia", "", "Licencia SIIM (*.siimlic *.txt)")
        if not fn:
            return
        try:
            if self.priv is None:
                raise core.LicError("Primero cargue su clave de firma (pestaña 4).")
            d = core.verificar(open(fn, encoding="utf-8").read(), self.priv)
            self.ver.setPlainText("✔ FIRMA VÁLIDA\n\n" + "\n".join(f"{k}: {v}" for k, v in d.items()))
        except (core.LicError, OSError) as e:
            self.ver.setPlainText("✖ " + str(e))

    # ------------------------------------------------------------------ clave
    def _clave(self):
        w = QWidget(); w.setObjectName("page"); l = QVBoxLayout(w)
        l.addWidget(titulo("Clave de firma", "La clave privada es lo que permite fabricar licencias válidas. Protéjala: no la envíe a clientes ni la suba a internet."))
        self.clave_lbl = QLabel(); self.clave_lbl.setWordWrap(True); l.addWidget(self.clave_lbl)
        h = QHBoxLayout()
        for t, s in (("Buscar clave automáticamente", lambda: self.auto_clave()), ("Importar clave privada…", self.importar), ("Guardar copia de seguridad…", self.exportar), ("Generar clave NUEVA…", self.nueva)):
            b = QPushButton(t); b.clicked.connect(s); h.addWidget(b)
        h.addStretch(1)
        l.addLayout(h)
        n = QLabel("• <b>Importar</b>: use el archivo <i>CLAVE_PRIVADA_SIIM…pem</i> que le entregó el desarrollador del sistema.<br>"
                   "• <b>Copia de seguridad</b>: guarde el archivo en un USB y en un lugar seguro; si lo pierde no podrá emitir licencias.<br>"
                   "• <b>Generar clave nueva</b>: sólo si perdió la anterior. Las instalaciones de SIIM 2026 hechas con la clave anterior <u>no aceptarán</u> las licencias nuevas; habría que recompilar el instalador con la clave pública nueva.")
        n.setWordWrap(True); n.setTextFormat(Qt.RichText); l.addWidget(n); l.addStretch(1)
        return w

    def clave_ok(self):
        return self.priv is not None and (core.resource_pub_pem() is None or core.clave_coincide_con_app(self.priv))

    def auto_clave(self, silencioso=False):
        if self.clave_ok():
            return True
        p = core.buscar_clave_automatica()
        if p is None:
            if not silencioso:
                msg(self, "No se encontró la clave en Descargas, Escritorio ni Documentos.\nUse «Importar clave privada…» y elija CLAVE_PRIVADA_SIIM_NO_COMPARTIR.pem.", True)
            return False
        try:
            self.priv = core.import_private(p)
        except core.LicError:
            return False
        if not silencioso:
            msg(self, f"Clave encontrada e importada:\n{p}")
        self.pintar_clave()
        return True

    def pedir_contrasena(self, primera=False):
        """Clave de firma incluida en el programa: se desbloquea una sola vez con la contraseña del proveedor."""
        if core.paquete_clave_path() is None:
            return False
        for _ in range(5):
            txt, ok = QInputDialog.getText(self, "Contraseña del emisor", "Escriba la contraseña del emisor de licencias\n(la recibió del desarrollador; se pide una sola vez):", QLineEdit.Password)
            if not ok:
                return False
            try:
                self.priv = core.activar_clave_incluida(txt)
            except core.LicError as e:
                msg(self, str(e), True)
                continue
            self.pintar_clave()
            if not primera:
                msg(self, "Clave de firma lista.")
            return True
        return False

    def pintar_clave(self):
        if self.priv is None:
            self.clave_lbl.setText("⚠ No hay clave cargada. Importe su clave privada para poder emitir licencias."); self.clave_lbl.setObjectName("bad")
            self.estado.setText("⚠ Falta cargar la clave de firma (pestaña 4)."); self.estado.setObjectName("bad")
        else:
            ok = core.clave_coincide_con_app(self.priv)
            fp = core.fingerprint(self.priv)
            txt = f"✔ Clave cargada. Huella: {fp}"
            if core.resource_pub_pem() is not None:
                txt += "\n" + ("✔ Corresponde a la clave pública incluida en SIIM 2026: las licencias serán aceptadas." if ok else "✖ NO corresponde a la clave pública de SIIM 2026 incluida con este emisor: las licencias que emita NO serán aceptadas por esa versión.")
            self.clave_lbl.setText(txt); self.clave_lbl.setObjectName("ok" if ok or core.resource_pub_pem() is None else "bad")
            self.estado.setText(f"Clave de firma lista (huella {fp})" + ("" if ok or core.resource_pub_pem() is None else " – ¡NO coincide con la app!")); self.estado.setObjectName("ok" if ok else "warn")
        for x in (self.clave_lbl, self.estado):
            x.style().unpolish(x); x.style().polish(x)

    def importar(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Clave privada", "", "Clave (*.pem)")
        if fn:
            try:
                self.priv = core.import_private(fn)
            except core.LicError as e:
                msg(self, str(e), True); return
            self.pintar_clave(); msg(self, "Clave importada.")

    def exportar(self):
        if self.priv is None:
            return
        fn, _ = QFileDialog.getSaveFileName(self, "Copia de seguridad", "CLAVE_PRIVADA_SIIM_COPIA.pem", "Clave (*.pem)")
        if fn:
            core.export_private(fn); msg(self, "Copia guardada. Guárdela en un lugar seguro.")

    def nueva(self):
        if QMessageBox.question(self, "Generar clave nueva", "Esto reemplaza su clave actual.\nLas licencias emitidas con la clave anterior siguen válidas sólo en las apps compiladas con esa clave.\n\n¿Continuar?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.priv = core.generate_new(); self.pintar_clave()
            msg(self, "Clave nueva creada. Entregue la clave PÚBLICA (license_public.pem en la carpeta de datos del emisor) al desarrollador para recompilar SIIM 2026.")


def selftest():
    import tempfile
    os.environ["SIIM_VENDOR_DIR"] = tempfile.mkdtemp()
    core.resource_pub_pem = lambda: None          # la autoprueba usa una clave temporal, no la de producción
    key = core.generate_new()
    texto, arch = core.emitir(key, "21D9-8F59-6D4F-2152", "Prueba", dias=30)
    assert core.verificar(texto, key)["cliente"] == "Prueba" and arch.exists() and core.registro()
    print("SELFTEST OK")
    return 0


def main():
    if "--selftest" in sys.argv:
        return selftest()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(QSS)
    w = Ventana(); w.show()
    return app.exec()
