"""Carga de propuestas organizadas en carpetas anidadas (caso real: un proponente = muchas subcarpetas y PDF)."""
from anpe.pdf.extractor import ruta_larga
from anpe.servicios import Cancelado
from tests.pdf_fixtures import make_propuesta
from tests.test_integracion import _proceso_bienes, entorno, servicio  # noqa: F401


def test_ruta_larga_windows():
    assert ruta_larga(r"C:\Users\x\a.pdf", nt=True).startswith("\\\\?\\")
    assert ruta_larga(r"\\srv\comp\a.pdf", nt=True).startswith("\\\\?\\UNC\\srv")
    assert ruta_larga("\\\\?\\C:\\a.pdf", nt=True) == "\\\\?\\C:\\a.pdf"
    assert ruta_larga("/tmp/a.pdf", nt=False) == "/tmp/a.pdf"


def test_carpetas_anidadas_rutas_largas_y_archivos_defectuosos(entorno):
    db, us, tmp = entorno
    sv = servicio(db, us, "resp", "Resp12345")
    pid = _proceso_bienes(sv, tmp)
    raiz = tmp / "PROPUESTAS"
    largo = "x" * 90
    p1 = raiz / "PROPONENTE 1 EMPRESA UNO" / f"2. Formulario A-4 respaldos {largo}" / f"3. Sub {largo}" / "tercera"
    p1.mkdir(parents=True)
    assert len(str(p1)) > 260
    make_propuesta(p1 / "Form A-4  Experiencia GERENTE.pdf", nombre="EMPRESA UNO S.R.L.")
    (raiz / "PROPONENTE 1 EMPRESA UNO" / "defectuoso.pdf").write_bytes(b"no soy un pdf")
    (raiz / "PROPONENTE 1 EMPRESA UNO" / "garantia.jpg").write_bytes(b"\xff\xd8")
    p2 = raiz / "PROPONENTE 2 EMPRESA DOS"
    p2.mkdir()
    make_propuesta(p2 / "FORMULARIOA-5SUPERVISOR.pdf", nombre="EMPRESA DOS LTDA.", total="150.000,00", literal="Ciento cincuenta mil 00/100")

    grupos = sv.explorar_carpeta(raiz)
    assert [g[0] for g in grupos] == ["PROPONENTE 1 EMPRESA UNO", "PROPONENTE 2 EMPRESA DOS"]
    assert len(grupos[0][1]) == 2 and len(grupos[0][2]) == 1  # 2 PDF (uno defectuoso) y 1 JPG

    mensajes = []
    res = sv.importar_masivo(pid, [raiz], ocr="no", mensaje=mensajes.append)
    assert len(res) == 2 and len(mensajes) == 3
    assert any("NO SE PUDO LEER" in a and "defectuoso.pdf" in a for a in res[0][2])  # no abortó la carga
    assert res[0][1] == "EMPRESA UNO S.R.L."


def test_cancelar_conserva_lo_cargado_y_marca_por_nombre(entorno):
    db, us, tmp = entorno
    sv = servicio(db, us, "resp", "Resp12345")
    pid = _proceso_bienes(sv, tmp)
    d = tmp / "P" / "UNO"
    d.mkdir(parents=True)
    make_propuesta(d / "a.pdf")
    make_propuesta(d / "b.pdf")

    def msg(t):
        if "Archivo 2" in t:
            raise Cancelado()
    res = sv.importar_masivo(pid, [tmp / "P"], ocr="no", mensaje=msg)
    assert res[0][2][-1] == "CANCELADO"
    assert len([d for d in sv.documentos(pid) if d["tipo"] == "PROPUESTA"]) == 1
    prop = res[0][0]
    pendientes = [v["codigo"] for v in sv.v1(prop) if not v["presento"]]
    assert pendientes
    cod = pendientes[0]  # p. ej. A-1, A-2a, C-2...
    sv._marcar_por_nombre(prop, f"FORMULARIO{cod.replace('-', '')} escaneado.pdf")
    fila = next(v for v in sv.v1(prop) if v["codigo"] == cod)
    assert fila["presento"] and "nombre de archivo" in fila["observacion"]
