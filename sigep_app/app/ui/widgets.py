"""Componentes de interfaz reutilizables."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

try:                                           # arrastrar y soltar (opcional: si falta, quedan los botones 'Examinar')
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except Exception:                              # noqa: BLE001
    DND_FILES, TkinterDnD, HAS_DND = None, None, False

AZUL = "#1F3864"
VERDE = "#2E7D32"
ROJO = "#C62828"
GRIS = "#6B7280"


def parse_dnd_paths(root, data: str) -> list[str]:
    """tkdnd entrega rutas con llaves si contienen espacios: '{C:/Mis archivos/a.xlsx} C:/b.pdf'."""
    try:
        return [str(p) for p in root.tk.splitlist(data)]
    except Exception:  # noqa: BLE001
        return [data.strip("{}")]


def abrir_carpeta(path: str | Path):
    path = str(path)
    if sys.platform.startswith("win"):
        os.startfile(path)                     # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class DropZone(ctk.CTkFrame):
    """Zona para arrastrar y soltar (o examinar) un archivo de un tipo de reporte."""

    def __init__(self, master, code: str, titulo: str, exts: tuple[str, ...], on_change, required: bool = True):
        super().__init__(master, corner_radius=10, border_width=2, border_color="#9CA3AF", fg_color="#F9FAFB")
        self.code, self.exts, self.on_change, self.path = code, exts, on_change, None
        self.grid_columnconfigure(0, weight=1)
        self.lbl_t = ctk.CTkLabel(self, text=titulo + ("" if required else "  (opcional)"), font=ctk.CTkFont(weight="bold"), anchor="w", text_color=AZUL)
        self.lbl_t.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(8, 0))
        self.lbl_f = ctk.CTkLabel(self, text="Arrastre aquí el archivo (" + "/".join(exts) + ")", anchor="w", text_color=GRIS, wraplength=420, justify="left")
        self.lbl_f.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=2)
        bt = ctk.CTkFrame(self, fg_color="transparent")
        bt.grid(row=2, column=0, sticky="w", padx=10, pady=(2, 8))
        ctk.CTkButton(bt, text="Examinar…", width=90, height=26, command=self.browse).pack(side="left")
        ctk.CTkButton(bt, text="Quitar", width=60, height=26, fg_color="#9CA3AF", hover_color="#6B7280", command=lambda: self.set(None)).pack(side="left", padx=6)
        self.lbl_ok = ctk.CTkLabel(self, text="", width=24)
        self.lbl_ok.grid(row=2, column=1, sticky="e", padx=10)
        if HAS_DND:
            for w in (self, self.lbl_t, self.lbl_f):
                try:
                    w.drop_target_register(DND_FILES)
                    w.dnd_bind("<<Drop>>", self._drop)
                except Exception:  # noqa: BLE001
                    pass

    def _drop(self, event):
        files = parse_dnd_paths(self, event.data)
        if files:
            self.set(files[0])
        return event.action

    def browse(self):
        ft = [("Archivos SIGEP", " ".join(f"*{e}" for e in self.exts)), ("Todos", "*.*")]
        f = filedialog.askopenfilename(title="Seleccione el archivo", filetypes=ft)
        if f:
            self.set(f)

    def set(self, path: str | None):
        if path and Path(path).suffix.lower() not in self.exts:
            self.lbl_f.configure(text=f"✖ Formato no válido ({Path(path).suffix}). Se espera {'/'.join(self.exts)}", text_color=ROJO)
            return
        self.path = path
        if path:
            self.lbl_f.configure(text=Path(path).name, text_color="#111827")
            self.lbl_ok.configure(text="✔", text_color=VERDE, font=ctk.CTkFont(size=18, weight="bold"))
            self.configure(border_color=VERDE)
        else:
            self.lbl_f.configure(text="Arrastre aquí el archivo (" + "/".join(self.exts) + ")", text_color=GRIS)
            self.lbl_ok.configure(text="")
            self.configure(border_color="#9CA3AF")
        self.on_change()


class Console(ctk.CTkTextbox):
    def __init__(self, master, **kw):
        super().__init__(master, font=ctk.CTkFont(family="Consolas", size=12), wrap="word", **kw)
        self.configure(state="disabled")

    def write(self, text: str):
        self.configure(state="normal")
        self.insert("end", text + "\n")
        self.see("end")
        self.configure(state="disabled")

    def clear(self):
        self.configure(state="normal"); self.delete("1.0", "end"); self.configure(state="disabled")


class StatCard(ctk.CTkFrame):
    def __init__(self, master, titulo: str):
        super().__init__(master, corner_radius=8, fg_color="#EEF2FF")
        ctk.CTkLabel(self, text=titulo, text_color=GRIS, font=ctk.CTkFont(size=11)).pack(anchor="w", padx=10, pady=(6, 0))
        self.val = ctk.CTkLabel(self, text="—", font=ctk.CTkFont(size=18, weight="bold"), text_color=AZUL)
        self.val.pack(anchor="w", padx=10, pady=(0, 6))

    def set(self, text: str, color: str = AZUL):
        self.val.configure(text=text, text_color=color)
