"""Emisor de licencias de JB Reportes SIGEP (interfaz gráfica, SOLO para el proveedor):  python tools/emisor_licencias_gui.py

Requiere Python 3.12 y 'pip install cryptography'. Usa la llave privada JB_clave_privada.key (nunca se distribuye ni se sube a GitHub).
Cada licencia emitida queda anotada en licencias_emitidas.csv, en la misma carpeta que la llave privada."""
import sys
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
from emisor_licencias import emitir_licencia  # noqa: E402


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JB Reportes SIGEP · Emisor de licencias")
        self.geometry("760x600")
        self.configure(bg="#EAF0F6")
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("TButton", padding=6)
        st.configure("Verde.TButton", background="#167A3E", foreground="white", padding=8, font=("Segoe UI", 10, "bold"))
        st.map("Verde.TButton", background=[("active", "#0E5F2E")])
        top = tk.Frame(self, bg="#14305A"); top.pack(fill="x")
        tk.Label(top, text="JB Reportes SIGEP · Emisor de licencias", bg="#14305A", fg="white", font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=14, pady=10)
        tk.Frame(self, bg="#167A3E", height=4).pack(fill="x")
        f = tk.Frame(self, bg="#EAF0F6"); f.pack(fill="x", padx=16, pady=10)
        self.v = {k: tk.StringVar() for k in ("privada", "cliente", "entidad", "maquina", "vence")}
        self.v["vence"].set((date.today() + timedelta(days=365)).isoformat())
        self.perpetua = tk.BooleanVar(value=False)
        filas = [("Llave privada (.key) *", "privada"), ("Cliente *", "cliente"), ("Entidad (opcional)", "entidad"), ("ID de equipo del cliente *", "maquina"), ("Vence (AAAA-MM-DD)", "vence")]
        for i, (lab, k) in enumerate(filas):
            tk.Label(f, text=lab, bg="#EAF0F6", anchor="w", width=24).grid(row=i, column=0, sticky="w", pady=5)
            e = ttk.Entry(f, textvariable=self.v[k], width=52); e.grid(row=i, column=1, sticky="w")
            if k == "privada":
                ttk.Button(f, text="Examinar…", command=self.examinar).grid(row=i, column=2, padx=6)
        tk.Checkbutton(f, text="Licencia perpetua (sin vencimiento)", variable=self.perpetua, bg="#EAF0F6", activebackground="#EAF0F6").grid(row=5, column=1, sticky="w", pady=4)
        tk.Label(f, text="Use * como ID de equipo solo para licencias de cortesía\nno atadas a un equipo.", bg="#EAF0F6", fg="#5B6573", justify="left").grid(row=6, column=1, sticky="w")
        ttk.Button(self, text="Emitir licencia", style="Verde.TButton", command=self.emitir).pack(pady=6)
        tk.Label(self, text="Llave emitida (envíela al cliente o entregue el archivo .jbkey):", bg="#EAF0F6", anchor="w").pack(fill="x", padx=16)
        self.txt = tk.Text(self, height=9, wrap="char", font=("Consolas", 9)); self.txt.pack(fill="both", expand=True, padx=16, pady=4)
        bt = tk.Frame(self, bg="#EAF0F6"); bt.pack(fill="x", padx=16, pady=(0, 10))
        ttk.Button(bt, text="Copiar llave", command=self.copiar).pack(side="left")
        self.lbl = tk.Label(bt, text="", bg="#EAF0F6", fg="#167A3E", wraplength=560, justify="left"); self.lbl.pack(side="left", padx=10)

    def examinar(self):
        f = filedialog.askopenfilename(title="Llave privada", filetypes=[("Llave privada", "*.key"), ("Todos", "*.*")])
        if f:
            self.v["privada"].set(f)

    def emitir(self):
        try:
            if not self.v["privada"].get() or not self.v["cliente"].get().strip() or not self.v["maquina"].get().strip():
                raise ValueError("Complete: llave privada, cliente e ID de equipo.")
            vence = None if self.perpetua.get() else self.v["vence"].get().strip()
            clave, out = emitir_licencia(self.v["privada"].get(), self.v["cliente"].get().strip(), self.v["maquina"].get(), vence, self.v["entidad"].get().strip() or None)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Emisor de licencias", str(e)); return
        self.txt.delete("1.0", "end"); self.txt.insert("1.0", clave)
        self.lbl.config(text=f"✔ Guardada en {out.name} y registrada en licencias_emitidas.csv")

    def copiar(self):
        self.clipboard_clear(); self.clipboard_append(self.txt.get("1.0", "end").strip()); self.lbl.config(text="Llave copiada al portapapeles.")


if __name__ == "__main__":
    App().mainloop()
