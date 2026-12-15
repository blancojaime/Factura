"""Módulo de archivo de documentación del personal: requisitos configurables, carga de PDF/imagen, faltantes y reportes."""
import io
import shutil
import subprocess
import tempfile
from datetime import date, timedelta

import docx
import openpyxl
import pytest

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
JPG = b"\xff\xd8\xff\xe0" + b"0" * 64


def _ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json()


def _emp(client, ci):
    return next(p for p in _ok(client.get("/api/archivo/personal?q=" + ci)) if p["ci"].startswith(ci))


def _doc(f, nombre):
    return next(d for d in f["documentos"] if d["nombre"] == nombre)


def test_lista_base_sembrada_y_categorias(client):
    rs = _ok(client.get("/api/archivo/requisitos"))
    nombres = {r["nombre"] for r in rs}
    assert len(rs) >= 15 and any("cédula" in n for n in nombres) and any("Declaración Jurada de Bienes y Rentas" in n for n in nombres)
    claves = {r["clave"] for r in rs if r["clave"]}
    assert {"CONTRATO", "ADENDA", "MEMO_DESIGNACION"} <= claves
    eventual = _emp(client, "5200001")                       # contrato EVENTUAL emitido en test de contratos
    cil = _emp(client, "5200002")
    assert eventual["categoria"] == "EVENTUAL" and cil["categoria"] == "CONSULTOR"
    assert any(r["aplica_consultor"] and not r["aplica_item"] for r in rs) or any(r["aplica_item"] and not r["aplica_consultor"] for r in rs)   # las listas difieren por categoría
    fe, fc = (_ok(client.get(f"/api/archivo/personal/{p['empleado_id']}")) for p in (eventual, cil))
    assert {d["nombre"] for d in fe["documentos"]} != {d["nombre"] for d in fc["documentos"]}


def test_ficha_inicial_todo_faltante_salvo_documentos_del_sistema(client):
    p = _emp(client, "5200001")
    f = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))
    assert f["resumen"]["entregados"] == 0 and f["resumen"]["faltantes"] == f["resumen"]["total"] and f["resumen"]["porcentaje"] == 0 and f["resumen"]["completo"] is False
    contrato = next(d for d in f["documentos"] if d["clave"] == "CONTRATO")
    assert contrato["estado"] == "FALTANTE" and "CT-EV-001/2027" in contrato["en_sistema"]          # el sistema sabe que se emitió, pero falta la copia firmada
    adenda = next(d for d in f["documentos"] if d["clave"] == "ADENDA")
    assert "CT-EV-001/2027-AD01" in adenda["en_sistema"]


def test_requisitos_crud_y_desactivacion(client):
    nuevo = _ok(client.post("/api/archivo/requisitos", json={"nombre": "Certificado de antecedentes policiales", "aplica_item": False, "aplica_eventual": True, "aplica_consultor": False,
                                                              "obligatorio": True, "requiere_vencimiento": True, "orden": 15}))
    assert nuevo["es_base"] is False and nuevo["registros"] == 0
    p = _emp(client, "5200001")
    q = _emp(client, "5200002")
    assert _doc(_ok(client.get(f"/api/archivo/personal/{p['empleado_id']}")), nuevo["nombre"])["estado"] == "FALTANTE"
    assert not any(d["nombre"] == nuevo["nombre"] for d in _ok(client.get(f"/api/archivo/personal/{q['empleado_id']}"))["documentos"])    # no aplica a consultores
    assert client.post("/api/archivo/requisitos", json={"nombre": "ab"}).status_code == 422
    e = _ok(client.put(f"/api/archivo/requisitos/{nuevo['id']}", json={"nombre": nuevo["nombre"], "aplica_item": False, "aplica_eventual": True, "aplica_consultor": True, "obligatorio": False, "orden": 15, "requiere_vencimiento": True}))
    assert e["obligatorio"] is False and e["aplica_consultor"] is True
    assert _ok(client.delete(f"/api/archivo/requisitos/{nuevo['id']}")) == {"eliminado": True, "desactivado": False}       # sin entregas: se elimina
    # con entregas: solo se desactiva y conserva el historial
    r2 = _ok(client.post("/api/archivo/requisitos", json={"nombre": "Documento temporal de prueba", "orden": 16}))
    _ok(client.put(f"/api/archivo/personal/{p['empleado_id']}/docs/{r2['id']}", json={"estado": "ENTREGADO", "folio": "3"}))
    assert _ok(client.delete(f"/api/archivo/requisitos/{r2['id']}")) == {"eliminado": False, "desactivado": True}
    assert not any(d["nombre"] == r2["nombre"] for d in _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))["documentos"])
    assert any(r["id"] == r2["id"] and r["activo"] is False for r in _ok(client.get("/api/archivo/requisitos")))
    # restaurar lista base: no duplica
    assert _ok(client.post("/api/archivo/requisitos/restaurar-base"))["agregados"] == 0


def test_carga_de_pdf_e_imagen_y_descarga(client):
    p = _emp(client, "5200001")
    f = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))
    ced = next(d for d in f["documentos"] if "cédula" in d["nombre"])
    base = f"/api/archivo/personal/{p['empleado_id']}/docs/{ced['requisito_id']}"
    r = _ok(client.post(base + "/archivo", files={"archivo": ("../../mi cédula?.PDF", PDF)}, data={"folio": "1", "fecha_entrega": "2027-03-01"}))
    assert r["archivo"].endswith(".PDF") and "/" not in r["archivo"] and ".." not in r["archivo"] and len(r["sha256"]) == 64
    f = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))
    d = _doc(f, ced["nombre"])
    assert d["estado"] == "ENTREGADO" and d["tiene_archivo"] and d["fecha_entrega"] == "2027-03-01" and d["folio"] == "1" and f["resumen"]["entregados"] == 1 and f["resumen"]["porcentaje"] > 0
    g = client.get(base + "/archivo")
    assert g.status_code == 200 and g.content == PDF and g.headers["content-type"] == "application/pdf" and g.headers["x-content-type-options"] == "nosniff"
    assert "filename" in g.headers["content-disposition"]
    # imagen: reemplaza el archivo anterior
    _ok(client.post(base + "/archivo", files={"archivo": ("cedula.jpeg", JPG)}))
    assert client.get(base + "/archivo").content == JPG
    _ok(client.delete(base + "/archivo"))
    assert client.get(base + "/archivo").status_code == 404
    assert _doc(_ok(client.get(f"/api/archivo/personal/{p['empleado_id']}")), ced["nombre"])["tiene_archivo"] is False


def test_carga_rechaza_archivos_peligrosos_o_invalidos(client):
    p = _emp(client, "5200001")
    rid = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))["documentos"][1]["requisito_id"]
    u = f"/api/archivo/personal/{p['empleado_id']}/docs/{rid}/archivo"
    for nombre, cont in (("virus.pdf", b"MZ\x90\x00 ejecutable"), ("macro.docx", b"PK\x03\x04docx"), ("vacio.pdf", b""), ("script.png", b"<script>alert(1)</script>"),
                        ("grande.pdf", b"%PDF-" + b"0" * (10 * 1024 * 1024 + 10))):
        r = client.post(u, files={"archivo": (nombre, cont)})
        assert r.status_code == 422, (nombre, r.status_code)
    assert client.post(u.replace(str(rid), "99999"), files={"archivo": ("a.pdf", PDF)}).status_code == 404
    assert client.post(u.replace(f"/{p['empleado_id']}/", "/99999/"), files={"archivo": ("a.pdf", PDF)}).status_code == 404
    assert client.post(u, files={"archivo": ("a.pdf", PDF)}, data={"vence": "no-es-fecha"}).status_code == 422


def test_estados_vencido_por_vencer_no_aplica_y_faltante(client):
    p = _emp(client, "5200002")
    f = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))
    ventimientos = [d for d in f["documentos"] if d["requiere_vencimiento"]]
    assert ventimientos, "debe existir al menos un requisito con vencimiento (p. ej. solvencia fiscal)"
    rid = ventimientos[0]["requisito_id"]
    base = f"/api/archivo/personal/{p['empleado_id']}/docs/{rid}"
    hoy = date.today()
    nombre = ventimientos[0]["nombre"]
    est = lambda: _doc(_ok(client.get(f"/api/archivo/personal/{p['empleado_id']}")), nombre)["estado"]
    _ok(client.put(base, json={"estado": "ENTREGADO", "vence": (hoy - timedelta(days=1)).isoformat()}))
    assert est() == "VENCIDO"
    r = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))["resumen"]
    assert r["vencidos"] >= 1 and r["completo"] is False
    _ok(client.put(base, json={"estado": "ENTREGADO", "vence": (hoy + timedelta(days=10)).isoformat()}))
    assert est() == "POR_VENCER"
    _ok(client.put(base, json={"estado": "ENTREGADO", "vence": (hoy + timedelta(days=400)).isoformat()}))
    assert est() == "ENTREGADO"
    # 'No aplica' exige motivo y sale del cómputo
    antes = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))["resumen"]["total"]
    assert client.put(base, json={"estado": "NO_APLICA"}).status_code == 422
    _ok(client.put(base, json={"estado": "NO_APLICA", "observacion": "Servidor extranjero, no corresponde"}))
    assert est() == "NO_APLICA" and _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))["resumen"]["total"] == antes - 1
    _ok(client.put(base, json={"estado": "FALTANTE"}))
    assert est() == "FALTANTE"
    assert client.put(base, json={"estado": "XYZ"}).status_code == 422
    assert client.put(base, json={"estado": "ENTREGADO", "fecha_entrega": (hoy + timedelta(days=30)).isoformat()}).status_code == 422       # entrega futura


def test_completitud_total_y_listado_con_filtros(client):
    p = _emp(client, "5200002")
    f = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))
    for d in f["documentos"]:
        if d["obligatorio"]:
            body = {"estado": "ENTREGADO"}
            if d["requiere_vencimiento"]:
                body["vence"] = (date.today() + timedelta(days=500)).isoformat()
            _ok(client.put(f"/api/archivo/personal/{p['empleado_id']}/docs/{d['requisito_id']}", json=body))
    r = _ok(client.get(f"/api/archivo/personal/{p['empleado_id']}"))["resumen"]
    assert r["completo"] is True and r["porcentaje"] == 100.0 and r["faltantes"] == 0
    comp = {x["ci"] for x in _ok(client.get("/api/archivo/personal?estado=COMPLETO"))}
    inc = {x["ci"] for x in _ok(client.get("/api/archivo/personal?estado=INCOMPLETO"))}
    assert any(c.startswith("5200002") for c in comp) and not any(c.startswith("5200002") for c in inc) and any(c.startswith("5200001") for c in inc)
    assert all(x["categoria"] == "CONSULTOR" for x in _ok(client.get("/api/archivo/personal?categoria=CONSULTOR")))
    assert [x for x in _ok(client.get("/api/archivo/personal?q=5200002"))] and _ok(client.get("/api/archivo/personal?q=zzzz-no-existe")) == []


def test_permanente_es_item_y_sin_contrato_se_trata_como_item_con_aviso(client):
    e = _ok(client.post("/api/empleados", json={"d": {"codigo": "9301", "ci": "5300001", "nombres": "Tomas", "apellidos": "Planta Permanente", "cargo": "Secretario"},
                                                "c": {"modalidad": "PERMANENTE", "haber_basico": 3000, "fecha_inicio": "2026-01-01", "partida": "11000"}}))
    f = _ok(client.get(f"/api/archivo/personal/{e['id']}"))
    assert f["categoria"] == "ITEM" and f["con_contrato"] is True and f["resumen"]["total"] > 0
    from app.db import SessionLocal
    from app.models import Empleado
    from app.services import archivo as A
    with SessionLocal() as s:
        sin = Empleado(codigo="9302", ci="5300003", nombres="Sin", apellidos="Contrato Alguno", cargo="X")
        s.add(sin)
        s.flush()
        ft = A.ficha(s, sin)
        assert ft["categoria"] == "ITEM" and ft["con_contrato"] is False
        s.rollback()


def test_nuevo_servidor_con_datos_basicos_ampliados(client):
    e = _ok(client.post("/api/empleados", json={"d": {"codigo": "9303", "ci": "5300002", "nombres": "Rita", "apellidos": "Datos Basicos", "cargo": "Auxiliar", "domicilio": "Zona Sur, Calle 5 N° 10",
                                                      "profesion": "Abogada", "telefono": "70000000", "correo": "rita@example.com", "nacionalidad": "Boliviana", "estado_civil": "Casado(a)"},
                                                "c": {"modalidad": "EVENTUAL", "haber_basico": 3000, "fecha_inicio": "2026-01-01"}}))
    g = _ok(client.get(f"/api/empleados/{e['id']}"))
    assert (g["domicilio"], g["profesion"], g["telefono"], g["correo"], g["estado_civil"]) == ("Zona Sur, Calle 5 N° 10", "Abogada", "70000000", "rita@example.com", "Casado(a)")
    _ok(client.put(f"/api/empleados/{e['id']}", json={"codigo": "9303", "ci": "5300002", "nombres": "Rita", "apellidos": "Datos Basicos", "cargo": "Auxiliar", "profesion": "Contadora"}))
    assert _ok(client.get(f"/api/empleados/{e['id']}"))["profesion"] == "Contadora"


# ------------------------------------------------------------------------------------------ reportes
def _pdf_texto(data: bytes) -> str:
    if not shutil.which("pdftotext"):
        return ""
    f = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    f.write(data)
    f.close()
    return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout


def test_reporte_individual_pdf_y_word(client):
    p = _emp(client, "5200001")
    r = client.get(f"/api/archivo/personal/{p['empleado_id']}/reporte.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF" and "Archivo_5200001" in r.headers["content-disposition"]
    t = _pdf_texto(r.content)
    if t:
        for esperado in ("CONTRATO PRUEBA", "5200001", "Entregados", "Faltantes", "Eventual", "FALTANTE"):
            assert esperado.lower() in t.lower(), esperado
    w = client.get(f"/api/archivo/personal/{p['empleado_id']}/reporte.docx")
    assert w.status_code == 200 and w.content[:2] == b"PK"
    d = docx.Document(io.BytesIO(w.content))
    txt = "\n".join(x.text for x in d.paragraphs) + "\n".join(c.text for tb in d.tables for rw in tb.rows for c in rw.cells)
    assert "ANA CONTRATO PRUEBA" in txt.upper() and "Faltante" in txt or "FALTANTE" in txt
    assert client.get("/api/archivo/personal/99999/reporte.pdf").status_code == 404


def test_informe_word_estado_del_archivo(client):
    r = client.get("/api/archivo/informe.docx?cite=INF-ARCH-001/2027")
    assert r.status_code == 200 and r.content[:2] == b"PK"
    d = docx.Document(io.BytesIO(r.content))
    txt = "\n".join(x.text for x in d.paragraphs) + "\n" + "\n".join(c.text for tb in d.tables for rw in tb.rows for c in rw.cells)
    for esperado in ("INFORME", "INF-ARCH-001/2027", "ARCHIVO", "Consultor", "Eventual", "CONCLUSIONES", "RECOMENDACIONES"):
        assert esperado.lower() in txt.lower(), esperado
    assert "{{" not in txt


def test_matriz_xlsx(client):
    r = client.get("/api/archivo/matriz.xlsx")
    assert r.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(r.content))
    ws = wb.worksheets[0]
    cab = [c.value for c in ws[1]] + [c.value for c in ws[2]] + [c.value for c in ws[3]]
    assert any(v and "C.I." in str(v) for v in cab)
    celdas = [c.value for row in ws.iter_rows() for c in row if c.value is not None]
    assert "5200001" in " ".join(str(c) for c in celdas) and not any(str(c).startswith("=") for c in celdas)          # sin fórmulas inyectables


def test_roles_y_auditoria(client):
    _ok(client.post("/api/usuarios", json={"username": "lector10", "password": "Lector#2026", "rol": "CONSULTA"}))
    tok = _ok(client.post("/api/auth/login", json={"username": "lector10", "password": "Lector#2026"}))["token"]
    h = {"Authorization": f"Bearer {tok}"}
    p = _emp(client, "5200001")
    assert client.get("/api/archivo/personal", headers=h).status_code == 200 and client.get(f"/api/archivo/personal/{p['empleado_id']}", headers=h).status_code == 200
    base = f"/api/archivo/personal/{p['empleado_id']}/docs/1"
    assert client.put(base, json={"estado": "ENTREGADO"}, headers=h).status_code == 403
    assert client.post(base + "/archivo", files={"archivo": ("a.pdf", PDF)}, headers=h).status_code == 403
    assert client.post("/api/archivo/requisitos", json={"nombre": "No autorizado"}, headers=h).status_code == 403
    assert client.delete(base + "/archivo", headers=h).status_code == 403
    assert client.get("/api/archivo/personal").status_code == 200 and client.get("/api/archivo/personal", headers={"Authorization": "Bearer x"}).status_code == 401
    acc = {a["accion"] for a in _ok(client.get("/api/auditoria?limite=2000"))}
    assert {"ARCHIVO_SUBIR", "ARCHIVO_MARCAR", "ARCHIVO_FALTANTE", "ARCHIVO_QUITAR_COPIA", "DESACTIVAR_REQUISITO_ARCHIVO"} <= acc
    from app import audit
    from app.db import SessionLocal
    with SessionLocal() as s:
        assert audit.verificar_cadena(s)["ok"] is True                                       # la cadena de auditoría sigue íntegra


def test_licencia_solo_lectura_bloquea_nuevos_endpoints():
    from app.licencia import requiere_bloqueo
    for ruta in ("/api/contratos-doc/reporte-resumen.pdf", "/api/contratos-doc/5/docx", "/api/archivo/matriz.xlsx", "/api/archivo/informe.docx", "/api/archivo/personal/3/reporte.pdf"):
        assert requiere_bloqueo("GET", ruta) is True, ruta
    assert requiere_bloqueo("GET", "/api/archivo/personal") is False and requiere_bloqueo("GET", "/api/contratos-doc") is False
    assert requiere_bloqueo("POST", "/api/archivo/personal/3/docs/1/archivo") is True and requiere_bloqueo("POST", "/api/contratos-doc/1/emitir") is True


def test_listas_de_la_entidad_por_categoria(client):
    rs = _ok(client.get("/api/archivo/requisitos"))
    item = {r["nombre"] for r in rs if r["aplica_item"]}
    cons = {r["nombre"] for r in rs if r["aplica_consultor"]}
    assert any(n.startswith("A) Formulario DTH-04") for n in item) and any("SIGEP" in n for n in item) and any("Ciudadanía Digital" in n for n in item)
    assert any("Solvencia con el Fisco" in n for n in cons) and any("FELCC" in n for n in cons) and any("Aportes al SIP" in n for n in cons)
    assert not any("DTH-04" in n for n in cons)
    from app.db import SessionLocal
    from app.models import DocRequisito
    from app.services import archivo as A
    with SessionLocal() as s:
        s.add(DocRequisito(nombre="Requisito base obsoleto", es_base=True))
        s.commit()
        A.sembrar(s)
        s.commit()
        assert s.query(DocRequisito).filter_by(nombre="Requisito base obsoleto").count() == 0      # sin registros: se retira


def test_interfaz_sin_cache_y_version(client):
    r = client.get("/")
    assert r.status_code == 200 and "no-cache" in r.headers.get("cache-control", "")
    assert "no-cache" in client.get("/static/app.js").headers.get("cache-control", "")
    from app import __version__
    assert client.get("/api/salud").json()["version"] == __version__


def test_index_con_version_en_los_recursos(client):
    from app import __version__
    t = client.get("/").text
    assert f"/static/app.js?v={__version__}" in t and f"/static/styles.css?v={__version__}" in t
