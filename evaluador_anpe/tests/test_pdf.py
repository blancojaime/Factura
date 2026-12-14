import pytest

from anpe.pdf import cruce
from anpe.pdf.dbc_parser import analizar_dbc
from anpe.pdf.extractor import extraer_pdf
from anpe.pdf.propuesta_parser import analizar_propuesta
from anpe.rules import catalogo as C
from tests.pdf_fixtures import make_dbc, make_propuesta


@pytest.fixture(scope="module")
def dbc(tmp_path_factory):
    p = tmp_path_factory.mktemp("pdf") / "dbc.pdf"
    make_dbc(p)
    return analizar_dbc(extraer_pdf(p, ocr="no"))


def test_dbc_datos_generales(dbc):
    assert dbc.cuce == "24-0123-00-1234567-1-1"
    assert "Municipal de Prueba" in dbc.entidad
    assert "equipos de computación" in dbc.objeto
    assert dbc.precio_referencial == 150000.0
    assert dbc.modelo_sugerido == "BIENES"
    assert dbc.metodo_sugerido == C.PEMB
    assert dbc.forma_adj_sugerida == C.TOTAL
    assert dbc.plazo.startswith("30 días")


def test_dbc_especificaciones_y_c2(dbc):
    assert len(dbc.requisitos) == 4
    assert "16 GB" in dbc.requisitos[0].descripcion
    assert dbc.requisitos[0].cantidad == 10
    assert [c.puntaje_max for c in dbc.criterios_c2] == [20.0, 15.0]
    assert any("05/03/2026" == f for _, f, _ in dbc.cronograma)


def test_propuesta_formularios_y_montos(tmp_path):
    p = tmp_path / "p.pdf"
    make_propuesta(p)
    doc = extraer_pdf(p, ocr="no")
    info = analizar_propuesta(doc, C.MODELOS["BIENES"])
    assert {"A-1", "A-2a", "C-1", "RE"} <= set(info.formularios)
    assert "TECNOLOGÍA ANDINA" in info.nombre and info.nit == "1023456022"
    assert info.tipo_sugerido == C.PJ
    assert info.total_numeral == 140000.0 and info.total_literal == 140000.0
    assert info.lineas and info.lineas[0].precio_unitario == 14000.0
    assert any("firma" in a.lower() for a in info.advertencias)  # sin firma digital embebida


def test_cruce_cumple_mejora_y_no_cumple(tmp_path):
    p = tmp_path / "p.pdf"
    make_propuesta(p, ram="8 GB", ssd="1 TB", garantia="36 meses")
    txt = extraer_pdf(p, ocr="no").texto_plano
    reqs = [(1, "Computadora portátil con procesador de 8 núcleos y memoria RAM mínimo 16 GB"),
            (2, "Disco de estado sólido de capacidad mínima 512 GB"),
            (3, "Garantía del fabricante mínimo 24 meses"),
            (4, "Pantalla de 14 pulgadas con resolución Full HD"),
            (5, "Certificación ISO 9001 vigente del fabricante")]
    r = cruce.cruzar(reqs, txt)
    assert r[1].resultado == "NO CUMPLE"  # ofrece 8 GB < 16 GB
    assert r[2].resultado == "CUMPLE" and r[2].mejora  # 1 TB > 512 GB
    assert r[3].resultado == "CUMPLE" and r[3].mejora  # 36 > 24 meses
    assert r[4].resultado == "CUMPLE"
    assert r[5].resultado in ("NO CUMPLE", "REVISAR")


def test_firma_digital_detectada(tmp_path):
    p = tmp_path / "f.pdf"
    make_propuesta(p)
    data = p.read_bytes() + b"\n% fake\n<< /Type /Sig /Filter /Adobe.PPKLite /Name (JUAN PEREZ) /M (D:20260301120000-04'00') /ByteRange [0 10 20 30] >>\n"
    p.write_bytes(data)
    doc = extraer_pdf(p, ocr="no")
    assert doc.tiene_firma_digital and doc.firmas[0]["nombre"] == "JUAN PEREZ" and doc.firmas[0]["fecha"] == "2026-03-01"
    assert any("firmadigital.bo" in a for a in doc.advertencias)


def test_lectura_alternativa_si_pdfplumber_falla(tmp_path, monkeypatch):
    """Un PDF con estructura atípica (pdfplumber lanza TypeError) debe leerse con pdfium, no abortar."""
    import pdfplumber.page

    from anpe.pdf.extractor import extraer_pdf
    from tests.pdf_fixtures import make_propuesta
    ruta = tmp_path / "p.pdf"
    make_propuesta(ruta)

    def roto(self, *a, **k):
        raise TypeError("float() argument must be a string or a real number, not 'NoneType'")
    monkeypatch.setattr(pdfplumber.page.Page, "extract_text", roto)
    doc = extraer_pdf(ruta, "no")
    assert len(doc.paginas) >= 1 and "TECNOLOG" in doc.texto_plano.upper() or "A-1" in doc.texto_plano
    assert any("alternativa" in a for a in doc.advertencias)
