"""Extracción de texto y tablas de PDF (pdfplumber) con OCR (Tesseract) para páginas escaneadas,
y detección de firmas digitales embebidas (PAdES) para alertar la validación en validar.firmadigital.bo."""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

URL_VALIDACION = "https://validar.firmadigital.bo"
_TESS_WIN = [r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]
MIN_CHARS_PAGINA = 30  # por debajo se considera página escaneada


@dataclass
class PaginaPDF:
    numero: int
    texto: str
    tablas: list = field(default_factory=list)  # list[list[list[str]]]
    ocr: bool = False


@dataclass
class DocumentoPDF:
    ruta: str
    sha256: str
    paginas: list = field(default_factory=list)
    firmas: list = field(default_factory=list)  # [{'nombre','fecha','motivo'}]
    advertencias: list = field(default_factory=list)

    @property
    def texto(self) -> str:
        return "\n".join(f"\f[[PAG {p.numero}]]\n{p.texto}" for p in self.paginas)

    @property
    def texto_plano(self) -> str:
        return "\n".join(p.texto for p in self.paginas)

    @property
    def usa_ocr(self) -> bool:
        return any(p.ocr for p in self.paginas)

    @property
    def tiene_firma_digital(self) -> bool:
        return bool(self.firmas)


def ruta_larga(ruta, nt: bool | None = None) -> str:
    """Windows limita las rutas a 260 caracteres (MAX_PATH): las carpetas de proponentes anidadas suelen superarlo.
    El prefijo \\\\?\\ habilita rutas de hasta ~32 000 caracteres. En otros sistemas devuelve la ruta tal cual."""
    r = str(ruta)
    if nt is None:
        nt = os.name == "nt"
    if not nt or r.startswith("\\\\?\\"):
        return r
    import ntpath
    r = ntpath.abspath(r)
    if r.startswith("\\\\"):
        return "\\\\?\\UNC\\" + r[2:]
    return "\\\\?\\" + r


def sha256_archivo(ruta) -> str:
    h = hashlib.sha256()
    with open(ruta_larga(ruta), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def detectar_firmas_digitales(ruta) -> list:
    """Busca diccionarios de firma (/ByteRange) en el PDF. No valida criptográficamente:
    la validez ante la ADSIB debe verificarse en validar.firmadigital.bo."""
    try:
        with open(ruta_larga(ruta), "rb") as fh:
            data = fh.read()
    except OSError:
        return []
    if b"/ByteRange" not in data:
        return []
    firmas = []
    for m in re.finditer(rb"/ByteRange\s*\[", data):
        ventana = data[max(0, m.start() - 1500): m.start() + 600].decode("latin-1", errors="ignore")
        nombre = re.search(r"/Name\s*\(([^)]{2,120})\)", ventana)
        fecha = re.search(r"/M\s*\(D:(\d{14})", ventana)
        motivo = re.search(r"/Reason\s*\(([^)]{2,160})\)", ventana)
        firmas.append({
            "nombre": nombre.group(1) if nombre else "(no legible: ver certificado)",
            "fecha": f"{fecha.group(1)[:4]}-{fecha.group(1)[4:6]}-{fecha.group(1)[6:8]}" if fecha else "",
            "motivo": motivo.group(1) if motivo else "",
        })
    return firmas


def _ocr_disponible():
    try:
        import pytesseract  # noqa
    except ImportError:
        return None, "pytesseract no está instalado"
    # 1) el complemento OCR del instalador (carpeta «tesseract» junto a «app» y «python»), 2) variable, 3) PATH, 4) rutas típicas
    propio = Path(sys.executable).resolve().parent.parent / "tesseract" / "tesseract.exe"
    cmd = str(propio) if propio.exists() else (os.environ.get("TESSERACT_CMD") or shutil.which("tesseract"))
    if not cmd:
        cmd = next((c for c in _TESS_WIN if os.path.exists(c)), None)
    if not cmd:
        return None, "OCR no instalado: ejecute EvaluadorANPE-OCR-Setup (complemento) o instale Tesseract con el idioma «spa»"
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = cmd
    td = Path(cmd).parent / "tessdata"
    if td.is_dir():
        os.environ["TESSDATA_PREFIX"] = str(td)
    return pytesseract, ""


def _texto_pdfium(ruta, n: int) -> str:
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(open(ruta_larga(ruta), "rb"))
        try:
            return (pdf[n - 1].get_textpage().get_text_range() or "").strip()
        finally:
            pdf.close()
    except Exception:  # noqa
        return ""


def _imagen_pagina(page, ruta, n: int):
    try:
        return page.to_image(resolution=300).original
    except Exception:  # noqa
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(open(ruta_larga(ruta), "rb"))
        try:
            return pdf[n - 1].render(scale=300 / 72).to_pil()
        finally:
            pdf.close()


def _leer_con_pdfium(doc, ruta, ocr, tess, progreso):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(open(ruta_larga(ruta), "rb"))
    try:
        total = len(pdf)
        for i in range(total):
            texto = (pdf[i].get_textpage().get_text_range() or "").strip()
            usado = False
            if tess is not None and ocr != "no" and (ocr == "siempre" or len(texto) < MIN_CHARS_PAGINA):
                try:
                    t2 = tess.image_to_string(pdf[i].render(scale=300 / 72).to_pil(), lang="spa").strip()
                    if len(t2) > len(texto):
                        texto, usado = t2, True
                except Exception as e:  # noqa
                    doc.advertencias.append(f"Pág. {i + 1}: falló el OCR ({e})")
            elif tess is None and ocr != "no" and len(texto) < MIN_CHARS_PAGINA and not any("OCR" in a for a in doc.advertencias):
                doc.advertencias.append("Hay páginas escaneadas sin texto y no se pudo aplicar OCR (instale el complemento OCR).")
            doc.paginas.append(PaginaPDF(i + 1, texto, [], usado))
            if progreso:
                progreso(i + 1, total)
    finally:
        pdf.close()


def _tablas_limpias(page) -> list:
    out = []
    try:
        for t in page.extract_tables() or []:
            filas = [[(c or "").replace("\n", " ").strip() for c in fila] for fila in t if fila and any(c for c in fila)]
            if filas:
                out.append(filas)
    except Exception:  # tablas mal formadas no deben abortar la lectura
        pass
    return out


def extraer_pdf(ruta, ocr: str = "auto", progreso=None) -> DocumentoPDF:
    """ocr: 'auto' (solo páginas sin texto) | 'siempre' | 'no'."""
    import pdfplumber

    ruta = str(ruta)
    doc = DocumentoPDF(ruta, sha256_archivo(ruta))
    doc.firmas = detectar_firmas_digitales(ruta)
    fh = open(ruta_larga(ruta), "rb")
    tess, motivo_ocr = (None, "OCR desactivado") if ocr == "no" else _ocr_disponible()
    avisado = False
    try:
        with fh, pdfplumber.open(fh) as pdf:
            total = len(pdf.pages)
            for i, page in enumerate(pdf.pages, 1):
                try:
                    texto = (page.extract_text() or "").strip()
                    tablas = _tablas_limpias(page) if texto else []
                except Exception as e:  # PDF con estructura atípica: pdfplumber falla en la página; se usa pdfium
                    texto, tablas = _texto_pdfium(ruta, i), []
                    doc.advertencias.append(f"Pág. {i}: lectura alternativa por estructura atípica del PDF ({type(e).__name__}).")
                usado_ocr = False
                if ocr != "no" and (ocr == "siempre" or len(texto) < MIN_CHARS_PAGINA):
                    if tess is not None:
                        try:
                            img = _imagen_pagina(page, ruta, i)
                            try:
                                texto_ocr = tess.image_to_string(img, lang="spa")
                            except Exception:
                                texto_ocr = tess.image_to_string(img)
                            if len(texto_ocr.strip()) > len(texto):
                                texto, usado_ocr = texto_ocr.strip(), True
                        except Exception as e:  # noqa
                            doc.advertencias.append(f"Pág. {i}: falló el OCR ({e})")
                    elif not avisado and len(texto) < MIN_CHARS_PAGINA:
                        doc.advertencias.append(f"Hay páginas escaneadas sin texto y no se pudo aplicar OCR: {motivo_ocr}.")
                        avisado = True
                doc.paginas.append(PaginaPDF(i, texto, tablas, usado_ocr))
                try:
                    page.flush_cache()  # libera memoria en PDF grandes
                except Exception:  # noqa
                    pass
                if progreso:
                    progreso(i, total)
    except Exception as e:
        if type(e).__name__ == "Cancelado":
            raise
        # pdfplumber/pdfminer no pudo abrir o recorrer el archivo: segundo intento completo con pdfium
        doc.paginas.clear()
        _leer_con_pdfium(doc, ruta, ocr, tess, progreso)
        doc.advertencias.append(f"Se usó lectura alternativa (pdfium) porque el lector principal falló: {type(e).__name__}: {e}")
    if doc.firmas:
        doc.advertencias.append(f"Contiene {len(doc.firmas)} firma(s) digital(es) embebida(s): valide cada una en {URL_VALIDACION}.")
    return doc


def pagina_de(doc: DocumentoPDF, patron: str):
    rx = re.compile(patron, re.I)
    for p in doc.paginas:
        if rx.search(p.texto):
            return p.numero
    return None
