"""Ventana principal de JB Reportes SIGEP (CustomTkinter)."""
from __future__ import annotations

import os
import queue
import threading
import traceback
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd

from app import config
from app.database.db import Database
from app.service import Resultado, Servicio, detectar_tipo
from app import licencia
from app.ui.dialogs import ColumnValidationDialog, LibretaDialog, LicenseDialog, LicenseWindow, ProgramaDialog
from app.ui.widgets import (AZUL, AZUL_CLARO, BORDE, DORADO, FONDO, GRIS, GRIS_BTN, HAS_DND, PANEL, VERDE, VERDE_HOVER, Console, DropZone, StatCard, TkinterDnD,
                            abrir_carpeta, aplicar_tema, parse_dnd_paths)
from app.utils.numfmt import fmt_bo, fmt_pct

_Base = ctk.CTk
if HAS_DND:
    class _Base(ctk.CTk, TkinterDnD.DnDWrapper):          # type: ignore[no-redef]
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.TkdndVersion = TkinterDnD._require(self)


ZONAS = [("R1", "Reporte 1 · Ejecución Presupuestaria de Gastos", (".xlsx", ".xls", ".xlsm"), True),
         ("R7", "Reporte 7 · Estructura / Catálogo Programático", (".xlsx", ".xls", ".xlsm"), True),
         ("R8", "Reporte 8 · Cheques (Excel: ACR / EGA) — opcional", (".xlsx", ".xls", ".xlsm"), False),
         ("R9", "Reporte 9 · Ejecución Prev-Com-Dev-Pag (C-31)", (".xlsx", ".xls", ".xlsm"), True),
         ("R10", "Reporte 10 · Pago a Beneficiarios (PDF Tesorería)", (".pdf",), True),
         ("CTRL", "PDF de control · Devengado por Cat. Programática", (".pdf",), False)]


class App(_Base):
    def __init__(self, db: Database | None = None):
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        aplicar_tema()
        self.configure(fg_color=FONDO)
        self.title(f"{config.APP_NAME} · v{config.APP_VERSION}")
        self.geometry("1180x800"); self.minsize(1000, 700)
        self._icono()
        self.db = db or Database()
        self.db.auto_backup()
        self.sv = Servicio(self.db)
        self.res: Resultado | None = None
        self.overrides: dict = {}
        self.q: queue.Queue = queue.Queue()
        self.busy = False
        self._build()
        self.after(120, self._poll)
        self._load_entidad(); self._load_libretas(); self._load_historial()
        self._set_lic(licencia.estado())

    def _icono(self):
        ico, png = config.resource_path("assets/jb_icon.ico"), config.resource_path("assets/jb_icon.png")
        try:
            if ico.exists() and __import__("sys").platform.startswith("win"):
                self.iconbitmap(str(ico))
            elif png.exists():
                import tkinter as tk
                self._ico_img = tk.PhotoImage(file=str(png).replace(".png", ".png"))
                self.iconphoto(True, self._ico_img)
        except Exception:  # noqa: BLE001
            pass

    def _set_lic(self, e):
        self.lic_lbl.configure(text=e.mensaje, text_color="#BBF7D0" if e.modo == "licenciada" else "#FDE68A")

    def _abrir_licencia(self):
        e = licencia.estado()
        dlg = LicenseDialog(self, e, permitir_prueba=False); self.wait_window(dlg)
        self._set_lic(licencia.estado())

    # ------------------------------------------------------------------ construcción
    def _build(self):
        head = ctk.CTkFrame(self, fg_color=AZUL, corner_radius=0, height=64)
        head.pack(fill="x"); head.pack_propagate(False)
        try:
            from PIL import Image
            ico = ctk.CTkImage(Image.open(config.resource_path("assets/jb_icon.png")), size=(44, 44))
            ctk.CTkLabel(head, image=ico, text="").pack(side="left", padx=(14, 6), pady=8)
        except Exception:  # noqa: BLE001
            pass
        tb = ctk.CTkFrame(head, fg_color="transparent"); tb.pack(side="left")
        ctk.CTkLabel(tb, text=config.APP_NAME, font=ctk.CTkFont(size=20, weight="bold"), text_color="white").pack(anchor="w")
        ctk.CTkLabel(tb, text="Consolidación de reportes SIGEP · Presupuesto y Tesorería · 100 % offline", text_color="#BFD3EA", font=ctk.CTkFont(size=11)).pack(anchor="w")
        ctk.CTkButton(head, text="Licencia…", width=96, height=28, fg_color=AZUL_CLARO, hover_color="#3B6BA8", command=self._abrir_licencia).pack(side="right", padx=14)
        self.lic_lbl = ctk.CTkLabel(head, text="", text_color="#FDE68A", font=ctk.CTkFont(size=12)); self.lic_lbl.pack(side="right")
        ctk.CTkFrame(self, fg_color=VERDE, corner_radius=0, height=4).pack(fill="x")          # franja verde institucional
        self.tabs = ctk.CTkTabview(self, fg_color=PANEL, border_width=1, border_color=BORDE, segmented_button_fg_color="#3B5B85",
                                   segmented_button_selected_color=VERDE, segmented_button_selected_hover_color=VERDE_HOVER,
                                   segmented_button_unselected_color="#3B5B85", segmented_button_unselected_hover_color="#2C5282", text_color="white")
        self.tabs.pack(fill="both", expand=True, padx=10, pady=8)
        for t in ("1 · Institución", "2 · Configuración", "3 · Carga y Procesamiento", "4 · Tablas Planas", "5 · Informes", "6 · Historial y Respaldos", "7 · Planillas Salariales"):
            self.tabs.add(t)
        self._tab_entidad(self.tabs.tab("1 · Institución"))
        self._tab_libretas(self.tabs.tab("2 · Configuración"))
        self._tab_carga(self.tabs.tab("3 · Carga y Procesamiento"))
        self._tab_planas(self.tabs.tab("4 · Tablas Planas"))
        self._tab_informes(self.tabs.tab("5 · Informes"))
        self._tab_catalogos(self.tabs.tab("6 · Historial y Respaldos"))
        self._tab_planillas_sal(self.tabs.tab("7 · Planillas Salariales"))
        self.status = ctk.CTkLabel(self, text="Listo.", anchor="w", text_color=AZUL, fg_color="#DCE6F1", corner_radius=0, height=26)
        self.status.pack(fill="x", side="bottom")
        self.tabs.pack_configure(pady=(8, 8))
        if HAS_DND:                                     # soltar varios archivos en cualquier parte -> clasificación automática
            try:
                self.drop_target_register("DND_Files"); self.dnd_bind("<<Drop>>", self._drop_root)
            except Exception:  # noqa: BLE001
                pass

    # ---- 1. Institución ----
    def _tab_entidad(self, tab):
        self.ent_e: dict[str, ctk.CTkEntry] = {}
        campos = [("nombre", "Nombre de la Entidad Pública"), ("codigo_sigep", "Código institucional SIGEP"), ("gestion", "Gestión fiscal"),
                  ("mae", "Máxima Autoridad Ejecutiva (MAE)"), ("cargo_mae", "Cargo de la MAE"), ("resp_presupuesto", "Responsable de Presupuestos"),
                  ("resp_tesoreria", "Responsable de Tesorería"), ("ciudad", "Ciudad (para la carátula)")]
        for i, (k, lab) in enumerate(campos):
            ctk.CTkLabel(tab, text=lab, anchor="w", width=250).grid(row=i, column=0, padx=14, pady=7, sticky="w")
            e = ctk.CTkEntry(tab, width=520); e.grid(row=i, column=1, pady=7, sticky="w")
            self.ent_e[k] = e
        r = len(campos)
        ctk.CTkLabel(tab, text="Logo institucional", anchor="w", width=250).grid(row=r, column=0, padx=14, pady=7, sticky="w")
        self.logo_lbl = ctk.CTkLabel(tab, text="(sin logo)", text_color=GRIS, anchor="w")
        self.logo_lbl.grid(row=r, column=1, sticky="w")
        bt = ctk.CTkFrame(tab, fg_color="transparent"); bt.grid(row=r + 1, column=1, sticky="w", pady=4)
        ctk.CTkButton(bt, text="Elegir logo…", width=120, command=self._pick_logo).pack(side="left")
        ctk.CTkButton(bt, text="Quitar", width=70, fg_color=GRIS_BTN, hover_color=GRIS, command=lambda: self._set_logo(None)).pack(side="left", padx=6)
        ctk.CTkButton(tab, text="Guardar datos de la entidad", width=220, command=self._save_entidad).grid(row=r + 2, column=1, sticky="w", pady=16)
        self.logo_path = None

    def _load_entidad(self):
        d = self.db.get_entidad()
        for k, e in self.ent_e.items():
            e.delete(0, "end"); e.insert(0, str(d.get(k) or ""))
        self._set_logo(d.get("logo_path"))

    def _pick_logo(self):
        f = filedialog.askopenfilename(title="Logo", filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if f:
            self._set_logo(f)

    def _set_logo(self, p):
        self.logo_path = p
        self.logo_lbl.configure(text=p or "(sin logo)")

    def _save_entidad(self):
        vals = {k: e.get().strip() for k, e in self.ent_e.items()}
        try:
            vals["gestion"] = int(vals["gestion"])
        except ValueError:
            messagebox.showerror("Gestión", "La gestión fiscal debe ser un año (ej. 2026)."); return
        logo = self.logo_path
        if logo and Path(logo).exists():                 # copia el logo a la carpeta de datos para que no dependa de la ruta original
            dst = config.data_dir() / ("logo" + Path(logo).suffix.lower())
            if Path(logo).resolve() != dst.resolve():
                dst.write_bytes(Path(logo).read_bytes())
            logo = str(dst)
        self.db.save_entidad(**vals, logo_path=logo)
        self._set_logo(logo)
        self._status("Datos de la entidad guardados.")

    # ---- 2. Libretas y Programas (configuración complementaria) ----
    def _tab_libretas(self, tab):
        sub = ctk.CTkTabview(tab, fg_color=PANEL, segmented_button_selected_color=AZUL_CLARO, segmented_button_selected_hover_color=AZUL,
                             segmented_button_unselected_color="#6F89A8", segmented_button_unselected_hover_color="#5C7899", segmented_button_fg_color="#6F89A8", text_color="white")
        sub.pack(fill="both", expand=True)
        self.sub_cfg = sub
        sub.add("Libretas bancarias"); sub.add("Programas presupuestarios"); sub.add("Fuentes y Organismos")
        self._sub_libretas(sub.tab("Libretas bancarias"))
        self._sub_programas(sub.tab("Programas presupuestarios"))
        self._sub_fuentes(sub.tab("Fuentes y Organismos"))

    def _sub_libretas(self, tab):
        bar = ctk.CTkFrame(tab, fg_color="transparent"); bar.pack(fill="x", pady=4)
        for txt, cmd in (("Nueva", self._lib_new), ("Editar", self._lib_edit), ("Dar de baja", self._lib_del), ("Importar desde Excel…", self._lib_import)):
            ctk.CTkButton(bar, text=txt, width=150, command=cmd).pack(side="left", padx=4)
        self.lib_all = ctk.CTkCheckBox(bar, text="Ver también las dadas de baja", command=self._load_libretas)
        self.lib_all.pack(side="left", padx=14)
        cols = ("id", "libreta", "descripcion", "nro_cuenta", "banco", "fuente", "organismo", "activa")
        self.tv_lib = ttk.Treeview(tab, columns=cols, show="headings", height=14)
        for c, t, w in zip(cols, ("ID", "Nº Libreta", "Denominación", "Cuenta", "Banco", "Fte.", "Org.", "Activa"), (40, 140, 420, 150, 60, 50, 60, 60)):
            self.tv_lib.heading(c, text=t); self.tv_lib.column(c, width=w, anchor="w")
        self.tv_lib.pack(fill="both", expand=True, pady=6)
        ctk.CTkLabel(tab, text="Excel de libretas: una columna «Nº Libreta» y otra «Denominación» (opcionales: Cuenta, Banco, Fuente, Organismo). La denominación se agrega a la Tabla Plana Integral, "
                               "a los anexos y al informe («Pagos por libreta»). Las libretas del Reporte 9 se dan de alta solas; complete su denominación aquí.",
                     text_color=GRIS, wraplength=1050, justify="left").pack(anchor="w")

    def _sub_programas(self, tab):
        bar = ctk.CTkFrame(tab, fg_color="transparent"); bar.pack(fill="x", pady=4)
        for txt, cmd in (("Nuevo", self._prg_new), ("Editar", self._prg_edit), ("Eliminar", self._prg_del), ("Importar desde Excel…", self._prg_import)):
            ctk.CTkButton(bar, text=txt, width=150, command=cmd).pack(side="left", padx=4)
        self.tv_prg = ttk.Treeview(tab, columns=("codigo", "denominacion"), show="headings", height=14)
        self.tv_prg.heading("codigo", text="Programa"); self.tv_prg.column("codigo", width=100, anchor="w")
        self.tv_prg.heading("denominacion", text="Denominación"); self.tv_prg.column("denominacion", width=800, anchor="w")
        self.tv_prg.pack(fill="both", expand=True, pady=6)
        ctk.CTkLabel(tab, text="Excel de programas: una columna «Programa» (código de 3 dígitos, ej. 000, 001, 210) y otra «Denominación». Es el primer grupo de la categoría programática "
                               "(000.0.001 → programa 000). Se agrega a las tablas planas, a los anexos y al informe («Ejecución por Programa Presupuestario»).",
                     text_color=GRIS, wraplength=1050, justify="left").pack(anchor="w")

    def _sub_fuentes(self, tab):
        """Fuentes de financiamiento y organismos financiadores: código + denominación (2 columnas cada uno)."""
        ctk.CTkLabel(tab, text="Importe desde Excel las fuentes (Código y Denominación) y los organismos financiadores (Código y Denominación): en archivos separados de 2 columnas o en un solo Excel de 4 columnas.",
                     text_color=GRIS, wraplength=1050, justify="left").pack(anchor="w", pady=(2, 4))
        cols = ctk.CTkFrame(tab, fg_color="transparent"); cols.pack(fill="both", expand=True)
        cols.grid_columnconfigure((0, 1), weight=1, uniform="fo"); cols.grid_rowconfigure(1, weight=1)
        self._tv_cat = {}
        for j, (tabla, titulo, singular) in enumerate((("catalogo_fuente", "Fuentes de financiamiento", "fuente"), ("catalogo_organismo", "Organismos financiadores", "organismo"))):
            ctk.CTkLabel(cols, text=titulo, font=ctk.CTkFont(weight="bold"), text_color=AZUL).grid(row=0, column=j, sticky="w", padx=6)
            fr = ctk.CTkFrame(cols, fg_color="transparent"); fr.grid(row=1, column=j, sticky="nsew", padx=6)
            bar = ctk.CTkFrame(fr, fg_color="transparent"); bar.pack(fill="x", pady=2)
            for txt, cmd in (("Nuevo", lambda t=tabla, s=singular: self._cat_edit(t, s, True)), ("Editar", lambda t=tabla, s=singular: self._cat_edit(t, s, False)),
                             ("Eliminar", lambda t=tabla: self._cat_del(t)), ("Importar Excel…", lambda t=tabla, s=singular: self._cat_import(t, s))):
                ctk.CTkButton(bar, text=txt, width=95, command=cmd).pack(side="left", padx=2)
            tv = ttk.Treeview(fr, columns=("codigo", "denominacion"), show="headings", height=13)
            tv.heading("codigo", text="Código"); tv.column("codigo", width=70, anchor="w")
            tv.heading("denominacion", text="Denominación"); tv.column("denominacion", width=380, anchor="w")
            tv.pack(fill="both", expand=True, pady=4)
            self._tv_cat[tabla] = tv
        ctk.CTkButton(tab, text="Importar fuentes y organismos desde un solo Excel (4 columnas)…", width=420, command=self._cat_import4).pack(anchor="w", pady=6)

    def _load_catalogos_cfg(self):
        for tabla, tv in self._tv_cat.items():
            tv.delete(*tv.get_children())
            for r in self.db.list_catalogo(tabla).itertuples():
                tv.insert("", "end", values=(r.codigo, r.denominacion))

    def _cat_edit(self, tabla, singular, nuevo):
        tv = self._tv_cat[tabla]
        cod, den = "", ""
        if not nuevo:
            sel = tv.selection()
            if not sel:
                messagebox.showinfo("Catálogo", f"Seleccione una {singular} de la lista."); return
            cod, den = tv.item(sel[0], "values")
        dlg = ProgramaDialog(self, cod, den, titulo=singular.capitalize(), etiqueta=f"Código de {singular} *"); self.wait_window(dlg)
        if dlg.result:
            try:
                self.db.upsert_catalogo(tabla, *dlg.result); self._load_catalogos_cfg()
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Catálogo", str(e))

    def _cat_del(self, tabla):
        tv = self._tv_cat[tabla]
        sel = tv.selection()
        if sel and messagebox.askyesno("Eliminar", "¿Eliminar el registro seleccionado?"):
            self.db.set_catalogo(tabla, str(tv.item(sel[0], "values")[0]), ""); self._load_catalogos_cfg()

    def _cat_import(self, tabla, singular):
        f = filedialog.askopenfilename(title=f"Excel de {singular}s (código y denominación)", filetypes=[("Excel", "*.xlsx *.xls")])
        if not f:
            return
        try:
            n, errs = self.db.import_catalogo_excel(tabla, f)
            self._load_catalogos_cfg()
            messagebox.showinfo("Importación", f"{n} registros importados o actualizados." + ("\n\nAvisos:\n" + "\n".join(errs[:8]) if errs else ""))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Importación", str(e))

    def _cat_import4(self):
        f = filedialog.askopenfilename(title="Excel de fuentes y organismos (4 columnas)", filetypes=[("Excel", "*.xlsx *.xls")])
        if not f:
            return
        try:
            r = self.db.import_fuentes_organismos_excel(f)
            self._load_catalogos_cfg()
            messagebox.showinfo("Importación", f"Fuentes: {r['fuente'][0]} · Organismos: {r['organismo'][0]}" + ("\n\nAvisos:\n" + "\n".join((r['fuente'][1] + r['organismo'][1])[:8]) if (r['fuente'][1] or r['organismo'][1]) else ""))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Importación", str(e))

    def _load_libretas(self):
        self.tv_lib.delete(*self.tv_lib.get_children())
        df = self.db.list_libretas(solo_activas=not bool(self.lib_all.get()))
        for r in df.itertuples():
            self.tv_lib.insert("", "end", values=(r.id, r.libreta, r.descripcion, r.nro_cuenta, r.banco, r.fuente, r.organismo, "Sí" if r.activa else "No"))
        self._load_programas()
        self._load_catalogos_cfg()

    def _load_programas(self):
        self.tv_prg.delete(*self.tv_prg.get_children())
        for r in self.db.list_programas().itertuples():
            self.tv_prg.insert("", "end", values=(r.codigo, r.denominacion))

    def _lib_sel(self):
        s = self.tv_lib.selection()
        if not s:
            messagebox.showinfo("Libretas", "Seleccione una libreta de la lista."); return None
        v = self.tv_lib.item(s[0], "values")
        return dict(id=int(v[0]), libreta=v[1], descripcion=v[2], nro_cuenta=v[3], banco=v[4], fuente=v[5], organismo=v[6], activa=1 if v[7] == "Sí" else 0)

    def _lib_new(self):
        dlg = LibretaDialog(self); self.wait_window(dlg)
        if dlg.result:
            try:
                self.db.upsert_libreta(**dlg.result); self._load_libretas()
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Libreta", str(e))

    def _lib_edit(self):
        d = self._lib_sel()
        if not d:
            return
        dlg = LibretaDialog(self, d); self.wait_window(dlg)
        if dlg.result:
            try:
                self.db.upsert_libreta(**dlg.result, id=d["id"]); self._load_libretas()
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Libreta", str(e))

    def _lib_del(self):
        d = self._lib_sel()
        if d and messagebox.askyesno("Baja", f"¿Dar de baja la libreta {d['libreta']}? (queda registrada como inactiva)"):
            self.db.delete_libreta(d["id"]); self._load_libretas()

    def _lib_import(self):
        f = filedialog.askopenfilename(title="Excel de libretas (Nº libreta y denominación)", filetypes=[("Excel", "*.xlsx *.xls")])
        if not f:
            return
        try:
            n, errs = self.db.import_libretas_excel(f)
            self._load_libretas()
            messagebox.showinfo("Importación de libretas", f"{n} libretas importadas o actualizadas." + ("\n\nAvisos:\n" + "\n".join(errs[:8]) if errs else ""))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Importación de libretas", str(e))

    def _prg_sel(self):
        s = self.tv_prg.selection()
        if not s:
            messagebox.showinfo("Programas", "Seleccione un programa de la lista."); return None
        return self.tv_prg.item(s[0], "values")

    def _prg_new(self):
        dlg = ProgramaDialog(self); self.wait_window(dlg)
        if dlg.result:
            try:
                self.db.upsert_programa(*dlg.result); self._load_programas()
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Programa", str(e))

    def _prg_edit(self):
        v = self._prg_sel()
        if not v:
            return
        dlg = ProgramaDialog(self, v[0], v[1]); self.wait_window(dlg)
        if dlg.result:
            try:
                self.db.upsert_programa(*dlg.result); self._load_programas()
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Programa", str(e))

    def _prg_del(self):
        v = self._prg_sel()
        if v and messagebox.askyesno("Eliminar", f"¿Eliminar el programa {v[0]}?"):
            self.db.delete_programa(v[0]); self._load_programas()

    def _prg_import(self):
        f = filedialog.askopenfilename(title="Excel de programas (código y denominación)", filetypes=[("Excel", "*.xlsx *.xls")])
        if not f:
            return
        try:
            n, errs = self.db.import_programas_excel(f)
            self._load_programas()
            messagebox.showinfo("Importación de programas", f"{n} programas importados o actualizados." + ("\n\nAvisos:\n" + "\n".join(errs[:8]) if errs else ""))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Importación de programas", str(e))

    # ---- 3. Carga y procesamiento ----
    def _tab_carga(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent"); top.pack(fill="x")
        ctk.CTkLabel(top, text="Fecha de corte (dd/mm/aaaa):").pack(side="left", padx=(4, 6))
        self.e_corte = ctk.CTkEntry(top, width=110); self.e_corte.pack(side="left"); self.e_corte.insert(0, datetime.today().strftime("%d/%m/%Y"))
        ctk.CTkLabel(top, text="Gestión:").pack(side="left", padx=(16, 6))
        self.e_gest = ctk.CTkEntry(top, width=70); self.e_gest.pack(side="left"); self.e_gest.insert(0, str(self.db.get_entidad().get("gestion") or datetime.today().year))
        self.chk_corte = ctk.CTkCheckBox(top, text="Excluir movimientos posteriores al corte (R9/R10)"); self.chk_corte.pack(side="left", padx=18); self.chk_corte.select()
        ctk.CTkLabel(tab, text="Tip: suelte todos los archivos juntos sobre la ventana y se clasificarán solos." if HAS_DND else "Arrastrar y soltar no disponible: use «Examinar…».",
                     text_color=GRIS, anchor="w").pack(fill="x", padx=6, pady=(4, 0))
        grid = ctk.CTkFrame(tab, fg_color="transparent"); grid.pack(fill="x", pady=6)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="z")
        self.zones: dict[str, DropZone] = {}
        for i, (code, tit, exts, req) in enumerate(ZONAS):
            z = DropZone(grid, code, tit, exts, self._zones_changed, req)
            z.grid(row=i // 2, column=i % 2, padx=5, pady=4, sticky="ew")
            self.zones[code] = z
        act = ctk.CTkFrame(tab, fg_color="transparent"); act.pack(fill="x", pady=4)
        self.btn_val = ctk.CTkButton(act, text="1 · Validar columnas", width=170, command=self._validar, state="disabled"); self.btn_val.pack(side="left", padx=4)
        self.btn_run = ctk.CTkButton(act, text="2 · Procesar y consolidar", width=200, fg_color=VERDE, hover_color=VERDE_HOVER, command=self._procesar, state="disabled"); self.btn_run.pack(side="left", padx=4)
        self.pb = ctk.CTkProgressBar(act, width=320); self.pb.pack(side="left", padx=14); self.pb.set(0)
        self.lbl_pb = ctk.CTkLabel(act, text="", text_color=GRIS); self.lbl_pb.pack(side="left")
        cards = ctk.CTkFrame(tab, fg_color="transparent"); cards.pack(fill="x", pady=4)
        acc = {"leidos": AZUL_CLARO, "basura": GRIS_BTN, "renom": DORADO, "conc": VERDE, "pend": "#C05621", "sin": "#6B46C1"}
        self.cards = {k: StatCard(cards, t, acc[k]) for k, t in (("leidos", "Registros leídos"), ("basura", "Filas basura eliminadas"), ("renom", "Columnas renombradas"),
                                                         ("conc", "Conciliación R9–R10"), ("pend", "C-31 pendientes de pago"), ("sin", "R10 sin cruce"))}
        for i, c in enumerate(self.cards.values()):
            c.grid(row=0, column=i, padx=4, sticky="ew"); cards.grid_columnconfigure(i, weight=1, uniform="c")
        self.console = Console(tab, height=220)
        self.console.pack(fill="both", expand=True, pady=4)

    def _zones_changed(self):
        ok = all(self.zones[c].path for c in ("R1", "R9", "R10"))
        st = "normal" if ok and not self.busy else "disabled"
        self.btn_val.configure(state=st); self.btn_run.configure(state=st)
        self.overrides = {}

    def _drop_root(self, event):
        files = parse_dnd_paths(self, event.data)
        for f in files:
            t = detectar_tipo(f)
            if t and t in self.zones:
                self.zones[t].set(f); self.console.write(f"Clasificado como {t}: {Path(f).name}")
            else:
                self.console.write(f"⚠ No se pudo clasificar «{Path(f).name}». Suéltelo en la zona correspondiente.")
        return event.action

    def _archivos(self) -> dict:
        return {c: z.path for c, z in self.zones.items() if z.path}

    def _parse_corte(self):
        try:
            return pd.to_datetime(self.e_corte.get().strip(), format="%d/%m/%Y")
        except ValueError:
            messagebox.showerror("Fecha de corte", "Use el formato dd/mm/aaaa (ej. 24/11/2026)."); return None

    def _validar(self) -> bool:
        """Devuelve True si el usuario confirmó (o no hacía falta confirmar)."""
        try:
            self._status("Analizando cabeceras…"); self.update_idletasks()
            reviews = self.sv.revisar_columnas(self._archivos(), self.overrides)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Validación de columnas", f"No se pudo analizar los archivos:\n{e}"); return False
        need = [r for r in reviews if r.requires_attention or r.mapping.missing_required]
        resumen = []
        for r in reviews:
            for h, lab in r.mapping.renamed():
                resumen.append(f"R{r.seccion[1:]}: «{h}» → {lab}")
        if need:
            dlg = ColumnValidationDialog(self, reviews)
            self.wait_window(dlg)
            if dlg.result is None:
                self._status("Validación cancelada."); return False
            self.overrides = dlg.result
            self.sv.confirmar_columnas(reviews)
            self.console.write("Columnas confirmadas por el usuario y guardadas como alias:")
            for s in resumen:
                self.console.write("   • " + s)
        else:
            self.console.write("✔ Validación de columnas: todas las cabeceras se reconocieron sin cambios.")
        self.cards["renom"].set(str(len(resumen)), DORADO if resumen else VERDE)
        return True

    def _procesar(self):
        corte = self._parse_corte()
        if corte is None or self.busy:
            return
        if not self._validar():
            return
        try:
            gestion = int(self.e_gest.get())
        except ValueError:
            messagebox.showerror("Gestión", "Gestión inválida."); return
        self.busy = True
        self.btn_run.configure(state="disabled"); self.btn_val.configure(state="disabled")
        self.console.clear(); self.pb.set(0)
        arch, ov, ac = self._archivos(), self.overrides, bool(self.chk_corte.get())

        def work():
            try:
                res = self.sv.procesar(arch, corte, gestion, ov, progress=lambda f, m: self.q.put(("p", f, m)), log=lambda s: self.q.put(("l", s)), aplicar_corte=ac)
                self.q.put(("done", res))
            except Exception as e:  # noqa: BLE001
                self.q.put(("err", f"{e}\n\n{traceback.format_exc()}"))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "p":
                    self.pb.set(m[1]); self.lbl_pb.configure(text=m[2])
                elif m[0] == "l":
                    self.console.write(m[1])
                elif m[0] == "psl":
                    self.ps_console.write(m[1])
                elif m[0] == "psok":
                    self.btn_ps.configure(state="normal"); self.ps_console.write("✔ Archivo generado: " + m[1]); self._status("Planillas normalizadas.")
                elif m[0] == "pserr":
                    self.btn_ps.configure(state="normal"); self.ps_console.write("✖ " + m[1]); self._status("Error al normalizar planillas.")
                elif m[0] == "done":
                    self._finish(m[1])
                elif m[0] == "err":
                    self.busy = False; self._zones_changed()
                    self.console.write("✖ ERROR: " + m[1].splitlines()[0])
                    messagebox.showerror("Error al procesar", m[1][:1500])
        except queue.Empty:
            pass
        self.after(120, self._poll)

    def _finish(self, res: Resultado):
        self.busy = False; self.res = res; self._zones_changed()
        s = res.stats
        leidos = sum(s.get(k, {}).get("filas_leidas", 0) for k in ("R1", "R7", "R8", "R9")) + s.get("R10", {}).get("registros", 0)
        basura = sum(sum(s.get(k, {}).get("descartadas", {}).values()) for k in ("R1", "R7")) + s.get("R9", {}).get("filas_basura_eliminadas", 0)
        c = res.cruce.stats
        self.cards["leidos"].set(fmt_bo(leidos, 0)); self.cards["basura"].set(fmt_bo(basura, 0))
        ren = sum(len(s.get(k, {}).get("columnas_renombradas", [])) for k in ("R1", "R7"))
        self.cards["renom"].set(str(ren), DORADO if ren else VERDE)
        pc = c["pct_conciliacion_cantidad"]
        self.cards["conc"].set(fmt_pct(pc), VERDE if pc >= 95 else DORADO)
        self.cards["pend"].set(f"{c['devengados_pendientes']} · Bs {fmt_bo(c['monto_devengado_pendiente'], 0)}", DORADO if c["devengados_pendientes"] else VERDE)
        self.cards["sin"].set(f"{c['r10_sin_cruce']} (SIP {c['r10_sin_cruce_sip']})", DORADO if c["r10_sin_cruce_otros"] else AZUL)
        self.console.write(f"\n✔ Proceso completado en {s['segundos']} s. Ya puede exportar las tablas planas (pestaña 4) y generar los informes (pestaña 5).")
        self._load_historial(); self._load_libretas()
        self._status(f"Proceso #{res.proceso_id} listo · fecha de corte {res.fecha_corte:%d/%m/%Y}")
        self.lbl_pb.configure(text="Listo")

    # ---- 4. Tablas planas ----
    def _tab_planas(self, tab):
        self.out_planas = ctk.StringVar(value=str(config.OUTPUT_DIR()))
        self._carpeta_row(tab, "Carpeta de salida:", self.out_planas)
        ctk.CTkLabel(tab, text="Tablas planas .xlsx: sin celdas combinadas, encabezados en la fila 1, filtros activos, códigos como texto, fechas como fecha e importes numéricos.",
                     text_color=GRIS, wraplength=1000, justify="left").pack(anchor="w", pady=6)
        for i, txt in enumerate(("1 · Tabla Plana Consolidada de Ejecución Presupuestaria (Reporte 1 + 7)", "2 · Tabla Plana Integral Presupuesto–Tesorería (Reporte 9 + 10 + Libretas)",
                                 "3 · Tabla Plana del Reporte 10 (PDF convertido y normalizado)")):
            ctk.CTkButton(tab, text=txt, anchor="w", width=620, command=lambda i=i: self._exportar_planas(i)).pack(anchor="w", pady=4)
        ctk.CTkButton(tab, text="Exportar las 3 tablas planas", fg_color=VERDE, hover_color=VERDE_HOVER, width=620, command=lambda: self._exportar_planas(None)).pack(anchor="w", pady=10)
        self.lst_planas = Console(tab, height=200); self.lst_planas.pack(fill="both", expand=True, pady=6)

    # ---- 7. Normalización de planillas salariales ----
    def _tab_planillas_sal(self, tab):
        self.ps_dir = ctk.StringVar(value=""); self.ps_out = ctk.StringVar(value=str(config.OUTPUT_DIR())); self.ps_r7 = ctk.StringVar(value="")
        ctk.CTkLabel(tab, text="Seleccione la carpeta con los Excel de planillas salariales (varios archivos de estructura similar, de uno o varios meses). "
                     "Se consolidan en UNA tabla plana; la última columna es el mes de la planilla. Si indica el Reporte 7, se agrega la denominación de la apertura programática.",
                     text_color=GRIS, wraplength=1000, justify="left").pack(anchor="w", pady=(2, 6))
        self._carpeta_row(tab, "Carpeta de planillas:", self.ps_dir)
        r = ctk.CTkFrame(tab, fg_color="transparent"); r.pack(fill="x", pady=4)
        ctk.CTkLabel(r, text="Reporte 7 (opcional):", width=130, anchor="w").pack(side="left")
        ctk.CTkEntry(r, textvariable=self.ps_r7, width=600).pack(side="left", padx=4)
        ctk.CTkButton(r, text="Elegir…", width=90, command=lambda: self.ps_r7.set(filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xlsm *.xls")]) or self.ps_r7.get())).pack(side="left", padx=4)
        ctk.CTkButton(r, text="Usar el R7 cargado", width=140, fg_color=GRIS_BTN, hover_color=GRIS,
                      command=lambda: self.ps_r7.set(self.zones["R7"].path or "") if "R7" in self.zones else None).pack(side="left")
        self._carpeta_row(tab, "Carpeta de salida:", self.ps_out)
        self.ps_rec = ctk.CTkCheckBox(tab, text="Incluir subcarpetas"); self.ps_rec.pack(anchor="w", pady=4)
        self.btn_ps = ctk.CTkButton(tab, text="Normalizar planillas salariales", fg_color=VERDE, hover_color=VERDE_HOVER, width=420, command=self._normalizar_planillas)
        self.btn_ps.pack(anchor="w", pady=8)
        self.ps_console = Console(tab, height=260); self.ps_console.pack(fill="both", expand=True, pady=6)

    def _normalizar_planillas(self):
        carpeta = self.ps_dir.get().strip()
        if not carpeta or not Path(carpeta).is_dir():
            self.ps_console.write("✖ Seleccione la carpeta con los Excel de planillas."); return
        r7 = self.ps_r7.get().strip() or (self.zones["R7"].path if "R7" in self.zones and self.zones["R7"].path else None)
        self.ps_console.clear(); self.btn_ps.configure(state="disabled"); self._status("Normalizando planillas…")
        sal, rec = self.ps_out.get(), bool(self.ps_rec.get())

        def work():
            try:
                out, res = self.sv.normalizar_planillas(carpeta, sal, r7, None, rec, log=lambda s: self.q.put(("psl", s)))
                self.q.put(("psok", str(out)))
            except Exception as e:  # noqa: BLE001
                self.q.put(("pserr", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def _carpeta_row(self, tab, label, var):
        r = ctk.CTkFrame(tab, fg_color="transparent"); r.pack(fill="x", pady=4)
        ctk.CTkLabel(r, text=label, width=130, anchor="w").pack(side="left")
        ctk.CTkEntry(r, textvariable=var, width=600).pack(side="left", padx=4)
        ctk.CTkButton(r, text="Cambiar…", width=90, command=lambda: var.set(filedialog.askdirectory() or var.get())).pack(side="left", padx=4)
        ctk.CTkButton(r, text="Abrir carpeta", width=110, fg_color=GRIS_BTN, hover_color=GRIS,
                      command=lambda: (Path(var.get()).mkdir(parents=True, exist_ok=True), abrir_carpeta(var.get()))).pack(side="left")

    def _need_res(self) -> bool:
        if self.res is None:
            messagebox.showinfo("Sin datos", "Primero procese los reportes (pestaña 3) o cargue un proceso del historial (pestaña 6)."); return False
        return True

    def _exportar_planas(self, which):
        if not self._need_res():
            return
        out = Path(self.out_planas.get())
        self._status("Exportando tablas planas…"); self.update_idletasks()
        try:
            files = self.sv.exportar_tablas_planas(self.res, out)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Exportación", str(e)); return
        sel = files if which is None else [files[which]]
        for f in sel:
            self.lst_planas.write("✔ " + str(f))
        self._status(f"{len(sel)} tabla(s) exportada(s) en {out}")

    # ---- 5. Informes ----
    def _tab_informes(self, tab):
        self.out_inf = ctk.StringVar(value=str(config.OUTPUT_DIR()))
        self._carpeta_row(tab, "Carpeta de salida:", self.out_inf)
        self.chk_w = ctk.CTkCheckBox(tab, text="Informe Ejecutivo Word (.docx)"); self.chk_w.pack(anchor="w", pady=4); self.chk_w.select()
        self.chk_p = ctk.CTkCheckBox(tab, text="Informe Ejecutivo PDF (.pdf)"); self.chk_p.pack(anchor="w", pady=4); self.chk_p.select()
        self.chk_x = ctk.CTkCheckBox(tab, text="Cuadros anexos Excel con fórmulas (.xlsx) + auditoría contra el PDF de control"); self.chk_x.pack(anchor="w", pady=4); self.chk_x.select()
        self.chk_full = ctk.CTkCheckBox(tab, text="Incluir TODAS las filas de las tablas detalladas en Word/PDF (puede generar cientos de páginas; por defecto se muestran las de mayor importe y el total va en el Excel)")
        self.chk_full.pack(anchor="w", pady=4)
        ctk.CTkLabel(tab, text="Se redactan dinámicamente el resumen ejecutivo, los cuadros por categoría programática, fuente y grupo de gasto, el análisis SIP, los saldos por "
                               "ejecutar, la conciliación y los gráficos de alta resolución. Los datos institucionales y el logo provienen de la pestaña 1.",
                     text_color=GRIS, wraplength=1000, justify="left").pack(anchor="w", pady=6)
        ctk.CTkButton(tab, text="Generar informes a la fecha de corte", width=320, height=38, fg_color=VERDE, hover_color=VERDE_HOVER, command=self._informes).pack(anchor="w", pady=8)
        self.lst_inf = Console(tab, height=220); self.lst_inf.pack(fill="both", expand=True)

    def _informes(self):
        if not self._need_res():
            return
        out = Path(self.out_inf.get())
        self._status("Generando informes…"); self.update_idletasks()
        try:
            files = self.sv.generar_informes(self.res, out, word=bool(self.chk_w.get()), pdf=bool(self.chk_p.get()), excel=bool(self.chk_x.get()), completo=bool(self.chk_full.get()))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Informes", f"{e}\n\n{traceback.format_exc()[-800:]}"); return
        for f in files:
            self.lst_inf.write("✔ " + str(f))
        for w in getattr(self.sv, "advertencias_informes", []):
            self.lst_inf.write("⚠ " + w + " (detalle en error_informe_planillas.txt)")
        self.sv.advertencias_informes = []
        self._status(f"{len(files)} archivo(s) generados en {out}")

    # ---- 6. Catálogos e historial ----
    def _tab_catalogos(self, tab):
        """Historial de procesos y respaldos (los catálogos de fuentes/organismos/programas/libretas están en «2 · Configuración»)."""
        ctk.CTkLabel(tab, text="Historial de procesos", font=ctk.CTkFont(weight="bold"), text_color=AZUL).pack(anchor="w", padx=6)
        self.tv_h = ttk.Treeview(tab, columns=("id", "corte", "gestion", "creado", "r9"), show="headings", height=12)
        for c, t, w in (("id", "#", 50), ("corte", "Fecha corte", 110), ("gestion", "Gestión", 80), ("creado", "Procesado", 170), ("r9", "Archivo R9", 300)):
            self.tv_h.heading(c, text=t); self.tv_h.column(c, width=w)
        self.tv_h.pack(fill="both", expand=True, padx=6, pady=4)
        bt = ctk.CTkFrame(tab, fg_color="transparent"); bt.pack(fill="x", pady=4, padx=6)
        for t, cmd in (("Cargar", self._h_load), ("Eliminar", self._h_del), ("Respaldar BD ahora", self._backup), ("Restaurar respaldo…", self._restore)):
            ctk.CTkButton(bt, text=t, width=160, command=cmd).pack(side="left", padx=3)
        ctk.CTkLabel(tab, text="Cargar un proceso permite volver a exportar tablas e informes sin leer otra vez los archivos. Las denominaciones de programas, fuentes, organismos y libretas se aplican con los valores actuales de «2 · Configuración».",
                     text_color=GRIS, wraplength=1050, justify="left").pack(anchor="w", padx=6)

    def _load_historial(self):
        self.tv_h.delete(*self.tv_h.get_children())
        for r in self.db.list_procesos().itertuples():
            self.tv_h.insert("", "end", values=(r.id, r.fecha_corte, r.gestion, r.creado.replace("T", " "), r.r9_archivo))

    def _h_sel(self):
        s = self.tv_h.selection()
        return int(self.tv_h.item(s[0], "values")[0]) if s else None

    def _h_load(self):
        pid = self._h_sel()
        if pid is None:
            return
        try:
            self._status("Cargando proceso…"); self.update_idletasks()
            self.res = self.sv.cargar_proceso(pid)
            self._status(f"Proceso #{pid} cargado: ya puede exportar tablas e informes.")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Historial", str(e))

    def _h_del(self):
        pid = self._h_sel()
        if pid and messagebox.askyesno("Eliminar", f"¿Eliminar el proceso #{pid} y sus datos?"):
            self.db.delete_proceso(pid); self._load_historial()

    def _backup(self):
        p = self.db.backup()
        messagebox.showinfo("Respaldo", f"Respaldo creado:\n{p}")

    def _restore(self):
        f = filedialog.askopenfilename(title="Respaldo", filetypes=[("Base de datos", "*.db")], initialdir=str(self.db.path.parent / "respaldos"))
        if f and messagebox.askyesno("Restaurar", "Se reemplazará la base de datos actual por el respaldo. ¿Continuar?"):
            self.db.backup()
            self.db.restore(f); self.sv = Servicio(self.db)
            self._load_entidad(); self._load_libretas(); self._load_historial()

    def _status(self, t):
        self.status.configure(text=t)


def _registrar_error(titulo: str):
    """Guarda el error en %APPDATA%\\JBReportesSIGEP\\error.log y avisa al usuario (la app es de ventana: sin consola no se vería)."""
    import traceback as tb
    texto = tb.format_exc()
    try:
        (config.data_dir() / "error.log").write_text(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {titulo}\n{texto}", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    try:
        import tkinter as tk
        r = tk.Tk(); r.withdraw()
        messagebox.showerror("JB Reportes SIGEP", f"{titulo}\n\n{texto[-900:]}\n\nDetalle guardado en: {config.data_dir() / 'error.log'}")
        r.destroy()
    except Exception:  # noqa: BLE001
        pass


def _instancia_unica():
    """Evita copias fantasma: si ya hay una ventana abierta, no se abre otra. Devuelve el socket (mantenerlo vivo) o None."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 47653))
        s.listen(1)
        return s
    except OSError:
        return None


def _limpiar_after(w):
    """Cancela los temporizadores pendientes de una ventana que se va a destruir (evita avisos 'invalid command name')."""
    try:
        for ident in w.tk.call("after", "info"):
            w.after_cancel(ident)
    except Exception:  # noqa: BLE001
        pass


def licencia_gate(auto: bool = False) -> bool:
    """Resuelve la licencia ANTES de crear la ventana principal. True = continuar."""
    e = licencia.estado()
    if e.ok and e.modo == "licenciada":
        return True
    w = LicenseWindow(e)
    try:
        ico = config.resource_path("assets/jb_icon.ico")
        if ico.exists() and __import__("sys").platform.startswith("win"):
            w.iconbitmap(str(ico))
    except Exception:  # noqa: BLE001
        pass
    if auto:                                           # autoprueba: pulsa «Continuar en modo de prueba» sola
        w.after(800, w._continuar)
    w.mainloop()
    ok = w.result
    try:
        _limpiar_after(w)
        w.destroy()
    except Exception:  # noqa: BLE001
        pass
    return bool(ok and licencia.estado().ok)


def run(selftest_ui: bool = False) -> bool:
    """Arranque: instancia única → licencia → ventana principal. Con selftest_ui verifica que la ventana quede VISIBLE y sale."""
    lock = _instancia_unica()
    if lock is None:
        try:
            import tkinter as tk
            r = tk.Tk(); r.withdraw()
            messagebox.showinfo("JB Reportes SIGEP", "La aplicación ya está abierta. Búsquela en la barra de tareas.")
            r.destroy()
        except Exception:  # noqa: BLE001
            pass
        return selftest_ui is False
    try:
        if not licencia_gate(auto=selftest_ui):
            return False
        app = App()
        estado = {"ok": False}

        def verificar():
            visible = bool(app.winfo_viewable()) and app.state() == "normal"
            estado["ok"] = visible
            marcador = os.environ.get("JB_UI_MARKER")
            if marcador:
                Path(marcador).write_text("UI_OK" if visible else "UI_INVISIBLE", encoding="utf-8")
            app.quit()                                  # sale del mainloop; la destrucción se hace abajo, en orden

        if selftest_ui:
            app.after(2500, verificar)
        app.mainloop()
        try:
            app.destroy()
        except Exception:  # noqa: BLE001
            pass
        return estado["ok"] if selftest_ui else True
    except Exception:  # noqa: BLE001
        _registrar_error("Error al iniciar JB Reportes SIGEP")
        return False
    finally:
        lock.close()
