"""Emisor de licencias de JB Reportes SIGEP (interfaz gráfica, SOLO para el proveedor).

  · Programa de Windows:  EmisorLicenciasJB.exe  (no requiere instalar nada)
  · Desde el código:      python tools/emisor_licencias_gui.py   (requiere Python 3.12 y: pip install cryptography)

Cada licencia emitida se anota en licencias_emitidas.csv, en la misma carpeta que la llave privada."""
import json
import os
import sys
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from emisor_licencias import comprobar_llave, emitir_licencia  # noqa: E402

CONF = Path.home() / ".jb_emisor.json"
VERDE, AZUL, FONDO = "#167A3E", "#14305A", "#EAF0F6"


def _buscar_llave() -> str:
    """Última llave usada, o una 'JB_clave_privada*' junto al programa / en Descargas / Escritorio."""
    try:
        ult = json.loads(CONF.read_text(encoding="utf-8")).get("privada", "")
        if ult and Path(ult).exists():
            return ult
    except Exception:  # noqa: BLE001
        pass
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    for d in (base, Path.cwd(), Path.home() / "Downloads", Path.home() / "Descargas", Path.home() / "Desktop", Path.home() / "Escritorio", Path.home() / "Documents"):
        try:
            for f in sorted(d.glob("JB_clave_privada*")):
                if f.is_file():
                    return str(f)
        except Exception:  # noqa: BLE001
            continue
    return ""


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JB Reportes SIGEP · Emisor de licencias")
        self.geometry("780x640")
        self.configure(bg=FONDO)
        try:
            ico = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "assets" / "jb_icon.ico"
            if ico.exists() and sys.platform.startswith("win"):
                self.iconbitmap(str(ico))
        except Exception:  # noqa: BLE001
            pass
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Verde.TButton", background=VERDE, foreground="white", padding=10, font=("Segoe UI", 11, "bold"))
        st.map("Verde.TButton", background=[("active", "#0E5F2E")])
        top = tk.Frame(self, bg=AZUL); top.pack(fill="x")
        tk.Label(top, text="Emisor de licencias · JB Reportes SIGEP", bg=AZUL, fg="white", font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=14, pady=10)
        tk.Frame(self, bg=VERDE, height=4).pack(fill="x")
        tk.Label(self, text="Rellene los 3 datos y pulse «Emitir licencia». Luego envíe al cliente el archivo .jbkey (o la llave de texto).", bg=FONDO, fg="#5B6573",
                 wraplength=730, justify="left").pack(anchor="w", padx=16, pady=(10, 0))
        f = tk.Frame(self, bg=FONDO); f.pack(fill="x", padx=16, pady=8)
        self.v = {k: tk.StringVar() for k in ("privada", "cliente", "maquina", "vence")}
        self.v["privada"].set(_buscar_llave())
        self.v["vence"].set((date.today() + timedelta(days=365)).isoformat())
        self.perpetua = tk.BooleanVar(value=False)
        filas = [("1. Su llave privada", "privada"), ("2. Cliente / Entidad", "cliente"), ("3. ID de equipo del cliente", "maquina"), ("    Vence (AAAA-MM-DD)", "vence")]
        for i, (lab, k) in enumerate(filas):
            tk.Label(f, text=lab, bg=FONDO, anchor="w", width=26, font=("Segoe UI", 10, "bold" if lab[0].isdigit() else "normal")).grid(row=i, column=0, sticky="w", pady=6)
            ttk.Entry(f, textvariable=self.v[k], width=50, font=("Segoe UI", 10)).grid(row=i, column=1, sticky="w")
            if k == "privada":
                ttk.Button(f, text="Buscar…", command=self.examinar).grid(row=i, column=2, padx=6)
        tk.Checkbutton(f, text="Licencia perpetua (sin vencimiento)", variable=self.perpetua, bg=FONDO, activebackground=FONDO).grid(row=4, column=1, sticky="w", pady=2)
        tk.Label(f, text="El ID de equipo lo copia el cliente desde la ventana de activación (botón «Copiar»).\nFormato: XXXX-XXXX-XXXX-XXXX", bg=FONDO, fg="#5B6573", justify="left").grid(row=5, column=1, sticky="w")
        ttk.Button(self, text="Emitir licencia", style="Verde.TButton", command=self.emitir).pack(pady=8)
        tk.Label(self, text="Llave emitida:", bg=FONDO, anchor="w").pack(fill="x", padx=16)
        self.txt = tk.Text(self, height=8, wrap="char", font=("Consolas", 9)); self.txt.pack(fill="both", expand=True, padx=16, pady=4)
        bt = tk.Frame(self, bg=FONDO); bt.pack(fill="x", padx=16, pady=(0, 10))
        ttk.Button(bt, text="Copiar llave", command=self.copiar).pack(side="left")
        ttk.Button(bt, text="Abrir carpeta del archivo", command=self.abrir).pack(side="left", padx=6)
        self.lbl = tk.Label(bt, text="", bg=FONDO, fg=VERDE, wraplength=480, justify="left"); self.lbl.pack(side="left", padx=8)
        self.ultimo: Path | None = None

    def examinar(self):
        f = filedialog.askopenfilename(title="Su llave privada (JB_clave_privada)", filetypes=[("Todos los archivos", "*.*")])
        if f:
            self.v["privada"].set(f)

    def emitir(self):
        try:
            priv = self.v["privada"].get().strip().strip('"')
            if not priv or not Path(priv).exists():
                raise ValueError("Indique su llave privada (archivo JB_clave_privada).")
            if not self.v["cliente"].get().strip() or not self.v["maquina"].get().strip():
                raise ValueError("Complete el cliente y el ID de equipo.")
            problema = comprobar_llave(priv)
            if problema:
                raise ValueError(problema)
            vence = None if self.perpetua.get() else self.v["vence"].get().strip()
            clave, out = emitir_licencia(priv, self.v["cliente"].get().strip(), self.v["maquina"].get(), vence)
            CONF.write_text(json.dumps({"privada": priv}), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Emisor de licencias", str(e)); return
        self.ultimo = out
        self.txt.delete("1.0", "end"); self.txt.insert("1.0", clave)
        self.lbl.config(text=f"✔ Listo. Archivo para el cliente:\n{out}")

    def copiar(self):
        self.clipboard_clear(); self.clipboard_append(self.txt.get("1.0", "end").strip()); self.lbl.config(text="Llave copiada. Péguela en el correo o mensaje al cliente.")

    def abrir(self):
        if self.ultimo and self.ultimo.exists():
            if sys.platform.startswith("win"):
                os.startfile(str(self.ultimo.parent))                     # noqa: S606
            else:
                import subprocess
                subprocess.Popen(["xdg-open", str(self.ultimo.parent)])


def autoprueba() -> int:
    """Verifica que el programa empaquetado funciona: crea una llave de prueba, emite y valida una licencia."""
    import base64
    import tempfile
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    d = Path(tempfile.mkdtemp())
    k = Ed25519PrivateKey.generate()
    (d / "k.key").write_text(base64.b64encode(k.private_bytes(ser.Encoding.Raw, ser.PrivateFormat.Raw, ser.NoEncryption())).decode())
    assert comprobar_llave(str(d / "k.key")) is not None            # una llave ajena debe ser rechazada
    from app import licencia
    licencia.PUBLIC_KEY_B64 = base64.b64encode(k.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)).decode()
    assert comprobar_llave(str(d / "k.key")) is None
    clave, out = emitir_licencia(str(d / "k.key"), "Prueba", "AAAA-BBBB-CCCC-DDDD", "2099-12-31")
    e = licencia.verificar_clave(clave, mid="AAAA-BBBB-CCCC-DDDD")
    assert e.ok and out.exists() and (d / "licencias_emitidas.csv").exists()
    print("AUTOPRUEBA OK")
    return 0


if __name__ == "__main__":
    if "--autoprueba" in sys.argv:
        sys.exit(autoprueba())
    App().mainloop()
