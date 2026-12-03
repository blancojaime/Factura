"""Graba los videos de capacitación: maneja la aplicación REAL bajo Xvfb, captura la pantalla con ffmpeg y sincroniza la narración.
Uso (con DISPLAY ya apuntando a un Xvfb de 1280x860):  python grabar.py <id_video> <dir_wav> <dir_salida>"""
import json, os, shutil, subprocess, sys, tempfile, time, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(Path(__file__).parent))
VID, WAV, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
DATA = Path(tempfile.mkdtemp(prefix="jbvid_")); os.environ["SIGEP_DATA_DIR"] = str(DATA)
LLAVE_PRUEBA = os.environ.get("LLAVE_PRUEBA", "")        # llave privada de EJEMPLO para el video (no es la real)
EJ = ROOT / "ejemplos"
W, H = 1280, 860

import customtkinter as ctk                                    # noqa: E402
import tkinter as tk                                           # noqa: E402
from tkinter import ttk                                        # noqa: E402
from guiones import GUIONES                                    # noqa: E402
dur = json.loads((WAV / "duraciones.json").read_text())
ESC = GUIONES[VID]


class Rec:
    def __init__(self, root):
        self.root = root
        self.T0 = time.time()
        self.cues: list[tuple[float, Path]] = []
        self.ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-framerate", "12", "-video_size", f"{W}x{H}", "-i", os.environ["DISPLAY"] + "+0,0",
                                    "-draw_mouse", "1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p", str(OUT / f"{VID}_raw.mp4")], stdin=subprocess.PIPE)
        self.T0 = time.time()
        try:
            root.configure(cursor="arrow")
        except Exception:  # noqa: BLE001
            pass
        self.cap = ctk.CTkLabel(root, text="", fg_color="#0F2D4D", text_color="white", font=ctk.CTkFont(size=19, weight="bold"), height=46, anchor="w", padx=18)
        self.cap.place(relx=0, rely=1.0, anchor="sw", relwidth=1.0)
        self.overlay = None; self.toast_w = None; self.t0 = time.time(); self.d = 0.0

    # ---- tiempo ----
    def esperar(self, s):
        fin = time.time() + s
        while time.time() < fin:
            self.root.update(); time.sleep(0.03)

    def hasta(self, frac):                     # espera hasta una fracción de la narración de la escena
        self.esperar(max(0.0, self.t0 + frac * self.d - time.time()))

    # ---- ratón / teclado simulados ----
    def mover(self, w, dx=0, dy=0, pasos=14):
        self.root.update_idletasks()
        x = w.winfo_rootx() + w.winfo_width() // 2 + dx; y = w.winfo_rooty() + w.winfo_height() // 2 + dy
        out = subprocess.run(["xdotool", "getmouselocation"], capture_output=True, text=True).stdout
        try:
            cx = int(out.split()[0][2:]); cy = int(out.split()[1][2:])
        except Exception:                      # noqa: BLE001
            cx, cy = W // 2, H // 2
        for i in range(1, pasos + 1):
            f = i / pasos; f = f * f * (3 - 2 * f)
            subprocess.run(["xdotool", "mousemove", str(int(cx + (x - cx) * f)), str(int(cy + (y - cy) * f))])
            self.root.update(); time.sleep(0.02)
        self.esperar(0.35)

    def clic(self, w, **k):
        self.mover(w, **k)
        try:
            w.invoke()
        except Exception:                      # noqa: BLE001
            pass
        self.esperar(0.4)

    def tipear(self, e, texto, pausa=0.035):
        for ch in texto:
            try:
                e.insert("end", ch)
            except Exception:                  # noqa: BLE001
                e.insert(tk.END, ch)
            self.root.update(); time.sleep(pausa)

    def colocar(self, d, x, y, w=640, h=560):
        try:
            d.configure(cursor="arrow")
        except Exception:  # noqa: BLE001
            pass
        d.geometry(f"{w}x{h}+{x}+{y}"); self.esperar(0.45); d.geometry(f"{w}x{h}+{x}+{y}"); self.esperar(0.2)

    # ---- elementos visuales ----
    def slide(self, titulo, lineas, sub=None, imagen=None, logo=True):
        self.quitar_slide()
        f = ctk.CTkFrame(self.root, fg_color="#F3F6FA", corner_radius=0)
        f.place(x=0, y=0, relwidth=1, relheight=1)
        head = ctk.CTkFrame(f, fg_color="#1F3A5F", corner_radius=0, height=110); head.pack(fill="x")
        ctk.CTkLabel(head, text=titulo, font=ctk.CTkFont(size=30, weight="bold"), text_color="white").pack(anchor="w", padx=40, pady=(22, 0))
        if sub:
            ctk.CTkLabel(head, text=sub, font=ctk.CTkFont(size=16), text_color="#BFD3EA").pack(anchor="w", padx=40)
        ctk.CTkFrame(f, fg_color="#15803D", corner_radius=0, height=6).pack(fill="x")
        body = ctk.CTkFrame(f, fg_color="transparent")
        if lineas or imagen is not None:
            body.pack(fill="both", expand=True, padx=50, pady=24)
        for l in lineas:
            ctk.CTkLabel(body, text=l, font=ctk.CTkFont(size=30), text_color="#1F2937", anchor="w", justify="left", wraplength=1150).pack(anchor="w", pady=18)
        if imagen is not None:
            ctk.CTkLabel(body, image=imagen, text="").pack(pady=6)
        self.overlay = f; self.cap.lift(); self.root.update()
        return f

    def quitar_slide(self):
        if self.overlay is not None:
            self.overlay.destroy(); self.overlay = None; self.root.update()

    def toast(self, titulo, msg, seg=3.2):
        if self.toast_w is not None:
            self.toast_w.destroy()
        f = ctk.CTkFrame(self.root, fg_color="white", border_width=2, border_color="#15803D", corner_radius=10)
        f.place(relx=0.5, rely=0.45, anchor="center")
        ctk.CTkLabel(f, text=titulo, font=ctk.CTkFont(size=18, weight="bold"), text_color="#15803D").pack(padx=30, pady=(16, 4))
        ctk.CTkLabel(f, text=msg, font=ctk.CTkFont(size=16), text_color="#1F2937", justify="left", wraplength=520).pack(padx=30, pady=(0, 18))
        self.toast_w = f; f.lift(); self.root.update()
        self.root.after(int(seg * 1000), lambda: (f.destroy() if f.winfo_exists() else None))

    # ---- escenas ----
    def escena(self, sid, fn=None):
        sid_, titulo, _ = next(e for e in ESC if e[0] == sid)
        self.d = dur[f"{VID}__{sid}"]; self.t0 = time.time()
        self.cap.configure(text="  " + titulo)
        self.cues.append((self.t0 + 0.4 - self.T0, WAV / f"{VID}__{sid}.wav"))
        if fn:
            fn()
        self.hasta(1.0 + 0.45 / max(self.d, 1) * 1.0)
        self.esperar(0.8)

    def cerrar(self):
        self.esperar(1.0)
        self.ff.stdin.write(b"q"); self.ff.stdin.flush(); self.ff.wait(timeout=60)
        # pista de audio
        sr = 22050; total = int((time.time() - self.T0 + 1) * sr)
        buf = np.zeros(total, dtype=np.int16)
        for t, p in self.cues:
            with wave.open(str(p)) as w:
                assert w.getframerate() == sr, w.getframerate()
                a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            i = int(t * sr); buf[i:i + len(a)] = a[:max(0, total - i)]
        with wave.open(str(OUT / f"{VID}_audio.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(buf.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / f"{VID}_raw.mp4"), "-i", str(OUT / f"{VID}_audio.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
                        "-shortest", str(OUT / f"{VID}.mp4")], check=True)
        os.remove(OUT / f"{VID}_raw.mp4"); os.remove(OUT / f"{VID}_audio.wav")


def buscar(w, texto, clase=ctk.CTkButton):
    for c in w.winfo_children():
        if isinstance(c, clase):
            try:
                if texto in c.cget("text"):
                    return c
            except Exception:                  # noqa: BLE001
                pass
        r = buscar(c, texto, clase)
        if r is not None:
            return r
    return None


def preparar_app():
    from app.database.db import Database
    from app.ui.main_window import App
    app = App(Database(DATA / "video.db")); app.geometry(f"{W}x{H}+0+0"); app.update()
    return app


# ============================================================ videos
def v01(app, r):
    from app import licencia
    from app.ui.main_window import LicenseDialog
    import cryptography.hazmat.primitives.asymmetric.ed25519 as ed
    from cryptography.hazmat.primitives import serialization
    import base64
    from emisor_licencias import emitir_licencia
    r.escena("intro", lambda: r.slide("JB Reportes SIGEP", ["Capacitación en 5 videos breves:", "1 · Instalación y activación", "2 · Configuración inicial",
                                                            "3 · Carga y procesamiento de reportes", "4 · Tablas planas e informes ejecutivos", "5 · Emisión de licencias (administrador)"],
                                      sub="Consolidación de reportes SIGEP · Presupuesto y Tesorería · 100 % offline"))
    r.escena("instalar", lambda: r.slide("Instalación en Windows", ["1.  Descargue «JB_Reportes_SIGEP_Instalador.exe» desde la página de GitHub del proyecto.",
                                                                  "2.  Doble clic. Si Windows avisa: «Más información» → «Ejecutar de todas formas».",
                                                                  "3.  El instalador descarga e instala los componentes (requiere internet solo aquí).",
                                                                  "4.  Se crea un único icono verde en el Escritorio y en el menú Inicio.",
                                                                  "5.  Para desinstalar: Configuración de Windows → Aplicaciones → JB Reportes SIGEP."],
                                      sub="Un solo instalador · cierra la aplicación si estaba abierta"))
    r.quitar_slide()
    # llave de ejemplo para la demostración (NO es la llave real del administrador)
    priv = ed.Ed25519PrivateKey.generate()
    raw = priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    kp = DATA / "JB_clave_privada_ejemplo.key"; kp.write_text(base64.b64encode(raw).decode())
    licencia.PUBLIC_KEY_B64 = base64.b64encode(pub).decode()
    dlg = {}

    def prueba():
        d = LicenseDialog(app, licencia.estado()); dlg["d"] = d; r.colocar(d, 320, 50)
        r.hasta(0.55); r.clic(buscar(d, "Copiar"))
        r.hasta(0.95); r.mover(buscar(d, "Continuar"))
    r.escena("prueba", prueba)

    def invalida():
        d = dlg["d"]; r.mover(d.txt); r.tipear(d.txt, "JB1-eyJ2IjoxLCJjbGllbnRlIjoiWFgifQ.firma-incorrecta", 0.03)
        r.hasta(0.6); r.clic(buscar(d, "Activar"))
    r.escena("invalida", invalida)

    def valida():
        d = dlg["d"]; clave, _ = emitir_licencia(str(kp), "Gobierno Autónomo Municipal de Ejemplo", licencia.machine_id(), "2027-12-31")
        d.txt.delete("1.0", "end"); r.mover(d.txt); d.txt.insert("1.0", clave[:60] + "…"); app.update(); r.esperar(0.8)
        d.txt.delete("1.0", "end"); d.txt.insert("1.0", clave); app.update()
        r.hasta(0.35); r.mover(buscar(d, "Cargar archivo"))
        r.hasta(0.6); r.clic(buscar(d, "Activar"))
    r.escena("valida", valida)

    def barra():
        try:
            dlg["d"]._cerrar()
        except Exception:                      # noqa: BLE001
            pass
        app.update(); app._set_lic(licencia.estado()); app.update()
        r.mover(app.lic_lbl); r.hasta(0.5)
        r.mover(buscar(app, "Licencia…")); d2 = LicenseDialog(app, licencia.estado(), permitir_prueba=False); r.colocar(d2, 320, 50)
        r.hasta(0.9); d2._cerrar(); app.update()
    r.escena("barra", barra)
    r.escena("cierre", lambda: r.slide("¡Instalación y activación listas!", ["Siguiente video: Configuración inicial", "(datos de la institución y catálogos)"]))


def v02(app, r):
    from app.ui import main_window as mw
    r.escena("intro", lambda: r.slide("Configuración inicial", ["1.  Datos de la institución (pestaña 1)", "2.  Libretas bancarias (pestaña 2)", "3.  Programas presupuestarios",
                                                              "4.  Fuentes y organismos financiadores", "5.  Respaldos (pestaña 6)"], sub="Se hace una sola vez; se conserva para todos los procesos"))
    r.quitar_slide()
    datos = {"nombre": "Gobierno Autónomo Municipal de Ejemplo", "codigo_sigep": "9999", "gestion": "2026", "mae": "Juan Pérez Mamani", "cargo_mae": "Alcalde Municipal",
             "resp_presupuesto": "María Quispe Flores", "resp_tesoreria": "Pedro Mamani Condori", "ciudad": "La Paz"}

    def inst():
        app.tabs.set("1 · Institución"); app.update()
        n = len(datos)
        for i, (k, v) in enumerate(datos.items()):
            r.hasta(0.05 + 0.9 * i / n); e = app.ent_e[k]; r.mover(e, dx=-100, pasos=8); e.delete(0, "end"); r.tipear(e, v, 0.025)
    r.escena("institucion", inst)

    def logo():
        mw.filedialog.askopenfilename = lambda **k: str(ROOT / "assets" / "jb_icon.png")
        r.clic(buscar(app, "Elegir logo")); r.hasta(0.6); r.clic(buscar(app, "Guardar datos")); r.hasta(0.95)
    r.escena("logo", logo)

    def imp(sub, archivo, boton, extra=None, frac=0.35):
        app.tabs.set("2 · Configuración"); app.sub_cfg.set(sub); app.update(); r.esperar(0.6)
        mw.filedialog.askopenfilename = lambda **k: str(EJ / archivo)
        mw.messagebox.showinfo = lambda t, m, **k: r.toast(t, m)
        r.hasta(frac); r.clic(buscar(app.sub_cfg.tab(sub), boton))
        r.hasta(0.8)
    r.escena("libretas", lambda: imp("Libretas bancarias", "Config_Libretas_Ejemplo.xlsx", "Importar desde Excel", frac=0.45))
    r.escena("programas", lambda: imp("Programas presupuestarios", "Config_Programas_Ejemplo.xlsx", "Importar desde Excel", frac=0.4))

    def fuentes():
        app.tabs.set("2 · Configuración"); app.sub_cfg.set("Fuentes y Organismos"); app.update(); r.esperar(0.6)
        mw.filedialog.askopenfilename = lambda **k: str(EJ / "Config_Fuentes_y_Organismos_Ejemplo.xlsx")
        mw.messagebox.showinfo = lambda t, m, **k: r.toast(t, m)
        r.hasta(0.45); r.clic(buscar(app.sub_cfg.tab("Fuentes y Organismos"), "un solo Excel")); r.hasta(0.85)
    r.escena("fuentes", fuentes)

    def resp():
        app.tabs.set("6 · Historial y Respaldos"); app.update(); r.hasta(0.5); r.mover(buscar(app, "Respaldar BD"))
        mw.messagebox.showinfo = lambda t, m, **k: r.toast(t, m)
        r.hasta(0.8)
    r.escena("respaldo", resp)
    r.escena("cierre", lambda: r.slide("Configuración lista", ["Siguiente video: Carga y procesamiento de reportes"]))


def _configurar(app):
    app.db.save_entidad(nombre="Gobierno Autónomo Municipal de Ejemplo", codigo_sigep="9999", gestion=2026, mae="Juan Pérez Mamani", cargo_mae="Alcalde Municipal",
                        resp_presupuesto="María Quispe Flores", resp_tesoreria="Pedro Mamani Condori", ciudad="La Paz", logo_path=str(ROOT / "assets" / "jb_icon.png"))
    db = app.db
    db.import_catalogo_excel("catalogo_fuente", str(EJ / "Config_Fuentes_Ejemplo.xlsx")); db.import_catalogo_excel("catalogo_organismo", str(EJ / "Config_Organismos_Ejemplo.xlsx"))
    db.import_programas_excel(str(EJ / "Config_Programas_Ejemplo.xlsx")); db.import_libretas_excel(str(EJ / "Config_Libretas_Ejemplo.xlsx"))
    app._load_entidad(); app._load_libretas(); app._load_catalogos_cfg(); app.update()


def _cargar_archivos(app, r, conductor=None):
    from app.service import detectar_tipo
    for f in sorted(os.listdir(EJ)):
        t = detectar_tipo(str(EJ / f))
        if t and t in app.zones:
            if conductor:
                r.mover(app.zones[t])
            app.zones[t].set(str(EJ / f)); app.update(); r.esperar(0.5)


def v03(app, r):
    _configurar(app)
    r.escena("intro", lambda: r.slide("Carga y procesamiento", ["La aplicación limpia los reportes, los relaciona por la clave del C-31", "y consolida todo en tablas planas."],
                                      sub="Reportes 1, 7, 9 y 10 (+ control opcional)"))
    r.escena("reportes", lambda: r.slide("Los reportes que se utilizan", ["Reporte 1 · Ejecución presupuestaria de gastos (Excel)", "Reporte 7 · Estructura programática (Excel)",
                                                                       "Reporte 9 · Ejecución Preventivo / Compromiso / Devengado / Pagado (Excel)", "Reporte 10 · Pago a beneficiarios (PDF)",
                                                                       "Opcional · PDF «Devengado por categoría programática» (control de resultados)"]))
    r.quitar_slide(); app.tabs.set("3 · Carga y Procesamiento"); app.update()

    def corte():
        r.hasta(0.3); r.mover(app.e_corte); app.e_corte.delete(0, "end"); r.tipear(app.e_corte, "30/06/2026", 0.07)
        r.hasta(0.6); r.mover(app.e_gest)
        r.hasta(0.85); r.mover(app.chk_corte)
    r.escena("corte", corte)
    r.escena("archivos", lambda: _cargar_archivos(app, r, True))

    def validar():
        from app.ui.dialogs import ColumnValidationDialog
        rv = app.sv.revisar_columnas({k: app.zones[k].path for k in ("R1", "R9", "R10") if app.zones[k].path} | {"R7": app.zones["R7"].path})
        d = ColumnValidationDialog(app, rv); r.colocar(d, 160, 90, 960, 520); r.hasta(0.3)
        r.mover(d.show_all); d.show_all.select(); d._render(); app.update(); r.hasta(0.75)
        d.destroy(); app.update()
        r.hasta(0.9); r.clic(app.btn_val)
    r.escena("validar", validar)

    def procesar():
        r.mover(app.btn_run); app.console.clear(); app._procesar(); t = time.time()
        while app.busy and time.time() - t < 150:
            r.esperar(0.1)
    r.escena("procesar", procesar)

    def tarjetas():
        for k in ("leidos", "basura", "renom", "conc", "pend", "sin"):
            r.mover(app.cards[k], pasos=8); r.esperar(max(0.5, r.d * 0.12))
    r.escena("tarjetas", tarjetas)
    r.escena("cierre", lambda: r.slide("Proceso terminado", ["Siguiente video: Tablas planas e informes ejecutivos"]))


def _tabla_slide(r, titulo, archivo, cols, filas=11, sub=None):
    import pandas as pd
    df = pd.read_excel(archivo, nrows=400, dtype=str).fillna("")
    df = df[pd.to_numeric(df["Importe Pago"], errors="coerce").fillna(0) > 0].head(filas)[cols]
    f = r.slide(titulo, [], sub=sub)
    tv = ttk.Treeview(f, columns=list(range(len(cols))), show="headings", height=len(df))
    ancho = {"Cat. Prog. (PRG.PRY.ACT)": 130, "Clave C-31 (Prev.Com.Dev.Pag.Sec.SIP)": 150, "Beneficiario": 230, "Descripción de la Partida": 240, "Fecha de Pago": 90}
    for i, c in enumerate(cols):
        tv.heading(i, text=c.replace(" (Prev.Com.Dev.Pag.Sec.SIP)", "")); tv.column(i, width=ancho.get(c, 85), anchor="w")
    for _, row in df.iterrows():
        tv.insert("", "end", values=[str(v)[:34] for v in row])
    tv.pack(padx=20, pady=40, fill="x")
    r.root.update()


def v04(app, r):
    import fitz
    from PIL import Image
    _configurar(app)
    from app.service import detectar_tipo
    r.escena("intro", lambda: r.slide("Tablas planas e informes ejecutivos", ["Exportar las tablas planas (Excel)", "Generar el informe ejecutivo (Word / PDF) y los cuadros anexos (Excel)"], sub="Se usa el proceso ya consolidado"))
    r.quitar_slide()
    for f in sorted(os.listdir(EJ)):
        t = detectar_tipo(str(EJ / f))
        if t and t in app.zones:
            app.zones[t].set(str(EJ / f))
    app.e_corte.delete(0, "end"); app.e_corte.insert(0, "30/06/2026"); app.tabs.set("3 · Carga y Procesamiento")
    app._procesar(); t = time.time()
    while app.busy and time.time() - t < 150:
        app.update(); time.sleep(0.1)
    salida = DATA / "salida"; salida.mkdir(exist_ok=True)

    def planas():
        app.tabs.set("4 · Tablas Planas"); app.update(); app.out_planas.set(str(salida)); r.hasta(0.35)
        mw_btns = [c for c in app.winfo_children()]
        b = buscar(app, "Exportar") or buscar(app, "tablas")
        r.mover(b) if b else None
        app._exportar_planas(None); r.hasta(0.95)
    r.escena("planas", planas)

    def integral():
        cand = sorted(salida.glob("*Integral*.xlsx")) or sorted(salida.glob("*9*10*.xlsx")) or sorted(salida.glob("*.xlsx"))
        _tabla_slide(r, "Tabla plana integral · Reporte 9 + Reporte 10", cand[0], ["Cat. Prog. (PRG.PRY.ACT)", "Clave C-31 (Prev.Com.Dev.Pag.Sec.SIP)", "Fecha de Pago", "Partida", "Fte.", "Org.", "Beneficiario", "Nº Cheque / otro medio (R9)", "Importe Pago"], sub=cand[0].name)
        r.hasta(0.95)
    r.escena("integral", integral)

    def informes():
        r.quitar_slide(); app.tabs.set("5 · Informes"); app.update(); app.out_inf.set(str(salida))
        r.hasta(0.2); r.mover(app.chk_w); r.mover(app.chk_p); r.mover(app.chk_x); r.hasta(0.6)
        b = buscar(app, "Generar informes"); r.mover(b); app._informes(); r.hasta(0.98)
    r.escena("informes", informes)

    pdfs = sorted(salida.glob("*.pdf")); imgs = []
    if pdfs:
        doc = fitz.open(pdfs[0]); n = len(doc)
        for i in (0, 1, min(3, n - 1), min(6, n - 1)):
            pix = doc[i].get_pixmap(matrix=fitz.Matrix(0.9, 0.9)); p = DATA / f"pg{i}.png"; pix.save(p); imgs.append((p, i + 1, n))

    def pagina(k):
        def fn():
            p, i, n = imgs[min(k, len(imgs) - 1)]
            im = Image.open(p); alto = 640; ancho = int(im.width * alto / im.height)
            r.slide(f"Informe ejecutivo (PDF) · página {i} de {n}", [], imagen=ctk.CTkImage(light_image=im, size=(ancho, alto)))
            r.hasta(0.95)
        return fn
    r.escena("estructura", pagina(2))
    r.escena("analisis", pagina(3))
    r.escena("cierre", lambda: r.slide("Informes listos", ["Último video: emisión de licencias (administrador)"]))


def v05(app, r):
    pass


if __name__ == "__main__":
    if VID.startswith("05"):
        import base64, cryptography.hazmat.primitives.asymmetric.ed25519 as ed
        from cryptography.hazmat.primitives import serialization
        from app import licencia
        import tkinter.filedialog
        import emisor_licencias_gui as eg
        import tkinter.messagebox
        priv = ed.Ed25519PrivateKey.generate()
        raw = priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
        pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        carpeta = DATA / "mis_llaves"; carpeta.mkdir(); kp = carpeta / "JB_clave_privada_key"; kp.write_text(base64.b64encode(raw).decode())
        licencia.PUBLIC_KEY_B64 = base64.b64encode(pub).decode()
        eg.CONF = DATA / ".jb_emisor.json"
        app = eg.App(); app.geometry(f"{W}x{H}+0+0"); app.update()
        # el emisor es tk puro: tomamos prestado el motor de grabación con una ventana auxiliar para el rótulo
        r = Rec(app) if False else None
        # rótulo propio
        class R5(Rec):
            def __init__(self, root):
                self.root = root; self.cues = []; self.overlay = None; self.toast_w = None; self.t0 = time.time(); self.d = 0.0
                self.ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-framerate", "12", "-video_size", f"{W}x{H}", "-i", os.environ["DISPLAY"] + "+0,0",
                                            "-draw_mouse", "1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p", str(OUT / f"{VID}_raw.mp4")], stdin=subprocess.PIPE)
                self.T0 = time.time(); root.configure(cursor="arrow")
                self.cap = tk.Label(root, text="", bg="#0F2D4D", fg="white", font=("DejaVu Sans", 17, "bold"), anchor="w", padx=18, height=2)
                self.cap.place(relx=0, rely=1.0, anchor="sw", relwidth=1.0)

            def tipear(self, e, texto, pausa=0.035):
                for ch in texto:
                    e.insert("end", ch); self.root.update(); time.sleep(pausa)

            def clic(self, w):
                self.mover(w); w.invoke(); self.esperar(0.4)

            def slide(self, titulo, lineas, sub=None, imagen=None, logo=True):
                self.quitar_slide()
                f = tk.Frame(self.root, bg="#F3F6FA"); f.place(x=0, y=0, relwidth=1, relheight=1)
                h = tk.Frame(f, bg="#1F3A5F"); h.pack(fill="x")
                tk.Label(h, text=titulo, bg="#1F3A5F", fg="white", font=("DejaVu Sans", 24, "bold")).pack(anchor="w", padx=40, pady=(24, 18))
                tk.Frame(f, bg="#15803D", height=6).pack(fill="x")
                for l in lineas:
                    tk.Label(f, text=l, bg="#F3F6FA", fg="#1F2937", font=("DejaVu Sans", 18), anchor="w", justify="left", wraplength=1100).pack(anchor="w", padx=50, pady=10)
                self.overlay = f; self.cap.lift(); self.root.update()

        r = R5(app)
        r.escena("intro", lambda: r.slide("Emisión de licencias · para el administrador", ["Programa: EmisorLicenciasJB.exe (un solo archivo, sin instalación)", "Necesita: su llave privada (archivo JB_clave_privada) y el ID de equipo del cliente"]))
        r.quitar_slide()
        r.escena("llave", lambda: r.slide("Cuide su llave privada", ["•  Guárdela solo en su equipo y haga una copia de respaldo.", "•  No la envíe a nadie ni la suba a internet (GitHub, correo, nube pública).",
                                                                  "•  Quien la tenga puede emitir licencias válidas.", "•  Si la pierde no podrá emitir más licencias."]))
        r.quitar_slide()

        dat = {}

        def datos():
            app.update()
            f = [c for c in app.winfo_children() if isinstance(c, tk.Frame) and any(isinstance(x, ttk.Entry) for x in c.winfo_children())][0]
            ents = [x for x in f.winfo_children() if isinstance(x, ttk.Entry)]
            btn_buscar = [x for x in f.winfo_children() if isinstance(x, ttk.Button)][0]
            eg.filedialog.askopenfilename = lambda **k: str(kp)
            r.hasta(0.12); r.clic(btn_buscar); r.esperar(0.8)
            r.hasta(0.45); r.mover(ents[1]); r.tipear(ents[1], "Gobierno Autónomo Municipal de Ejemplo", 0.04)
            r.hasta(0.75); r.mover(ents[2]); r.tipear(ents[2], "A1B2-C3D4-E5F6-0789", 0.06)
            dat["ents"] = ents
        r.escena("datos", datos)
        r.escena("vence", lambda: (r.mover(dat["ents"][3]), r.hasta(0.6), r.mover([x for x in dat["ents"][3].master.winfo_children() if isinstance(x, tk.Checkbutton)][0])))

        def emitir():
            b = [x for x in app.winfo_children() if isinstance(x, ttk.Button)][0]
            tkinter.messagebox.showerror = lambda t, m, **k: print("ERROR EMISOR:", m)
            r.hasta(0.3); r.mover(b); app.emitir(); r.hasta(0.95)
        r.escena("emitir", emitir)

        def enviar():
            bt = [c for c in app.winfo_children() if isinstance(c, tk.Frame) and any(isinstance(x, ttk.Button) for x in c.winfo_children())]
            cb = [x for x in bt[-1].winfo_children() if isinstance(x, ttk.Button)]
            r.hasta(0.3); r.mover(cb[0]); app.clipboard_clear(); app.copiar(); r.hasta(0.9)
        r.escena("enviar", enviar)
        r.escena("registro", lambda: r.slide("Registro de licencias emitidas", ["Archivo: licencias_emitidas.csv  (junto a su llave privada; se abre con Excel)", "Columnas: fecha_emision · cliente · entidad · id_equipo · vence · archivo", "Sirve para saber a quién entregó cada licencia y cuándo vence."]))
        r.escena("consejos", lambda: r.slide("Buenas prácticas", ["•  Verifique el ID de equipo antes de emitir (4 grupos de 4 caracteres).", "•  Renovación: nueva licencia con el mismo ID y nueva fecha de vencimiento.", "•  Si la llave «no funciona»: ¿ID del equipo actual? ¿llave copiada completa?"]))
        r.escena("cierre", lambda: r.slide("Fin de la capacitación", ["Manuales: Implementación y prueba · Activación · Emisión de licencias", "Gracias por su atención"]))
        r.cerrar(); app.destroy(); print("OK", VID)
        sys.exit(0)
    app = preparar_app(); r = Rec(app); r.esperar(1.2)
    import tkinter.messagebox as _mb
    for _n in ("showinfo", "showwarning", "showerror"):
        setattr(_mb, _n, lambda t, m, **k: r.toast(t, m))
    _mb.askyesno = lambda *a, **k: True
    {"01": v01, "02": v02, "03": v03, "04": v04}[VID[:2]](app, r)
    r.cerrar()
    try:
        app.quit(); app.destroy()
    except Exception:                          # noqa: BLE001
        pass
    print("OK", VID)
