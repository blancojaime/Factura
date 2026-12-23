"""Importación del Reporte de Personal del SIGEP: vigencias por gestión, tipos de personal, planillas y biométrico.
Todos los datos son ficticios (gestiones 2031–2032)."""
import io
from datetime import datetime

import openpyxl
import pytest

from app.services import sigep as S

CAB = ["Modalidad de Contrat.", "Sub Mod", "Tipo de Mov. Personal", "No. Doc. Identif.", "Nombre Completo", "No. Doc. Designación",
       "Org.", "Unidad Org.", "Cargo", "Puesto", "Descripción Puesto /     Función (Contratos)", "Fecha de Incorporación",
       "Fecha de Baja", "Estado", "Fecha Aprobación", "Descripción Cargo", "Escala Salarial", "Item", "Grado",
       "Haber basico / Importe Mensual", "Fecha Real Ingreso", "OBJETO", "DESC. OBJETO", "MONTO EP", "MEMORANDUM"]


def d(s):
    return datetime.strptime(s, "%Y-%m-%d") if s else None


def fila(mod, tipo, ci, nombre, ini, fin, estado, haber, cargo="PROFESIONAL I", puesto="TÉCNICO DE PRUEBA", unidad="7", doc="DOC/1", aprob="2031-01-02", item="55"):
    r = [None] * len(CAB)
    for k, v in {"Modalidad de Contrat.": mod, "Tipo de Mov. Personal": tipo, "No. Doc. Identif.": ci, "Nombre Completo": nombre,
                 "No. Doc. Designación": doc, "Unidad Org.": unidad, "Descripción Puesto /     Función (Contratos)": puesto,
                 "Fecha de Incorporación": d(ini), "Fecha de Baja": d(fin), "Estado": estado, "Fecha Aprobación": d(aprob),
                 "Descripción Cargo": cargo, "Item": item, "Haber basico / Importe Mensual": haber,
                 "OBJETO": "1.1.7" if mod == "PER-PLA" else "2.5.2.20"}.items():
        r[CAB.index(k)] = v
    return r


FILAS = [
    # A: permanente (sin fecha de fin); modificación de haber desde 2032
    fila("PER-PLA", "Alta", "9100001", "ARCE LUNA CARLOS", "2031-01-01", None, "APROBADO", 6000, doc="MEMO/A1"),
    fila("PER-PLA", "Modificación", "9100001", "ARCE LUNA CARLOS", "2032-01-01", None, "APROBADO", 6500, doc="MEMO/A2", aprob="2031-12-20"),
    # B: eventual (con fecha de fin) y baja efectiva anticipada
    fila("PER-PLA", "Alta", "9100002", "BENITO SOTO ANA MARIA", "2031-02-01", "2031-12-31", "APROBADO", 3000, cargo="ADMINISTRATIVO II"),
    fila("PER-PLA", "Baja", "9100002", "BENITO SOTO ANA MARIA", None, "2031-06-30", "APROBADO", 3000, cargo="ADMINISTRATIVO II"),
    fila("PER-PLA", "Alta", "9100002", "BENITO SOTO ANA MARIA", "2031-08-01", "2031-08-31", "ANULADO", 9999, cargo="ADMINISTRATIVO II"),
    # C: consultor con contrato + adenda continua (se fusiona) y rescisión
    fila("CON-25220", "Registro Contrato", "9100003", "CRUZ DIAZ DIEGO", "2031-03-01", "2031-05-31", "AMPLIADO", 5000, cargo=None, doc="CL/1"),
    fila("CON-25220", "Adenda", "9100003", "CRUZ DIAZ DIEGO", "2031-06-01", "2031-08-31", "CONCLUIDO", 5000, cargo=None, doc="CL/1-AD"),
    fila("CON-25220", "Rescision Contrato", "9100003", "CRUZ DIAZ DIEGO", None, "2031-07-31", "CONCLUIDO", 5000, cargo=None),
    # D: consultor con complemento en el C.I.
    fila("CON-25220", "Registro Contrato", "9100004-1S", "DIAZ PAZ ELENA", "2032-01-05", "2032-04-30", "CONCLUIDO", 4500, cargo=None),
    # E: concejal con fecha de fin -> se trata como PERMANENTE por el cargo
    fila("PER-PLA", "Alta", "9100005", "ESPINOZA ROJAS LUIS", "2031-01-01", "2032-12-31", "APROBADO", 7000, cargo="CONCEJAL II"),
]


def _xlsx(filas=FILAS):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["ENTIDAD.: 0000 - ENTIDAD DE PRUEBA", None, None, "U.R.H.: 1 - URH"])
    ws.append(CAB)
    for f in filas:
        ws.append(f)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json()


def test_partir_ci_y_nombre():
    assert S.partir_ci("1234567-1S") == ("1234567", "1S")
    assert S.partir_ci(" 123456 ") == ("123456", "")
    assert S.partir_nombre("ACARAPI MEJILLONES DIEGO") == ("ACARAPI MEJILLONES", "DIEGO")
    assert S.partir_nombre("CRUZ DIAZ DIEGO ANDRES") == ("CRUZ DIAZ", "DIEGO ANDRES")


def test_construir_vigencias():
    r = S.construir(S.leer_filas("r.xlsx", _xlsx()))
    assert r["descartadas"] == {"ANULADO": 1}
    p = r["personas"]
    a = p[("9100001", "")]["tramos"]
    assert [(t["categoria"], t["inicio"].year, t["fin"], float(t["haber"])) for t in a] == [
        ("PERMANENTE", 2031, __import__("datetime").date(2031, 12, 31), 6000.0), ("PERMANENTE", 2032, None, 6500.0)]
    b = p[("9100002", "")]["tramos"]
    assert len(b) == 1 and b[0]["categoria"] == "EVENTUAL" and b[0]["baja"].isoformat() == "2031-06-30"
    c = p[("9100003", "")]["tramos"]
    assert len(c) == 1 and c[0]["fin"].isoformat() == "2031-08-31" and c[0]["baja"].isoformat() == "2031-07-31" and c[0]["adendas"] == 1
    assert c[0]["partida"] == "25220"
    assert p[("9100004", "1S")]["tramos"][0]["categoria"] == "CONSULTOR_LINEA"
    assert p[("9100005", "")]["tramos"][0]["categoria"] == "PERMANENTE"          # cargo electo aunque tenga fecha de fin
    g = r["por_gestion"]
    assert g[2031] == {"personal": 4, "permanente": 2, "eventual": 1, "consultor_linea": 1}
    assert g[2032]["personal"] == 3 and g[2032]["consultor_linea"] == 1


def test_archivo_invalido(client):
    r = client.post("/api/personal/sigep/analizar", files={"archivo": ("x.xlsx", b"no es excel")})
    assert r.status_code == 422
    wb = openpyxl.Workbook()
    wb.active.append(["a", "b"])
    out = io.BytesIO()
    wb.save(out)
    r = client.post("/api/personal/sigep/analizar", files={"archivo": ("x.xlsx", out.getvalue())})
    assert r.status_code == 422 and "SIGEP" in r.json()["detail"]
    r = client.post("/api/personal/sigep/analizar", files={"archivo": ("x.csv", b"a,b")})
    assert r.status_code == 422


def test_analizar_y_importar_por_gestion(client):
    f = {"archivo": ("sigep.xlsx", _xlsx())}
    a = _ok(client.post("/api/personal/sigep/analizar", files=f))
    assert a["personas"] == 5 and a["descartadas"] == {"ANULADO": 1}
    assert {g["gestion"] for g in a["gestiones"]} == {2031, 2032}
    # solo la gestión 2032: sin Benito (baja en 2031) ni Cruz
    r = _ok(client.post("/api/personal/sigep/importar", files={"archivo": ("sigep.xlsx", _xlsx())}, data={"gestiones": "2032"}))
    assert r["personas_creadas"] == 3
    # ahora todo; las 3 ya existentes se actualizan y no se duplican
    r = _ok(client.post("/api/personal/sigep/importar", files={"archivo": ("sigep.xlsx", _xlsx())}, data={"gestiones": ""}))
    assert r["personas_creadas"] == 2 and r["personas_actualizadas"] == 3
    r2 = _ok(client.post("/api/personal/sigep/importar", files={"archivo": ("sigep.xlsx", _xlsx())}, data={"gestiones": ""}))
    assert r2["personas_creadas"] == 0 and r2["contratos_creados"] == 0 and r2["contratos_actualizados"] > 0
    emps = {e["ci"]: e for e in _ok(client.get("/api/empleados?q=91000"))}
    assert set(emps) == {"9100001", "9100002", "9100003", "9100004", "9100005"}
    assert emps["9100004"]["complemento"] == "1S" and emps["9100004"]["codigo"] == "9100004"
    det = _ok(client.get(f"/api/empleados/{emps['9100001']['id']}"))
    assert [(c["fecha_inicio"], c["haber_basico"], c["origen"]) for c in det["contratos"]] == [
        ("2031-01-01", 6000.0, "SIGEP"), ("2032-01-01", 6500.0, "SIGEP")]
    assert det["contratos"][0]["nro_documento"] == "MEMO/A1" and det["contratos"][0]["item"] == "55"


def test_gestiones_y_filtro(client):
    gs = {g["gestion"]: g for g in _ok(client.get("/api/personal/gestiones"))}
    assert gs[2031]["personal"] >= 4 and gs[2032]["personal"] >= 3
    l31 = {e["ci"]: e for e in _ok(client.get("/api/empleados?q=91000&gestion=2031"))}
    assert set(l31) == {"9100001", "9100002", "9100003", "9100005"}
    assert l31["9100001"]["haber_basico"] == 6000.0 and l31["9100001"]["modalidad"] == "PERMANENTE"
    assert l31["9100002"]["modalidad"] == "EVENTUAL" and l31["9100003"]["modalidad"] == "CONSULTOR_LINEA"
    l32 = {e["ci"]: e for e in _ok(client.get("/api/empleados?q=91000&gestion=2032"))}
    assert set(l32) == {"9100001", "9100004", "9100005"} and l32["9100001"]["haber_basico"] == 6500.0
    x = client.get("/api/personal/gestiones/reporte?gestion=2031")
    assert x.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(x.content))
    assert "2031" in wb.sheetnames and "Resumen" in wb.sheetnames


def test_planilla_usa_contrato_vigente_del_mes(client):
    def liq(anio, mes):
        _ok(client.post(f"/api/periodos/{anio}/{mes}/procesar"))
        return {x["ci"]: x for x in _ok(client.get(f"/api/liquidacion/{anio}/{mes}")) if x["ci"].startswith("91000")}
    abril = liq(2031, 4)
    assert set(abril) == {"9100001", "9100002", "9100003", "9100005"}
    assert abril["9100002"]["modalidad"] == "EVENTUAL" and abril["9100003"]["modalidad"] == "CONSULTOR_LINEA"
    assert abril["9100001"]["modalidad"] == "PERMANENTE"
    sept = liq(2031, 9)                                  # B (baja 30/06) y C (rescisión 31/07) ya no están
    assert set(sept) == {"9100001", "9100005"}
    ene32 = liq(2032, 1)
    assert set(ene32) == {"9100001", "9100004-1S", "9100005"}
    assert float(ene32["9100001"]["haber_basico"]) == 6500.0 and ene32["9100004-1S"]["modalidad"] == "CONSULTOR_LINEA"


def test_conciliacion_con_biometrico(client):
    c = _ok(client.get("/api/biometrico/conciliacion/2031/4"))
    cods = {x["codigo"] for x in c["sin_marcas"]}
    assert {"9100001", "9100002", "9100005"} <= cods        # sin marcas en el reloj
    assert "9100003" not in cods                            # consultor en línea: no marca
    assert c["con_contrato"] >= 4 and isinstance(c["ids_sin_personal"], list)


def test_importacion_no_pisa_contrato_manual(client):
    emp = _ok(client.get("/api/empleados?q=9100005"))[0]
    det = _ok(client.get(f"/api/empleados/{emp['id']}"))
    assert det["contratos"][0]["origen"] == "SIGEP"
    # un contrato cargado a mano con la misma vigencia no se sobrescribe al reimportar
    from app.db import SessionLocal
    from app.models import Contrato
    with SessionLocal() as db:
        c = db.get(Contrato, det["contratos"][0]["id"])
        c.origen, c.haber_basico = "MANUAL", 7777
        db.commit()
    r = _ok(client.post("/api/personal/sigep/importar", files={"archivo": ("sigep.xlsx", _xlsx())}, data={"gestiones": ""}))
    assert r["contratos_omitidos"] == 1
    assert _ok(client.get(f"/api/empleados/{emp['id']}"))["contratos"][0]["haber_basico"] == 7777.0


def test_renombrar_unidad(client):
    us = _ok(client.get("/api/unidades"))
    sig = next(u for u in us if u["codigo"] == "7")
    assert sig["nombre"] == "Unidad SIGEP 7"
    r = _ok(client.put(f"/api/unidades/{sig['id']}", json={"nombre": "Dirección de Pruebas"}))
    assert r["nombre"] == "Dirección de Pruebas" and r["codigo"] == "7"
    # al reimportar, la unidad renombrada se reutiliza (se busca por código SIGEP): no aparece «Unidad SIGEP 7» otra vez
    _ok(client.post("/api/personal/sigep/importar", files={"archivo": ("sigep.xlsx", _xlsx())}, data={"gestiones": ""}))
    assert not any(u["nombre"] == "Unidad SIGEP 7" for u in _ok(client.get("/api/unidades")))
    assert client.put(f"/api/unidades/{sig['id']}", json={"nombre": " "}).status_code == 422
    assert client.put("/api/unidades/999999", json={"nombre": "x"}).status_code == 404
