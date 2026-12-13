"""Autodiagnóstico: `EvaluadorANPE.exe --selftest` verifica que el ejecutable empaquetado incluye todo
(cifrado, lectura de PDF, motor de reglas, generación de .docx y .xlsx)."""
from __future__ import annotations

import tempfile
from pathlib import Path


def _pdf_minimo(ruta: Path):
    stream = b"BT /F1 12 Tf 72 720 Td (FORMULARIO A-1 Precio Referencial: Bs. 1.500,00) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, x)
    ruta.write_bytes(out)


def run() -> int:
    from PyQt6 import QtCore, QtGui, QtWidgets  # noqa: F401  (la interfaz debe poder cargarse)
    from . import seguridad as S
    from .db.securedb import SecureDB
    from .pdf.extractor import extraer_pdf
    from .rules import catalogo as C
    from .servicios import Servicio

    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        db = SecureDB(d / "t.anpedb", "clave-prueba-1", crear=True)
        us = S.Usuarios(db, S.Bitacora(db))
        us.crear("resp", "Responsable", "RESPONSABLE", "Resp12345")
        sv = Servicio(db, us.autenticar("resp", "Resp12345"))
        pdf = d / "m.pdf"
        _pdf_minimo(pdf)
        doc = extraer_pdf(pdf, ocr="no")
        assert "Precio Referencial" in doc.texto_plano, "lectura de PDF"
        pid = sv.crear_proceso({"cuce": "24-0001-00-1234567-1-1", "entidad": "Entidad", "objeto": "Prueba", "modelo": "BIENES", "metodo": C.PEMB,
                                "forma_adjudicacion": C.TOTAL, "precio_referencial": 1500})
        for t in C.TIPOS_ACTIVIDAD_PREVIA:
            sv.guardar_actividad(pid, t, "", "", "NO_CORRESPONDE", "No corresponde")
        sv.guardar_requisito(pid, {"codigo": "1", "descripcion": "Requisito"})
        p = sv.agregar_proponente(pid, "Empresa", C.PJ)
        for cod in ("A-1", "A-2a", "RE", "C-1"):
            sv.guardar_v1(p, cod, presento=True, firma="ESCANEADA" if cod == "A-1" else None)
        sv.guardar_ofertas(p, [{"cantidad": 1, "precio_unitario": 1000, "total": 1000}], {0: {"numeral": 1000, "literal_texto": "Mil 00/100"}})
        sv.guardar_tecnica(p, sv.requisitos(pid)[0]["id"], "CUMPLE")
        res = sv.evaluar(pid)
        assert res.decisiones[0].tipo == "ADJUDICACIÓN", "motor"
        docx, xlsx = sv.exportar_informes(pid, d / "out")
        assert docx.stat().st_size > 5000 and xlsx.stat().st_size > 3000, "informes"
        db.close()
    print("AUTODIAGNÓSTICO OK: cifrado, PDF, motor, Word y Excel funcionan.")
    return 0
