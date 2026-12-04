"""Diálogos: validación de columnas, alta/edición de libretas."""
from __future__ import annotations

import customtkinter as ctk

from app.etl.columns import EXACT, FUZZY, MANUAL, MISSING, suggest_mapping
from app.ui.widgets import AZUL, GRIS, GRIS_BTN, ROJO, VERDE, VERDE_HOVER

NINGUNA = "— (no usar) —"
ETIQ = {"R1": "Reporte 1 · Ejecución Presupuestaria", "R7": "Reporte 7 · Catálogo Programático", "R8": "Reporte 8 · Cheques", "R9_DOC": "Reporte 9 · Cabecera del documento (C-31)",
        "R9_BLOQUE": "Reporte 9 · Bloque Fuente/Organismo", "R9_DET": "Reporte 9 · Detalle de gasto", "R10": "Reporte 10 (PDF) · Tabla de pagos"}


class ColumnValidationDialog(ctk.CTkToplevel):
    """Pantalla previa de validación: muestra las columnas que cambiaron de nombre o faltan y permite confirmarlas/corregirlas."""

    def __init__(self, master, reviews, learned_cb=None):
        super().__init__(master)
        self.title("Validación de columnas")
        self.geometry("920x640")
        self.reviews = reviews
        self.result: dict | None = None          # {seccion: {campo: idx}} si el usuario confirma
        self.combos: dict[tuple[str, str], ctk.CTkComboBox] = {}
        self.transient(master); self.grab_set()
        ctk.CTkLabel(self, text="Validación de columnas", font=ctk.CTkFont(size=18, weight="bold"), text_color=AZUL).pack(anchor="w", padx=16, pady=(14, 0))
        ctk.CTkLabel(self, text="El SIGEP cambia a veces los nombres de las cabeceras. Revise los emparejamientos sugeridos; los que confirme se recordarán "
                                "para futuras importaciones. Los campos con ✖ son obligatorios y no pudieron emparejarse.", wraplength=880, justify="left", text_color=GRIS).pack(anchor="w", padx=16, pady=4)
        self.show_all = ctk.CTkCheckBox(self, text="Mostrar también las columnas reconocidas exactamente", command=self._render)
        self.show_all.pack(anchor="w", padx=16)
        self.body = ctk.CTkScrollableFrame(self)
        self.body.pack(fill="both", expand=True, padx=12, pady=8)
        bt = ctk.CTkFrame(self, fg_color="transparent"); bt.pack(fill="x", padx=12, pady=(0, 12))
        self.lbl = ctk.CTkLabel(bt, text="", text_color=ROJO); self.lbl.pack(side="left")
        ctk.CTkButton(bt, text="Cancelar", fg_color=GRIS_BTN, hover_color=GRIS, width=100, command=self._cancel).pack(side="right", padx=6)
        ctk.CTkButton(bt, text="Confirmar y continuar", width=170, command=self._ok).pack(side="right")
        self._render()

    def _choices(self, rv):
        return [NINGUNA] + [f"{i}: {h}" for i, h in enumerate(rv.headers)]

    def _render(self):
        for w in self.body.winfo_children():
            w.destroy()
        self.combos.clear()
        any_row = False
        for rv in self.reviews:
            items = [it for it in rv.mapping.items.values() if self.show_all.get() or it.status != EXACT]
            if not items:
                continue
            any_row = True
            ctk.CTkLabel(self.body, text=f"{ETIQ.get(rv.seccion, rv.seccion)}  ·  {rv.archivo}", font=ctk.CTkFont(weight="bold"), text_color=AZUL, anchor="w").pack(fill="x", pady=(10, 2))
            for it in items:
                row = ctk.CTkFrame(self.body, fg_color="transparent"); row.pack(fill="x", pady=1)
                col = {EXACT: VERDE, FUZZY: "#B7791F", MANUAL: AZUL, MISSING: ROJO if it.required else GRIS}[it.status]
                sym = {EXACT: "✔", FUZZY: "≈", MANUAL: "✎", MISSING: "✖" if it.required else "·"}[it.status]
                ctk.CTkLabel(row, text=f"{sym} {it.label}" + (" *" if it.required else ""), width=260, anchor="w", text_color=col).pack(side="left")
                cb = ctk.CTkComboBox(row, values=self._choices(rv), width=420, state="readonly")
                cb.set(f"{it.index}: {it.header}" if it.index is not None else NINGUNA)
                cb.pack(side="left", padx=6)
                self.combos[(rv.seccion, it.field)] = cb
                ctk.CTkLabel(row, text={EXACT: "exacto", FUZZY: f"sugerido ({int(it.score * 100)}%)", MANUAL: "manual", MISSING: "no encontrado"}[it.status], text_color=GRIS, width=110).pack(side="left")
        if not any_row:
            ctk.CTkLabel(self.body, text="Todas las columnas se reconocieron correctamente.", text_color=VERDE).pack(pady=20)

    def _ok(self):
        ov: dict[str, dict] = {}
        for (sec, campo), cb in self.combos.items():
            v = cb.get()
            ov.setdefault(sec, {})[campo] = None if v == NINGUNA else int(v.split(":", 1)[0])
        # aplica y verifica obligatorias
        faltan = []
        for rv in self.reviews:
            # lo no mostrado (exacto) se conserva con su índice actual
            base = {k: it.index for k, it in rv.mapping.items.items() if it.index is not None}
            base.update({k: v for k, v in ov.get(rv.seccion, {}).items() if v is not None})
            for k, v in ov.get(rv.seccion, {}).items():
                if v is None:
                    base.pop(k, None)
            ov[rv.seccion] = base
            nuevo = suggest_mapping(rv.seccion, rv.headers, None, base)
            for it in nuevo.items.values():
                if it.required and it.status == MISSING:
                    faltan.append(f"{ETIQ.get(rv.seccion, rv.seccion)}: {it.label}")
            rv.mapping = nuevo
        if faltan:
            self.lbl.configure(text="Falta emparejar: " + "; ".join(faltan[:3]) + ("…" if len(faltan) > 3 else ""))
            return
        self.result = ov
        self.grab_release(); self.destroy()

    def _cancel(self):
        self.result = None
        self.grab_release(); self.destroy()


class LibretaDialog(ctk.CTkToplevel):
    def __init__(self, master, datos: dict | None = None):
        super().__init__(master)
        self.title("Libreta / Cuenta bancaria")
        self.geometry("460x420")
        self.result: dict | None = None
        self.transient(master); self.grab_set()
        d = datos or {}
        self.e: dict[str, ctk.CTkEntry] = {}
        for i, (k, lab) in enumerate([("libreta", "Nº de libreta *"), ("descripcion", "Denominación"), ("nro_cuenta", "N° de cuenta (opcional)"), ("banco", "Banco"),
                                      ("fuente", "Fuente (Fte.)"), ("organismo", "Organismo (Org.)")]):
            ctk.CTkLabel(self, text=lab, anchor="w").grid(row=i, column=0, padx=14, pady=8, sticky="w")
            en = ctk.CTkEntry(self, width=270); en.grid(row=i, column=1, padx=6, pady=8)
            en.insert(0, str(d.get(k) or ""))
            self.e[k] = en
        self.activa = ctk.CTkCheckBox(self, text="Activa"); self.activa.grid(row=6, column=1, sticky="w", padx=6)
        if d.get("activa", 1):
            self.activa.select()
        self.err = ctk.CTkLabel(self, text="", text_color=ROJO); self.err.grid(row=7, column=0, columnspan=2)
        bt = ctk.CTkFrame(self, fg_color="transparent"); bt.grid(row=8, column=0, columnspan=2, pady=10)
        ctk.CTkButton(bt, text="Guardar", command=self._ok).pack(side="left", padx=6)
        ctk.CTkButton(bt, text="Cancelar", fg_color=GRIS_BTN, hover_color=GRIS, command=self.destroy).pack(side="left")

    def _ok(self):
        r = {k: e.get().strip() for k, e in self.e.items()}
        if not r["libreta"]:
            self.err.configure(text="El Nº de libreta es obligatorio.")
            return
        r["activa"] = int(self.activa.get())
        self.result = r
        self.grab_release(); self.destroy()


class _LicenseUI:
    """Contenido de la activación (se usa en el diálogo del botón «Licencia…» y en la ventana de arranque)."""

    def _build(self, estado, permitir_prueba: bool):
        from app import licencia
        self.lic = licencia
        self.result = False
        self.estado = estado
        ctk.CTkLabel(self, text="Activación de JB Reportes SIGEP", font=ctk.CTkFont(size=18, weight="bold"), text_color=AZUL).pack(anchor="w", padx=18, pady=(16, 2))
        self.lbl = ctk.CTkLabel(self, text=estado.mensaje, wraplength=590, justify="left", text_color=VERDE if estado.ok else ROJO)
        self.lbl.pack(anchor="w", padx=18)
        ctk.CTkLabel(self, text="1) Envíe este ID de equipo al proveedor para recibir su llave:", anchor="w").pack(fill="x", padx=18, pady=(14, 2))
        fr = ctk.CTkFrame(self, fg_color="transparent"); fr.pack(fill="x", padx=18)
        self.mid = ctk.CTkEntry(fr, width=300, font=ctk.CTkFont(family="Consolas", size=15)); self.mid.pack(side="left")
        self.mid.insert(0, licencia.machine_id()); self.mid.configure(state="readonly")
        ctk.CTkButton(fr, text="Copiar", width=80, command=self._copiar).pack(side="left", padx=8)
        ctk.CTkLabel(self, text="2) Pegue la llave recibida (JB1-…) o cargue el archivo .jbkey:", anchor="w").pack(fill="x", padx=18, pady=(14, 2))
        self.txt = ctk.CTkTextbox(self, height=130, font=ctk.CTkFont(family="Consolas", size=11)); self.txt.pack(fill="x", padx=18)
        row = ctk.CTkFrame(self, fg_color="transparent"); row.pack(fill="x", padx=18, pady=8)
        ctk.CTkButton(row, text="Cargar archivo .jbkey…", width=170, fg_color=GRIS_BTN, hover_color=GRIS, command=self._archivo).pack(side="left")
        ctk.CTkButton(row, text="Activar", width=120, fg_color=VERDE, hover_color=VERDE_HOVER, command=self._activar).pack(side="right")
        self.msg = ctk.CTkLabel(self, text="", wraplength=590, justify="left"); self.msg.pack(anchor="w", padx=18)
        bt = ctk.CTkFrame(self, fg_color="transparent"); bt.pack(side="bottom", fill="x", padx=18, pady=14)
        if permitir_prueba and estado.modo == "prueba" and estado.ok:
            self.btn_continuar = ctk.CTkButton(bt, text=f"Continuar en modo de prueba ({estado.dias_restantes} días)", command=self._continuar)
            self.btn_continuar.pack(side="left")
        elif estado.ok:
            self.btn_continuar = ctk.CTkButton(bt, text="Cerrar", command=self._continuar)
            self.btn_continuar.pack(side="left")
        ctk.CTkButton(bt, text="Salir", fg_color=GRIS_BTN, hover_color=GRIS, width=90, command=self._salir).pack(side="right")
        self.protocol("WM_DELETE_WINDOW", self._salir)

    def _copiar(self):
        self.clipboard_clear(); self.clipboard_append(self.mid.get()); self.msg.configure(text="ID copiado al portapapeles.", text_color=GRIS)

    def _archivo(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename(title="Archivo de licencia", filetypes=[("Licencia JB", "*.jbkey"), ("Texto", "*.txt"), ("Todos", "*.*")])
        if f:
            self.txt.delete("1.0", "end"); self.txt.insert("1.0", open(f, encoding="utf-8").read().strip())

    def _activar(self):
        e = self.lic.activar(self.txt.get("1.0", "end"))
        self.msg.configure(text=("✔ " if e.ok else "✖ ") + e.mensaje, text_color=VERDE if e.ok else ROJO)
        if e.ok:
            self.estado = e; self.result = True
            self.lbl.configure(text=e.mensaje, text_color=VERDE)                        # el encabezado pasa de «prueba» a «Licenciada»
            if getattr(self, "btn_continuar", None) is not None:
                self.btn_continuar.configure(text="Cerrar")
            self.after(1500, self._cerrar)

    def _continuar(self):
        self.result = True; self._cerrar()

    def _salir(self):
        self.result = False; self._cerrar()

    def _cerrar(self):
        raise NotImplementedError


class LicenseDialog(_LicenseUI, ctk.CTkToplevel):
    """Diálogo modal (botón «Licencia…» de la ventana principal)."""

    def __init__(self, master, estado, permitir_prueba: bool = True):
        super().__init__(master)
        self.title("Activación de licencia")
        self.geometry("640x560")
        self.transient(master); self.grab_set()
        self._build(estado, permitir_prueba)

    def _cerrar(self):
        try:
            self.grab_release()
        except Exception:  # noqa: BLE001
            pass
        self.destroy()


class LicenseWindow(_LicenseUI, ctk.CTk):
    """Ventana propia de arranque: la aplicación principal se crea DESPUÉS, ya con la licencia resuelta."""

    def __init__(self, estado):
        super().__init__()
        self.title("Activación de licencia · JB Reportes SIGEP")
        self.geometry("640x560")
        self.resizable(False, False)
        self._build(estado, True)

    def _cerrar(self):
        self.quit()                      # termina el mainloop; el llamador destruye la ventana


class ProgramaDialog(ctk.CTkToplevel):
    """Diálogo código + denominación (programas, fuentes u organismos)."""

    def __init__(self, master, codigo: str = "", denominacion: str = "", titulo: str = "Programa presupuestario", etiqueta: str = "Programa (3 dígitos) *"):
        super().__init__(master)
        self.title(titulo)
        self.geometry("520x230")
        self.result: tuple[str, str] | None = None
        self.transient(master); self.grab_set()
        ctk.CTkLabel(self, text=etiqueta, anchor="w").grid(row=0, column=0, padx=14, pady=12, sticky="w")
        self.e1 = ctk.CTkEntry(self, width=120); self.e1.grid(row=0, column=1, sticky="w"); self.e1.insert(0, codigo)
        ctk.CTkLabel(self, text="Denominación *", anchor="w").grid(row=1, column=0, padx=14, pady=12, sticky="w")
        self.e2 = ctk.CTkEntry(self, width=330); self.e2.grid(row=1, column=1, sticky="w"); self.e2.insert(0, denominacion)
        self.err = ctk.CTkLabel(self, text="", text_color=ROJO); self.err.grid(row=2, column=0, columnspan=2)
        bt = ctk.CTkFrame(self, fg_color="transparent"); bt.grid(row=3, column=0, columnspan=2, pady=10)
        ctk.CTkButton(bt, text="Guardar", command=self._ok).pack(side="left", padx=6)
        ctk.CTkButton(bt, text="Cancelar", fg_color=GRIS_BTN, hover_color=GRIS, command=self.destroy).pack(side="left")

    def _ok(self):
        if not self.e1.get().strip() or not self.e2.get().strip():
            self.err.configure(text="Complete el código y la denominación."); return
        self.result = (self.e1.get().strip(), self.e2.get().strip())
        self.grab_release(); self.destroy()
