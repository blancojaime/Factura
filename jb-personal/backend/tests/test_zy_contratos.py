"""Módulo de administración de personal a contrato: fechas calculadas, codificación automática, adendas, modelos .docx y efecto en planillas."""
import io
import shutil
import subprocess
from datetime import date

import docx
import pytest

from app.services import contratos as S

G = 2027


def _ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json()


# ======================================================================== fechas y letras (puras)
@pytest.mark.parametrize("ini,v,u,fin", [
    ("2027-01-01", 12, "MESES", "2027-12-31"), ("2027-03-15", 3, "MESES", "2027-06-14"), ("2027-02-01", 1, "MESES", "2027-02-28"),
    ("2028-02-01", 1, "MESES", "2028-02-29"), ("2027-07-01", 6, "MESES", "2027-12-31"), ("2027-01-31", 1, "MESES", "2027-02-27"),
    ("2027-01-01", 30, "DIAS", "2027-01-30"), ("2027-12-20", 1, "DIAS", "2027-12-20"), ("2027-11-16", 2, "MESES", "2028-01-15")])
def test_calcular_fin(ini, v, u, fin):
    assert S.calcular_fin(date.fromisoformat(ini), v, u).isoformat() == fin


def test_calcular_fin_invalido():
    from app.services.proceso import ReglaNegocio
    for args in ((date(2027, 1, 1), 0, "MESES"), (date(2027, 1, 1), 3, "AÑOS")):
        with pytest.raises(ReglaNegocio):
            S.calcular_fin(*args)


def test_plazo_desde_fin_es_inverso():
    assert S.plazo_desde_fin(date(2027, 3, 15), date(2027, 6, 14)) == (3, "MESES")
    assert S.plazo_desde_fin(date(2027, 1, 1), date(2027, 12, 31)) == (12, "MESES")
    assert S.plazo_desde_fin(date(2027, 3, 15), date(2027, 4, 20)) == (37, "DIAS")


@pytest.mark.parametrize("n,txt", [(6350, "SEIS MIL TRESCIENTOS CINCUENTA 00/100 BOLIVIANOS"), (1000, "MIL 00/100 BOLIVIANOS"), (21000.5, "VEINTIÚN MIL 50/100 BOLIVIANOS"),
                                   (1_021_001, "UN MILLÓN VEINTIÚN MIL UN 00/100 BOLIVIANOS"), (100, "CIEN 00/100 BOLIVIANOS"), (101, "CIENTO UN 00/100 BOLIVIANOS"),
                                   (31, "TREINTA Y UN 00/100 BOLIVIANOS"), (4500, "CUATRO MIL QUINIENTOS 00/100 BOLIVIANOS"), (12345.67, "DOCE MIL TRESCIENTOS CUARENTA Y CINCO 67/100 BOLIVIANOS")])
def test_monto_literal(n, txt):
    assert S.monto_literal(n) == txt


def test_plazo_texto():
    assert S.plazo_texto(6, "MESES") == "seis (6) meses" and S.plazo_texto(1, "MESES") == "un (1) mes" and S.plazo_texto(21, "DIAS") == "veintiún (21) días"


# ======================================================================== flujo con la API
def principal(client, ci, nombres, modalidad="EVENTUAL", inicio="2027-03-15", plazo=3, monto=3500, **extra):
    body = {"tipo": "PRINCIPAL", "empleado_nuevo": {"ci": ci, "nombres": nombres, "apellidos": "Contrato Prueba", "cargo": "Auxiliar", "domicilio": "Calle Falsa 123", "profesion": "Contador",
                                                  "estado_civil": "Soltero(a)", "expedido": "LP"},
            "modalidad": modalidad, "cargo": "Técnico de pruebas", "unidad": "Unidad de Pruebas", "monto": monto, "fecha_inicio": inicio, "fecha_suscripcion": inicio, "plazo_valor": plazo, "plazo_unidad": "MESES",
            "objeto": "Apoyar las actividades de la unidad conforme a su manual de funciones."}
    body.update(extra)
    return _ok(client.post("/api/contratos-doc", json=body))


def test_calcular_fin_api(client):
    r = _ok(client.post("/api/contratos-doc/calcular-fin", json={"fecha_inicio": "2027-03-15", "plazo_valor": 3, "plazo_unidad": "MESES"}))
    assert r["fecha_fin"] == "2027-06-14" and r["plazo_texto"] == "tres (3) meses" and r["excede_gestion"] is False and r["dias"] == 92
    r = _ok(client.post("/api/contratos-doc/calcular-fin", json={"fecha_inicio": "2027-10-01", "fecha_fin": "2028-03-31"}))
    assert (r["plazo_valor"], r["plazo_unidad"], r["excede_gestion"]) == (6, "MESES", True)
    assert client.post("/api/contratos-doc/calcular-fin", json={"fecha_inicio": "2027-10-01"}).status_code == 422


def test_principal_borrador_codigo_emision_y_planilla(client):
    c = principal(client, "5200001", "Ana")
    assert c["estado"] == "BORRADOR" and c["codigo"] is None and c["fecha_fin"] == "2027-06-14" and c["plazo_texto"] == "tres (3) meses"
    assert c["codigo_previsto"] == "CT-EV-001/2027" and c["monto_literal"].startswith("TRES MIL QUINIENTOS")
    assert any("Anular" not in a for a in c["advertencias"]) or c["advertencias"] == []
    e = _ok(client.post(f"/api/contratos-doc/{c['id']}/emitir"))
    assert e["estado"] == "EMITIDO" and e["codigo"] == "CT-EV-001/2027"
    emp = _ok(client.get(f"/api/empleados/{e['empleado_id']}"))
    ct = emp["contratos"][0]
    assert (ct["modalidad"], ct["haber_basico"], ct["fecha_inicio"], ct["fecha_fin"], ct["nro_documento"], ct["partida"]) == ("EVENTUAL", 3500.0, "2027-03-15", "2027-06-14", "CT-EV-001/2027", "12100")
    assert emp["cargo"] == "Técnico de pruebas" and emp["unidad"] == "Unidad de Pruebas" and emp["domicilio"] == "Calle Falsa 123"
    # marzo/2027: ingresa el 15 => 16 días comerciales; ganado = 3500/30*16
    L = {x["ci"]: x for x in _ok(client.get("/api/liquidacion/2027/3"))}
    x = L["5200001"]
    assert x["dias_trabajados"] == 16 and abs(x["total_ganado"] - 1866.67) < 0.005 and x["haber_basico"] == 3500.0


def test_series_por_modalidad_y_gestion(client):
    cil = principal(client, "5200002", "Beto", "CONSULTOR_LINEA", "2027-04-01", 6, 7000)
    assert cil["codigo_previsto"] == "CT-CIL-001/2027" and cil["partida"] == "25200" and cil["fecha_fin"] == "2027-09-30"
    assert _ok(client.post(f"/api/contratos-doc/{cil['id']}/emitir"))["codigo"] == "CT-CIL-001/2027"
    ev2 = principal(client, "5200003", "Carla", inicio="2027-01-01", plazo=12)
    assert ev2["fecha_fin"] == "2027-12-31" and ev2["advertencias"] == []
    assert _ok(client.post(f"/api/contratos-doc/{ev2['id']}/emitir"))["codigo"] == "CT-EV-002/2027"
    ct = _ok(client.get(f"/api/empleados/{cil['empleado_id']}"))["contratos"][0]
    assert ct["modalidad"] == "CONSULTOR_LINEA" and ct["aplica_aporte"] is False
    # otra gestión: la serie empieza en 001
    otro = principal(client, "5200004", "Dina", inicio="2028-01-01", plazo=6)
    assert otro["codigo_previsto"] == "CT-EV-001/2028"
    series = {(s["serie"], s["gestion"]): s["ultimo"] for s in _ok(client.get("/api/cites"))}
    assert series[("CONTRATO_EV", 2027)] == 2 and series[("CONTRATO_CIL", 2027)] == 1


def test_exceso_de_gestion_es_advertencia(client):
    c = principal(client, "5200005", "Elsa", inicio="2027-10-01", plazo=6)
    assert c["fecha_fin"] == "2028-03-31" and any("gestión fiscal" in a for a in c["advertencias"])


def test_validaciones(client):
    base = {"tipo": "PRINCIPAL", "empleado_nuevo": {"ci": "5200010", "nombres": "X", "apellidos": "Y"}, "modalidad": "EVENTUAL", "cargo": "Cargo de prueba", "monto": 3000,
            "fecha_inicio": "2027-03-01", "plazo_valor": 3, "plazo_unidad": "MESES"}
    assert client.post("/api/contratos-doc", json={**base, "modalidad": "PERMANENTE"}).status_code == 422             # permanentes: memorándum, no contrato
    assert client.post("/api/contratos-doc", json={**base, "monto": 0}).status_code == 422
    assert client.post("/api/contratos-doc", json={**base, "plazo_valor": 0}).status_code == 422
    assert client.post("/api/contratos-doc", json={**base, "cargo": "x"}).status_code == 422
    assert client.post("/api/contratos-doc", json={**{k: v for k, v in base.items() if k != "empleado_nuevo"}}).status_code == 422
    assert client.post("/api/contratos-doc", json={**base, "empleado_nuevo": {"ci": "5200001", "nombres": "Dup", "apellidos": "Licado"}}).status_code == 422     # C.I. ya existe
    assert client.post("/api/contratos-doc", json={**base, "empleado_nuevo": {"ci": "=cmd|x", "nombres": "A", "apellidos": "B"}}).status_code == 422
    assert client.post("/api/contratos-doc", json={**base, "empleado_nuevo": {"ci": "5200010", "nombres": "X", "apellidos": "Y"}, "objeto": ""}).status_code == 200
    sin_objeto = [c for c in _ok(client.get("/api/contratos-doc?q=5200010"))][0]
    r = client.post(f"/api/contratos-doc/{sin_objeto['id']}/emitir")
    assert r.status_code == 422 and "objeto" in r.text


def test_editar_borrador_recalcula_y_emitido_es_inalterable(client):
    c = [x for x in _ok(client.get("/api/contratos-doc?q=5200010"))][0]
    e = _ok(client.put(f"/api/contratos-doc/{c['id']}", json={"tipo": "PRINCIPAL", "empleado_id": c["empleado_id"], "modalidad": "EVENTUAL", "cargo": "Cargo de prueba", "monto": 3000,
                                                               "fecha_inicio": "2027-03-10", "plazo_valor": 45, "plazo_unidad": "DIAS", "objeto": "Objeto de prueba completo."}))
    assert e["fecha_fin"] == "2027-04-23" and e["plazo_texto"] == "cuarenta y cinco (45) días"
    ya = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO")) if x["tipo"] == "PRINCIPAL"][0]
    assert client.put(f"/api/contratos-doc/{ya['id']}", json={"tipo": "PRINCIPAL", "empleado_id": ya["empleado_id"], "modalidad": "EVENTUAL", "cargo": "Nuevo cargo", "monto": 1, "fecha_inicio": "2027-03-10", "plazo_valor": 1}).status_code == 422
    assert client.delete(f"/api/contratos-doc/{ya['id']}").status_code == 409
    assert client.delete(f"/api/contratos-doc/{c['id']}").status_code == 200


def test_adendas_encadenadas_codigo_y_efecto_en_planilla(client):
    p = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO&tipo=PRINCIPAL&q=5200001"))][0]
    assert p["codigo"] == "CT-EV-001/2027"
    a1 = _ok(client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": p["id"], "plazo_valor": 3, "plazo_unidad": "MESES", "objeto": "Ampliación de plazo del contrato por necesidad institucional."}))
    assert (a1["fecha_inicio"], a1["fecha_fin"], a1["fecha_fin_anterior"], a1["codigo_previsto"]) == ("2027-06-15", "2027-09-14", "2027-06-14", "CT-EV-001/2027-AD01")
    assert a1["monto"] == p["monto"] and a1["advertencias"] == []                 # adenda por tiempo: hereda monto y es consecutiva
    e1 = _ok(client.post(f"/api/contratos-doc/{a1['id']}/emitir"))
    assert e1["codigo"] == "CT-EV-001/2027-AD01" and e1["nro_adenda"] == 1
    ct = _ok(client.get(f"/api/empleados/{p['empleado_id']}"))["contratos"][0]
    assert ct["fecha_fin"] == "2027-09-14"                                          # la planilla ve el contrato ampliado
    a2 = _ok(client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": p["id"], "plazo_valor": 2, "plazo_unidad": "MESES", "objeto": "Segunda ampliación de plazo."}))
    assert (a2["fecha_inicio"], a2["fecha_fin"], a2["fecha_fin_anterior"]) == ("2027-09-15", "2027-11-14", "2027-09-14")
    assert _ok(client.post(f"/api/contratos-doc/{a2['id']}/emitir"))["codigo"] == "CT-EV-001/2027-AD02"
    det = _ok(client.get(f"/api/contratos-doc/{p['id']}"))
    assert det["fin_vigente"] == "2027-11-14" and [a["codigo"] for a in det["adendas"]] == ["CT-EV-001/2027-AD01", "CT-EV-001/2027-AD02"]
    assert _ok(client.get(f"/api/empleados/{p['empleado_id']}"))["contratos"][0]["fecha_fin"] == "2027-11-14"
    # la planilla de octubre/2027 (dentro de la 2.ª adenda) incluye al servidor; antes habría quedado fuera del contrato
    L = {x["ci"]: x for x in _ok(client.get("/api/liquidacion/2027/10"))}
    assert "5200001" in L and L["5200001"]["dias_trabajados"] == 30


def test_adenda_no_consecutiva_advierte_y_adenda_de_borrador_se_rechaza(client):
    p = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO&tipo=PRINCIPAL&q=5200002"))][0]
    a = _ok(client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": p["id"], "fecha_inicio": "2027-10-15", "plazo_valor": 2, "objeto": "Ampliación con vacío de fechas."}))
    assert any("no es consecutiva" in x for x in a["advertencias"])
    assert client.delete(f"/api/contratos-doc/{a['id']}").status_code == 200
    borrador = principal(client, "5200011", "Fabio")
    assert client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": borrador["id"], "plazo_valor": 1}).status_code == 422
    assert client.delete(f"/api/contratos-doc/{borrador['id']}").status_code == 200


def test_anulacion_en_orden_y_codigo_no_se_reutiliza(client):
    p = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO&tipo=PRINCIPAL&q=5200001"))][0]
    r = client.post(f"/api/contratos-doc/{p['id']}/anular", json={"motivo": "Intento de anular con adendas vigentes"})
    assert r.status_code == 422 and "adendas" in r.text
    ads = {a["nro_adenda"]: a for a in _ok(client.get(f"/api/contratos-doc/{p['id']}"))["adendas"]}
    assert client.post(f"/api/contratos-doc/{ads[1]['id']}/anular", json={"motivo": "Anulación fuera de orden de prueba"}).status_code == 422     # AD02 es posterior
    assert client.post(f"/api/contratos-doc/{ads[2]['id']}/anular", json={"motivo": "corto"}).status_code == 422
    _ok(client.post(f"/api/contratos-doc/{ads[2]['id']}/anular", json={"motivo": "Se emitió con plazo equivocado; se reemite"}))
    assert _ok(client.get(f"/api/empleados/{p['empleado_id']}"))["contratos"][0]["fecha_fin"] == "2027-09-14"       # vuelve al fin de AD01
    nueva = _ok(client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": p["id"], "plazo_valor": 3, "objeto": "Nueva segunda ampliación de plazo."}))
    assert nueva["fecha_inicio"] == "2027-09-15" and nueva["codigo_previsto"] == "CT-EV-001/2027-AD03"                # AD02 anulada: su número no se reutiliza
    assert _ok(client.post(f"/api/contratos-doc/{nueva['id']}/emitir"))["codigo"] == "CT-EV-001/2027-AD03"


def test_anular_principal_sin_planillas_revierte_el_contrato_de_planilla(client):
    c = principal(client, "5200012", "Gino", inicio="2027-05-03", plazo=2)
    e = _ok(client.post(f"/api/contratos-doc/{c['id']}/emitir"))
    assert len(_ok(client.get(f"/api/empleados/{e['empleado_id']}"))["contratos"]) == 1
    _ok(client.post(f"/api/contratos-doc/{e['id']}/anular", json={"motivo": "Contrato suscrito por error de persona"}))
    assert _ok(client.get(f"/api/empleados/{e['empleado_id']}"))["contratos"] == []


# ======================================================================== modelos .docx y elaboración del documento
def _texto(data: bytes) -> str:
    d = docx.Document(io.BytesIO(data))
    return "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells) + "\n" + "\n".join(p.text for s in d.sections for p in s.footer.paragraphs)


def test_modelos_base_sembrados(client):
    ms = _ok(client.get("/api/contrato-modelos"))
    assert len(ms) >= 6 and {m["tipo"] for m in ms} == {"PRINCIPAL", "ADENDA"} and all(m["es_base"] for m in ms[:6])
    assert sorted(m["adenda_nro"] for m in ms if m["tipo"] == "ADENDA")[:4] == [1, 1, 2, 2]
    assert {m["modalidad"] for m in ms if "de la entidad" in m["nombre"]} == {"CONSULTOR_LINEA"}
    vs = {v["nombre"] for v in _ok(client.get("/api/contratos-doc/variables"))}
    assert {"CODIGO", "NOMBRE_COMPLETO", "FECHA_FIN", "MONTO_LITERAL", "ADENDAS_ANTERIORES"} <= vs


def test_variables_documentadas_coinciden_con_las_que_genera_el_sistema(client):
    from app.db import SessionLocal
    from app.models import ContratoDoc
    from app.routers.contratos import VARIABLES
    with SessionLocal() as s:
        p = s.query(ContratoDoc).filter_by(codigo="CT-EV-001/2027").one()
        a = s.query(ContratoDoc).filter_by(codigo="CT-EV-001/2027-AD01").one()
        assert set(S.variables(s, p)) == set(VARIABLES) == set(S.variables(s, a))
        base = {m.nombre: m for m in s.query(__import__("app.models", fromlist=["ContratoModelo"]).ContratoModelo).filter_by(es_base=True)}
        for m in base.values():
            assert set(S.marcadores(m.archivo)) <= set(VARIABLES), m.nombre             # los modelos base solo usan variables reconocidas


def test_docx_contrato_principal_completo(client):
    p = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO&tipo=PRINCIPAL&q=5200001"))][0]
    r = client.get(f"/api/contratos-doc/{p['id']}/docx")
    assert r.status_code == 200 and "CT-EV-001-2027" in r.headers["content-disposition"]
    t = _texto(r.content)
    for esperado in ("CONTRATO ADMINISTRATIVO DE PERSONAL EVENTUAL", "N° CT-EV-001/2027", "ANA CONTRATO PRUEBA", "5200001 LP", "Calle Falsa 123", "Contador", "Técnico de pruebas",
                     "Unidad de Pruebas", "TRES MIL QUINIENTOS 00/100 BOLIVIANOS", "Bs 3.500,00", "tres (3) meses", "15 de marzo de 2027", "14 de junio de 2027", "haber mensual", "12100",
                     "MODELO BASE DE EJEMPLO"):
        assert esperado in t, esperado
    assert "{{" not in t and "[COMPLETAR: DOMICILIO" not in t


def test_docx_consultor_usa_honorario_y_base_legal_propia(client):
    c = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO&tipo=PRINCIPAL&q=5200002"))][0]
    t = _texto(client.get(f"/api/contratos-doc/{c['id']}/docx").content)
    assert "CONTRATO ADMINISTRATIVO PARA LA PRESTACIÓN DE SERVICIOS DE CONSULTORÍA INDIVIDUAL DE LÍNEA “TÉCNICO DE PRUEBAS”" in t
    assert "VIGÉSIMA CUARTA.- (CONSENTIMIENTO)" in t and "Decreto Supremo N° 0181" in t and "honorarios profesionales" in t and "Vo.Bo. ASESORÍA JURÍDICA" in t
    assert "[COMPLETAR: CODIGO_PROCESO" in t and "{{" not in t        # los datos del proceso no cargados se marcan para completar


def test_docx_adenda_cita_contrato_y_adendas_anteriores(client):
    p = [x for x in _ok(client.get("/api/contratos-doc?estado=EMITIDO&tipo=PRINCIPAL&q=5200001"))][0]
    ads = {a["nro_adenda"]: a for a in _ok(client.get(f"/api/contratos-doc/{p['id']}"))["adendas"] if a["estado"] == "EMITIDO"}
    t1 = _texto(client.get(f"/api/contratos-doc/{ads[1]['id']}/docx").content)
    assert "ADENDA N° 1 AL CONTRATO ADMINISTRATIVO DE PERSONAL EVENTUAL" in t1 and "CT-EV-001/2027-AD01" in t1 and "adenda primera" in t1
    assert "14 de junio de 2027" in t1 and "15 de junio de 2027" in t1 and "14 de septiembre de 2027" in t1 and "{{" not in t1
    nuevo = [a for a in _ok(client.get(f"/api/contratos-doc/{p['id']}"))["adendas"] if a["nro_adenda"] == 3][0]
    t3 = _texto(client.get(f"/api/contratos-doc/{nuevo['id']}/docx").content)
    assert "adenda tercera" in t3 and "Adenda N° 1 (CT-EV-001/2027-AD01)" in t3 and "Adenda N° 2" not in t3.replace("ADENDA N° 2", "")        # cita la AD01; la AD02 está anulada


def test_borrador_con_datos_faltantes_marca_completar(client):
    c = _ok(client.post("/api/contratos-doc", json={"tipo": "PRINCIPAL", "empleado_nuevo": {"ci": "5200013", "nombres": "Hugo", "apellidos": "Sin Datos"}, "modalidad": "EVENTUAL",
                                                    "cargo": "Auxiliar de pruebas", "monto": 3000, "fecha_inicio": "2027-07-01", "fecha_suscripcion": "2027-07-01", "plazo_valor": 2, "objeto": "Objeto de prueba suficiente."}))
    t = _texto(client.get(f"/api/contratos-doc/{c['id']}/docx").content)
    assert "[COMPLETAR: DOMICILIO]" in t and "[COMPLETAR: PROFESION]" in t and "[COMPLETAR: ESTADO_CIVIL]" in t and "CT-EV-004/2027" in t      # código previsto en el borrador
    e = _ok(client.post(f"/api/contratos-doc/{c['id']}/emitir"))
    assert any("Faltan datos del servidor" in a for a in e["advertencias"])


def _docx_con_marcadores_partidos() -> bytes:
    d = docx.Document()
    p = d.add_paragraph()
    r1 = p.add_run("Contrato para: {{NOMBRE_")
    r1.bold = True
    p.add_run("COMPLETO}} con código {{ CODIGO }} y {{VARIABLE_RARA}}.")
    d.add_table(rows=1, cols=1).rows[0].cells[0].paragraphs[0].add_run("Plazo: {{PLAZO_TEXTO}} hasta {{FECHA_FIN_CORTA}}")
    d.sections[0].footer.paragraphs[0].add_run("Pie {{ENTIDAD}}")
    b = io.BytesIO(); d.save(b)
    return b.getvalue()


def test_verificar_subir_y_usar_un_modelo_propio(client):
    data = _docx_con_marcadores_partidos()
    v = _ok(client.post("/api/contrato-modelos/verificar", files={"archivo": ("m.docx", data)}))
    assert v["desconocidos"] == ["VARIABLE_RARA"] and "NOMBRE_COMPLETO" in v["reconocidos"] and v["total"] == 6          # detecta marcadores partidos en varios 'runs'
    m = _ok(client.post("/api/contrato-modelos", data={"nombre": "Modelo propio de la institución", "tipo": "PRINCIPAL", "modalidad": "EVENTUAL", "descripcion": "Aprobado por la jurídica"},
                        files={"archivo": ("propio.docx", data)}))
    assert m["version"] == 1 and m["es_base"] is False and m["desconocidos"] == ["VARIABLE_RARA"]
    # elegirlo explícitamente
    c = principal(client, "5200014", "Ines", modelo_id=m["id"])
    assert c["modelo_nombre"] == "Modelo propio de la institución" and c["modelo_version"] == 1
    t = _texto(client.get(f"/api/contratos-doc/{c['id']}/docx").content)
    assert "Contrato para: INES CONTRATO PRUEBA con código CT-EV-005/2027 y [COMPLETAR: VARIABLE_RARA]." in t and "Plazo: tres (3) meses hasta 31/05/2027" not in t
    assert "Plazo: tres (3) meses hasta 14/06/2027" in t and "Pie " in t
    d = docx.Document(io.BytesIO(client.get(f"/api/contratos-doc/{c['id']}/docx").content))
    assert d.paragraphs[0].runs[0].bold is True                                         # se conserva el formato del primer fragmento
    # sin elegir: se prefiere el modelo propio de esa modalidad sobre el base
    c2 = principal(client, "5200015", "Jose")
    assert c2["modelo_nombre"] == "Modelo propio de la institución"
    # no se puede borrar un modelo ya usado; sí desactivarlo
    assert client.delete(f"/api/contrato-modelos/{m['id']}").status_code == 409
    _ok(client.put(f"/api/contrato-modelos/{m['id']}", json={"nombre": m["nombre"], "modalidad": "EVENTUAL", "adenda_nro": 0, "descripcion": "x", "activo": False}))
    assert principal(client, "5200016", "Kira")["modelo_nombre"].endswith("(modelo base)")
    # nueva versión del archivo
    r = _ok(client.post(f"/api/contrato-modelos/{m['id']}/reemplazar", files={"archivo": ("v2.docx", data)}))
    assert r["version"] == 2 and client.get(f"/api/contrato-modelos/{m['id']}/descargar").content == data


def test_modelos_rechazan_archivos_invalidos(client):
    for nombre, contenido in (("a.docx", b"no es zip"), ("b.docx", b"PK\x03\x04basura"), ("c.docx", b"")):
        assert client.post("/api/contrato-modelos/verificar", files={"archivo": (nombre, contenido)}).status_code == 422
    assert client.post("/api/contrato-modelos", data={"nombre": "x", "tipo": "PRINCIPAL"}, files={"archivo": ("a.docx", _docx_con_marcadores_partidos())}).status_code == 422
    assert client.post("/api/contrato-modelos", data={"nombre": "Contrato principal (modelo base)", "tipo": "PRINCIPAL"}, files={"archivo": ("a.docx", _docx_con_marcadores_partidos())}).status_code == 409


# ======================================================================== reportes, alertas y permisos
def test_reporte_resumen_pdf(client):
    r = client.get("/api/contratos-doc/reporte-resumen.pdf?gestion=2027")
    assert r.status_code == 200 and r.content[:4] == b"%PDF" and "Resumen_Contratos_y_Adendas_2027" in r.headers["content-disposition"]
    if shutil.which("pdftotext"):
        import tempfile, os
        f = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False); f.write(r.content); f.close()
        txt = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
        os.unlink(f.name)
        for esperado in ("RESUMEN DE CONTRATOS Y ADENDAS ELABORADOS", "CT-EV-001/2027", "CT-EV-001/2027-AD01", "CT-CIL-001/2027", "Modelos utilizados", "Revisado por", "Unidad Jurídica",
                        "Observaciones para la revisión", "Modelo propio de la institución"):
            assert esperado in txt, esperado
        assert "CT-EV-001/2027-AD02" in txt                                          # las anuladas también se listan (como Anulado)
    assert client.get("/api/contratos-doc/reporte-resumen.pdf?modalidad=CONSULTOR_LINEA&estado=EMITIDO").content[:4] == b"%PDF"
    assert client.get("/api/contratos-doc/reporte-resumen.pdf?gestion=1999").content[:4] == b"%PDF"                     # sin datos: no falla


def test_vencimientos_y_alertas(client):
    from app.db import SessionLocal
    with SessionLocal() as s:
        v = {x["codigo"]: x for x in S.vencimientos(s, date(2027, 12, 1))}
        assert v["CT-EV-001/2027"]["fin"] == "2027-12-14" and v["CT-EV-001/2027"]["estado"] == "POR_VENCER"   # AD03 vigente hasta 14/12 (AD02 anulada)
        assert v["CT-EV-002/2027"]["estado"] == "POR_VENCER" and v["CT-EV-002/2027"]["dias"] == 30                    # 31/12
        assert S.vencimientos(s, date(2027, 5, 1)) and next(x for x in S.vencimientos(s, date(2027, 5, 1)) if x["codigo"] == "CT-EV-002/2027")["estado"] == "VIGENTE"
    assert isinstance(_ok(client.get("/api/contratos-doc/vencimientos")), list)


def test_configuracion_de_codigos(client):
    _ok(client.put("/api/contrato-config", json={"prefijo_principal": "CONT", "prefijo_adenda": "ADD", "dias_alerta": 45, "bloquear_exceso_gestion": True}))
    c = principal(client, "5200020", "Luis", inicio="2027-09-01", plazo=3)
    assert c["codigo_previsto"].startswith("CONT-EV-")
    x = principal(client, "5200021", "Mia", inicio="2027-11-01", plazo=3)                 # termina en 2028
    r = client.post(f"/api/contratos-doc/{x['id']}/emitir")
    assert r.status_code == 422 and "gestión fiscal" in r.text
    _ok(client.put("/api/contrato-config", json={"prefijo_principal": "CT", "prefijo_adenda": "AD", "dias_alerta": 30, "bloquear_exceso_gestion": False}))
    assert client.put("/api/contrato-config", json={"prefijo_principal": "C T/", "prefijo_adenda": "AD", "dias_alerta": 30}).status_code == 422


def test_roles_y_trazabilidad(client):
    _ok(client.post("/api/usuarios", json={"username": "lector9", "password": "Lector#2026", "rol": "CONSULTA"}))
    tok = _ok(client.post("/api/auth/login", json={"username": "lector9", "password": "Lector#2026"}))["token"]
    h = {"Authorization": f"Bearer {tok}"}
    assert client.get("/api/contratos-doc", headers=h).status_code == 200 and client.get("/api/contrato-modelos", headers=h).status_code == 200
    assert client.post("/api/contratos-doc/1/emitir", headers=h).status_code == 403
    assert client.post("/api/contrato-modelos", data={"nombre": "Modelo no autorizado", "tipo": "PRINCIPAL"}, files={"archivo": ("a.docx", _docx_con_marcadores_partidos())}, headers=h).status_code == 403
    acciones = {a["accion"] for a in _ok(client.get("/api/auditoria?limite=2000"))}
    assert {"CREAR_CONTRATO_DOC", "EMITIR_CONTRATO_DOC", "ANULAR_CONTRATO_DOC", "SUBIR_MODELO_CONTRATO", "NUEVA_VERSION_MODELO"} <= acciones


def test_dias_comerciales_y_monto_total_proporcional():
    from app.services import contratos as S
    from datetime import date
    assert S.dias_comerciales(date(2025, 4, 3), date(2025, 7, 26)) == 114
    assert round(13077 / 30 * 114, 2) == 49692.60
    assert S.dias_comerciales(date(2027, 1, 1), date(2027, 1, 31)) == 30


def test_campos_del_proceso_endpoint(client):
    cs = _ok(client.get("/api/contratos-doc/campos"))
    claves = {c["clave"] for c in cs}
    assert {"CODIGO_PROCESO", "CITE_INVITACION", "INFORME_LEGAL", "RESPALDO_PRESUPUESTARIO"} <= claves
    assert {c["ambito"] for c in cs} <= {"PRINCIPAL", "ADENDA", "AMBOS"}


def test_config_campos_de_entidad_roundtrip(client):
    cfg = _ok(client.get("/api/contrato-config"))
    cfg.update({"entidad_nit": "1000000000", "rep_nombre": "Autoridad de Prueba", "rep_cargo": "Máxima Autoridad Ejecutiva", "rep_facultad": "facultado por Resolución X", "rpa_designacion": "el RPA designado"})
    _ok(client.put("/api/contrato-config", json=cfg))
    g = _ok(client.get("/api/contrato-config"))
    assert g["entidad_nit"] == "1000000000" and g["rep_nombre"] == "Autoridad de Prueba" and g["rpa_designacion"] == "el RPA designado"


def test_cil_maximo_dos_modificaciones_y_datos_del_proceso(client):
    base = {"tipo": "PRINCIPAL", "empleado_nuevo": {"ci": "5200031", "nombres": "Cleo", "apellidos": "Maxima Prueba"}, "modalidad": "CONSULTOR_LINEA", "cargo": "Consultor de pruebas",
            "monto": 6000, "fecha_inicio": "2028-02-01", "fecha_suscripcion": "2028-02-01", "plazo_valor": 3, "objeto": "Objeto de prueba suficiente.",
            "datos": {"codigo_proceso": "PROC/MENOR/CIL/001/2028", "cite_invitacion": "CITE-INV-77", "documentos_integrantes": "Uno\nDos"}}
    c = _ok(client.post("/api/contratos-doc", json=base))
    _ok(client.post(f"/api/contratos-doc/{c['id']}/emitir"))
    t = _texto(client.get(f"/api/contratos-doc/{c['id']}/docx").content)
    assert "PROC/MENOR/CIL/001/2028" in t and "CITE-INV-77" in t and "Uno" in t and "Dos" in t
    ids = []
    for i in (1, 2):
        a = _ok(client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": c["id"], "plazo_valor": 1, "objeto": "Ampliación de plazo de prueba.", "datos": {"informe_legal": f"IL-{i}"}}))
        _ok(client.post(f"/api/contratos-doc/{a['id']}/emitir"))
        ids.append(a["id"])
    r = client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": c["id"], "plazo_valor": 1})
    assert r.status_code == 422 and "2" in r.text
    t2 = _texto(client.get(f"/api/contratos-doc/{ids[1]}/docx").content)
    assert "CONTRATO MODIFICATORIO N°02" in t2 and "IL-2" in t2 and "plazo ampliado" in t2
    _ok(client.post(f"/api/contratos-doc/{ids[1]}/anular", json={"motivo": "prueba de anulación"}))
    _ok(client.post("/api/contratos-doc", json={"tipo": "ADENDA", "principal_id": c["id"], "plazo_valor": 1}))     # la anulada no cuenta
