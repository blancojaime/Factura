import shutil
import subprocess
from decimal import Decimal as Dd
from pathlib import Path

import openpyxl
import pytest
from docx import Document

from anpe import seguridad as S
from anpe.db.securedb import ClaveIncorrecta, SecureDB
from anpe.rules import catalogo as C
from anpe.rules import engine as E
from anpe.servicios import Servicio, ValidacionError
from tests.pdf_fixtures import make_dbc, make_propuesta

CLAVE = "clave-bd-segura-1"


@pytest.fixture()
def entorno(tmp_path):
    db = SecureDB(tmp_path / "t.anpedb", CLAVE, crear=True)
    bit = S.Bitacora(db)
    us = S.Usuarios(db, bit)
    us.crear("admin", "Administrador", "ADMIN", "Admin1234")
    us.crear("resp", "Ing. Carlos Mamani", "RESPONSABLE", "Resp12345", "Responsable de Evaluación")
    us.crear("com", "Lic. Ana Quispe", "COMISION", "Comi12345", "Miembro de la Comisión")
    return db, us, tmp_path


def servicio(db, us, usuario, pwd):
    return Servicio(db, us.autenticar(usuario, pwd))


def test_bd_cifrada_y_clave(entorno):
    db, us, tmp = entorno
    db.close()
    raw = (tmp / "t.anpedb").read_bytes()
    assert raw.startswith(b"ANPEDB01") and b"SQLite format" not in raw and b"usuarios" not in raw
    with pytest.raises(ClaveIncorrecta):
        SecureDB(tmp / "t.anpedb", "otra-clave")
    db2 = SecureDB(tmp / "t.anpedb", CLAVE)
    assert db2.one("SELECT COUNT(*) n FROM usuarios")["n"] == 3
    # manipulación del archivo => se detecta
    b = bytearray(raw)
    b[100] ^= 1
    (tmp / "m.anpedb").write_bytes(bytes(b))
    with pytest.raises(ClaveIncorrecta):
        SecureDB(tmp / "m.anpedb", CLAVE)


def test_roles_bloqueo_y_bitacora(entorno):
    db, us, _ = entorno
    adm = servicio(db, us, "admin", "Admin1234")
    with pytest.raises(S.AccesoDenegado):
        adm.crear_proceso({})
    com = servicio(db, us, "com", "Comi12345")
    with pytest.raises(S.AccesoDenegado):
        com.crear_proceso({})
    for _ in range(S.MAX_INTENTOS):
        with pytest.raises(S.AuthError):
            us.autenticar("resp", "mala-clave1")
    with pytest.raises(S.AuthError, match="bloqueado"):
        us.autenticar("resp", "Resp12345")
    ok, _ = S.Bitacora(db).verificar_cadena()
    assert ok
    db.execute("UPDATE bitacora SET detalle='alterado' WHERE id=2")
    ok, id_ = S.Bitacora(db).verificar_cadena()
    assert not ok and id_ == 2
    with pytest.raises(ValueError):
        us.crear("x1", "X", "COMISION", "corta")


def _proceso_bienes(sv, tmp, metodo=C.CPTC):
    dbc = tmp / "dbc.pdf"
    make_dbc(dbc)
    pid = sv.crear_proceso({"cuce": "24-0123-00-1234567-1-1", "entidad": "GAM de Prueba", "objeto": "Adquisición de equipos de computación",
                            "modelo": "BIENES", "metodo": metodo, "forma_adjudicacion": C.TOTAL, "precio_referencial": 150000,
                            "plazo_referencial": "30 días calendario", "rpa": "Lic. Juan Pérez", "rpa_cargo": "Alcalde Municipal", "cite": "GAM/EVAL/001/2026"})
    info = sv.cargar_dbc(pid, dbc, ocr="no")
    sv.aplicar_dbc(pid, info)
    return pid


def _actividades(sv, pid):
    sv.guardar_actividad(pid, "INSPECCION_PREVIA", "05/03/2026", "10:00", "REALIZADA", "Asistieron 2 proponentes; sin observaciones.")
    sv.guardar_actividad(pid, "CONSULTAS_ESCRITAS", "", "", "NO_CORRESPONDE", "No se presentaron consultas escritas.")
    sv.guardar_actividad(pid, "REUNION_ACLARACION", "06/03/2026", "15:00", "REALIZADA", "Se aclaró el plazo de entrega y la garantía del fabricante.")
    sv.guardar_actividad(pid, "ENMIENDAS_APROBACION_DBC", "", "", "NO_CORRESPONDE", "El DBC no fue enmendado.")


def test_flujo_completo_y_reportes(entorno):
    db, us, tmp = entorno
    sv = servicio(db, us, "resp", "Resp12345")
    pid = _proceso_bienes(sv, tmp)
    assert len(sv.requisitos(pid)) == 6  # 4 EE.TT. + 2 criterios C-2
    with pytest.raises(ValidacionError, match="Actividades"):
        sv.evaluar(pid)
    with pytest.raises(ValidacionError):
        sv.guardar_actividad(pid, "INSPECCION_PREVIA", "", "", "REALIZADA", "x")
    with pytest.raises(ValidacionError):
        sv.guardar_actividad(pid, "INSPECCION_PREVIA", "05/03/2026", "10:00", "REALIZADA", "")
    _actividades(sv, pid)

    # propuestas PDF (carga masiva por carpeta)
    carp = tmp / "propuestas"
    for nombre, kw in [("A", dict(nombre="TECNOLOGÍA ANDINA S.R.L.", total="140.000,00", literal="Ciento cuarenta mil 00/100")),
                       ("B", dict(nombre="COMPUTEC LTDA.", ram="8 GB", total="130.000,00", literal="Ciento treinta mil 00/100", nit="1099887766")),
                       ("C", dict(nombre="GLOBAL TECH S.A.", total="160.000,00", literal="Ciento sesenta mil 00/100", nit="1055443322"))]:
        (carp / nombre).mkdir(parents=True)
        make_propuesta(carp / nombre / "propuesta.pdf", **kw)
    res_imp = sv.importar_masivo(pid, [carp], ocr="no")
    assert len(res_imp) == 3
    ids = {r[1]: r[0] for r in res_imp}
    assert set(ids) == {"TECNOLOGÍA ANDINA S.R.L.", "COMPUTEC LTDA.", "GLOBAL TECH S.A."}
    for prop in ids.values():
        sv.guardar_v1(prop, "A-1", firma="ESCANEADA")
        sv.actualizar_proponente(prop, tipo=C.PJ)
        assert {v["codigo"] for v in sv.v1(prop) if v["presento"]} >= {"A-1", "A-2a", "C-1", "RE"}
        sv.guardar_tecnica  # existe
    # cruce técnico asistido
    a, b, c = ids["TECNOLOGÍA ANDINA S.R.L."], ids["COMPUTEC LTDA."], ids["GLOBAL TECH S.A."]
    for prop in (a, b, c):
        sug = sv.sugerir_tecnica(prop)
        assert len(sug) == 6
        sv.aceptar_sugerencias(prop)
    reqs = {r["codigo"]: r for r in sv.requisitos(pid)}
    # pendientes: criterios C-2 se puntúan manualmente
    for prop, pts in ((a, (20, 15)), (b, (20, 15)), (c, (10, 0))):
        for cod, p in zip(("C2-1", "C2-2"), pts):
            sv.guardar_tecnica(prop, reqs[cod]["id"], "CUMPLE", p)
    # Si alguna EE.TT. quedó PENDIENTE (REVISAR) la Comisión la resuelve
    for prop in (a, b, c):
        for r in sv.requisitos(pid):
            if r["tipo"] == "CUMPLE" and sv.tecnica(prop).get(r["id"], {}).get("resultado", "PENDIENTE") == "PENDIENTE":
                sv.guardar_tecnica(prop, r["id"], "CUMPLE")

    res = sv.evaluar(pid)
    estados = {f.nombre: f.estado for f in res.resumen}
    assert estados["COMPUTEC LTDA."] == E.DESCALIFICA  # RAM 8 GB < 16 GB (NO CUMPLE)
    assert estados["GLOBAL TECH S.A."] == E.DESCALIFICA  # Bs 160.000 > Bs 150.000 referencial
    assert estados["TECNOLOGÍA ANDINA S.R.L."] == E.CONTINUA
    d = res.decisiones[0]
    assert d.tipo == E.ADJUDICAR and d.proponente == "TECNOLOGÍA ANDINA S.R.L." and d.monto == Dd("140000.00")
    f_a = [f for f in res.resumen if f.proponente_id == a][0]
    assert f_a.puntaje_econ == Dd("30.00") and f_a.puntaje_tec >= Dd("35")  # único habilitado: Pmin/Pi = 1
    assert db.one("SELECT tipo FROM decisiones WHERE proceso_id=?", (pid,))["tipo"] == E.ADJUDICAR

    # ---- reportes
    docx, xlsx = sv.exportar_informes(pid, tmp / "salida")
    assert docx.exists() and xlsx.exists()
    d_ = Document(str(docx))
    txt = "\n".join(p.text for p in d_.paragraphs) + "\n".join(c.text for t in d_.tables for r in t.rows for c in r.cells)
    for s in ("1. ANTECEDENTES", "2. RECEPCIÓN Y APERTURA", "3. EVALUACIÓN PRELIMINAR", "4. EVALUACIÓN ECONÓMICA Y TÉCNICA", "5. CONCLUSIONES", "6. RECOMENDACIÓN",
              "GAM/EVAL/001/2026", "24-0123-00-1234567-1-1", "Inspección Previa", "Se aclaró el plazo", "No se presentaron consultas", "Ciento cuarenta mil 00/100 Bolivianos",
              "Lic. Juan Pérez", "supera el Precio Referencial", "ADJUDICAR"):
        assert s in txt, s
    assert "BORRADOR" not in txt
    assert sv.obtener_proceso(pid)["estado"] == "CERRADO"
    with pytest.raises(ValidacionError, match="CERRADO"):
        sv.agregar_proponente(pid, "X", C.PJ)

    wb = openpyxl.load_workbook(xlsx)
    assert wb.sheetnames == ["Formulario V-1", "Evaluación Económica", "Formulario V-2 y V-3", "Resumen de Evaluación"]
    verificar_recalculo(xlsx, res, tmp)


def verificar_recalculo(xlsx, res, tmp):
    """Recalcula el libro con LibreOffice y compara con el motor."""
    if not shutil.which("soffice"):
        pytest.skip("LibreOffice no disponible")
    out = tmp / "recalc"
    out.mkdir()
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(xlsx)], check=True, capture_output=True, timeout=180)
    wb = openpyxl.load_workbook(out / Path(xlsx).name, data_only=True)
    errores = [(ws.title, c.coordinate, c.value) for ws in wb for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("#")]
    assert not errores, errores
    ws = wb["Resumen de Evaluación"]
    filas = {}
    for row in ws.iter_rows(min_row=6, values_only=True):
        if row[1] and isinstance(row[1], str) and row[1] in {f.nombre for f in res.resumen}:
            filas[row[1]] = row
    for f in res.resumen:
        r = filas[f.nombre]
        assert r[11] == ("HABILITADA" if f.estado == E.CONTINUA else "DESCALIFICA"), (f.nombre, r)
        if f.estado == E.CONTINUA:
            assert abs(float(r[7]) - float(f.puntaje_econ)) < 0.005 and abs(float(r[8]) - float(f.puntaje_tec)) < 0.005
            assert abs(float(r[9]) - float(f.puntaje_total)) < 0.005 and r[0] == f.orden


def test_pemb_y_desierta_por_items(entorno):
    db, us, tmp = entorno
    sv = servicio(db, us, "resp", "Resp12345")
    pid = sv.crear_proceso({"cuce": "24-0999-00-7654321-1-1", "entidad": "Entidad X", "objeto": "Medicamentos", "modelo": "MEDICAMENTOS", "metodo": C.PEMB,
                            "forma_adjudicacion": C.ITEMS, "precio_referencial": 3000})
    sv.guardar_unidades(pid, [{"codigo": "1", "descripcion": "Paracetamol 500 mg", "cantidad": 100, "precio_referencial": 1000},
                              {"codigo": "2", "descripcion": "Amoxicilina 500 mg", "cantidad": 100, "precio_referencial": 2000}])
    sv.guardar_requisito(pid, {"codigo": "1", "descripcion": "Concentración 500 mg", "tipo": "CUMPLE"})
    _actividades(sv, pid)
    u1, u2 = [u["id"] for u in sv.unidades(pid)]
    p = sv.agregar_proponente(pid, "LABORATORIOS BOLIVIANOS S.A.", C.PJ, "100200300")
    for cod in ("A-1", "A-2a", "C-1", "RS", "CONCAMYT", "RE"):
        sv.guardar_v1(p, cod, presento=True, firma="DIGITAL" if cod == "A-1" else None)
    sv.actualizar_proponente(p, preferencias={"BPM"})
    sv.guardar_ofertas(p, [{"unidad_id": u1, "cantidad": 100, "precio_unitario": 9, "total": 900}, {"unidad_id": u2, "cantidad": 100, "precio_unitario": 25, "total": 2500}],
                       {u1: {"numeral": 900, "literal_texto": "Novecientos 00/100 Bolivianos"}, u2: {"numeral": 2500, "literal_texto": "Dos mil quinientos 00/100"}})
    sv.guardar_requisito(pid, {"codigo": "1", "descripcion": "x", "tipo": "CUMPLE"})
    for r in sv.requisitos(pid):
        sv.guardar_tecnica(p, r["id"], "CUMPLE")
    res = sv.evaluar(pid)
    d = {x.unidad_id: x for x in res.decisiones}
    assert d[u1].tipo == E.ADJUDICAR and d[u1].monto == Dd("900.00")
    assert d[u2].tipo == E.DESIERTA and d[u2].causal == "C"  # 2.500 > 2.000
    assert res.economica[(p, u1)].precio_ajustado == Dd("810.00")  # BPM 0,90
    docx, xlsx = sv.exportar_informes(pid, tmp / "out")
    assert xlsx.exists()
    verificar_recalculo_pemb(xlsx, tmp, res)


def verificar_recalculo_pemb(xlsx, tmp, res):
    if not shutil.which("soffice"):
        pytest.skip("LibreOffice no disponible")
    out = tmp / "rc2"
    out.mkdir()
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(xlsx)], check=True, capture_output=True, timeout=180)
    wb = openpyxl.load_workbook(out / Path(xlsx).name, data_only=True)
    assert not [(ws.title, c.coordinate) for ws in wb for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("#")]
    ws = wb["Evaluación Económica"]
    valores = [r for r in ws.iter_rows(values_only=True) if r[1] == "LABORATORIOS BOLIVIANOS S.A." and r[13] is not None and isinstance(r[13], (int, float))]
    assert sorted(round(v[13], 2) for v in valores) == [810.0, 2250.0]  # 2.250 = 2.500 × 0,90; el ítem 2 se descalifica porque 2.500 (sin ajustar) > 2.000
    assert [v[14] for v in sorted(valores, key=lambda v: v[13])] == ["CONTINÚA", "DESCALIFICA"]
