"""Prueba de la restauración del SIIM antiguo con una base sintética (mismo formato SAT*.DBF de FoxPro)."""
import io
import struct
import zipfile

import pytest

from siim.services import migracion as M
from siim.services.base import ServiceError


def write_dbf(path, fields, rows):
    """fields: [(nombre, tipo, largo, decimales)]; rows: lista de dicts."""
    rl = 1 + sum(f[2] for f in fields)
    hl = 32 + 32 * len(fields) + 1
    out = bytearray(struct.pack("<BBBBIHH20x", 3, 26, 1, 1, len(rows), hl, rl))
    out[29] = 0x03
    for nm, t, ln, dc in fields:
        out += nm.encode().ljust(11, b"\0") + t.encode() + b"\0\0\0\0" + bytes([ln, dc]) + b"\0" * 14
    out += b"\r"
    for r in rows:
        rec = b" "
        for nm, t, ln, dc in fields:
            v = r.get(nm)
            if v is None:
                s = ""
            elif t == "D":
                s = v.replace("-", "")
            elif t == "N":
                s = f"{v:.{dc}f}" if dc else str(int(v))
            else:
                s = str(v)
            rec += (s.rjust(ln) if t == "N" else s.ljust(ln))[:ln].encode("cp1252")
        out += rec
    out += b"\x1a"
    path.write_bytes(bytes(out))


C = lambda n, l: (n, "C", l, 0)
N = lambda n, l, d=0: (n, "N", l, d)
D = lambda n: (n, "D", 8, 0)


@pytest.fixture()
def zip_antiguo(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    write_dbf(d / "SATGLOBA.DBF", [C("COD_HAM", 5), C("NOM_HAM", 30), N("INT_BANC", 5, 2), N("DEL", 4), N("AL", 4), N("POR_FORM", 9)], [dict(COD_HAM="21223", NOM_HAM="Laja", INT_BANC=4.0, DEL=2001, AL=2019, POR_FORM=2)])
    write_dbf(d / "SATZONAS.DBF", [C("ZONA", 2), C("DESCRIP", 30)], [dict(ZONA="A", DESCRIP="CENTRAL"), dict(ZONA="99", DESCRIP="RURAL")])
    write_dbf(d / "SATFECHA.DBF", [D("FECHA"), N("COTI", 4, 2), C("TIPODIA", 1), N("UFV", 12, 5)], [dict(FECHA="2019-01-02", COTI=6.96, TIPODIA="H", UFV=2.3), dict(FECHA="2019-01-05", COTI=6.96, TIPODIA="F", UFV=2.3)])
    write_dbf(d / "SATNOMBR.DBF", [C("ID", 8), N("PERSONA", 1), C("DOCUMENTO", 15), N("TIPODOCUM", 1), N("EXPEDIDO", 1), C("PATERNO", 15), C("MATERNO", 15), C("NOMBRE", 45), C("RAZON_SOC", 150), C("ZONA", 2), N("TIPOCALLE", 2),
                                     C("NOMBRECALL", 50), N("ESTADO", 1)],
              [dict(ID="10000001", PERSONA=1, DOCUMENTO="123", TIPODOCUM=1, EXPEDIDO=4, PATERNO="QUISPE", MATERNO="MAMANI", NOMBRE="JUAN", ZONA="A", TIPOCALLE=1, NOMBRECALL="BOLIVAR", ESTADO=1),
               dict(ID="10000002", PERSONA=2, DOCUMENTO="999", TIPODOCUM=3, RAZON_SOC="EMPRESA SRL", ZONA="99", TIPOCALLE=3, NOMBRECALL="EL ALTO", ESTADO=1)])
    write_dbf(d / "SATINMUS.DBF", [C("ID", 8), C("ID_INMU", 2), N("TP_INMU", 1), C("ZONA", 2), N("TIPOCALLE", 1), C("NOMBRECALL", 50), N("MAT_VIAS", 1), N("SUPERFICIE", 10), N("SUP_CONST", 10), N("ANT_CONST", 4), N("CALIDAD", 1), N("ESTADO", 1)],
              [dict(ID="10000001", ID_INMU="01", TP_INMU=1, ZONA="A", TIPOCALLE=1, NOMBRECALL="BOLIVAR", MAT_VIAS=7, SUPERFICIE=300, SUP_CONST=80, ANT_CONST=1972, CALIDAD=4, ESTADO=1)])
    write_dbf(d / "SATVEHIS.DBF", [C("ID", 8), C("PLACA", 7), N("TP_VEHI", 2), N("PROCEDEN", 1), N("ANO", 4), N("CILINDRADA", 5), N("ESTADO", 1)], [dict(ID="10000001", PLACA="LED754", TP_VEHI=4, PROCEDEN=3, ANO=1962, CILINDRADA=1600, ESTADO=1)])
    liq = [N("PERSONA", 1), C("ID", 8), C("ID_INMU", 2), N("BASE_IMP", 10), N("IMP_NETO", 10), N("D10", 10), N("MANT_VAL", 10), N("INTERES", 10), N("DEB_FOR", 10), N("SAN_ADM", 10), N("MUL_MORA", 10), N("POR_FORM", 10),
           N("MONTO", 10), D("FECH_VENC"), D("FECH_IMP"), N("GESTION", 4), C("USUARIO", 10), C("HORA", 8), D("PAGADO"), N("DESCONT", 10)]
    write_dbf(d / "SATLIQIN.DBF", liq, [dict(PERSONA=1, ID="10000001", ID_INMU="01", BASE_IMP=1000, IMP_NETO=100, D10=10, POR_FORM=2, MONTO=92, FECH_VENC="2019-03-31", FECH_IMP="2019-03-01", GESTION=2018, USUARIO="MARIELA", HORA="10:00:00", PAGADO="2019-03-01"),
                                       dict(PERSONA=1, ID="10000001", ID_INMU="01", BASE_IMP=1000, IMP_NETO=120, FECH_VENC="2020-03-31", GESTION=2019, USUARIO="MARIELA")])
    write_dbf(d / "SATCABE.DBF", [N("TRANS", 7), C("RAZON", 55), C("GLOSA", 120), D("FECHA"), D("PAGADO"), N("ESTADO", 1), N("TOTRANS", 17)], [dict(TRANS=1000001, RAZON="JUAN", GLOSA="VISADO", FECHA="2019-01-24", PAGADO="2019-01-24", ESTADO=3, TOTRANS=42)])
    write_dbf(d / "SATMOV.DBF", [N("TRANS", 7), C("RECURSO", 5), C("AUX", 10), N("COSTO", 10), N("CANTIDAD", 10), N("MONTO", 10)], [dict(TRANS=1000001, RECURSO="15100", AUX="15100-0801", COSTO=42, CANTIDAD=1, MONTO=42)])
    write_dbf(d / "SATRECUR.DBF", [C("RECURSO", 5), C("DES", 95), C("TIPO", 1), N("AUX", 1)], [dict(RECURSO="15100", DES="Tasas", TIPO="S", AUX=1)])
    write_dbf(d / "SATAUX.DBF", [C("RECURSO", 5), C("AUX", 10), C("PADREA", 10), C("RAZON", 110), N("TIPO", 1), N("COSTO", 10)], [dict(RECURSO="15100", AUX="15100-0801", PADREA="15100-0801", RAZON="VISADO DE PLANO", TIPO=2, COSTO=42)])
    write_dbf(d / "SATUSRID.DBF", [C("USUARIO", 10), C("PSW", 10), C("DESCRIP", 30), N("NIVEL", 1)], [dict(USUARIO="SIIM", NIVEL=1), dict(USUARIO="MARIELA", DESCRIP="CAJERA", NIVEL=5)])
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:                          # ZIP anidado, como el respaldo real
        for p in d.iterdir():
            z.write(p, p.name.upper())
    outer = tmp_path / "respaldo.zip"
    with zipfile.ZipFile(outer, "w") as z:
        z.writestr("RESPALDO.ZIP", inner.getvalue())
    return outer


def test_simulacion_y_restauracion(ctx, zip_antiguo):
    r = M.restaurar_siim_antiguo(ctx, zip_antiguo, simular=True)
    assert r["resumen"]["SATNOMBR"] == 2 and ctx.db.scalar("SELECT COUNT(*) FROM contribuyentes") == 0
    r = M.restaurar_siim_antiguo(ctx, zip_antiguo)
    db = ctx.db
    assert r["resumen"]["contribuyentes"] == 2 and r["resumen"]["inmuebles"] == 1 and r["resumen"]["vehiculos"] == 1
    assert db.param("municipio").endswith("LAJA") and db.param("codigo_ine") == "21223"
    c = db.one("SELECT * FROM contribuyentes WHERE pmc=10000001")
    assert c["expedido"] == "LP" and c["tipo_doc"] == "CI" and c["tipo_via"] == "CALLE" and c["estado"] == "ACTIVO"
    assert db.one("SELECT razon_social, persona, tipo_via FROM contribuyentes WHERE pmc=10000002")["tipo_via"] == "AVENIDA"
    i = db.one("SELECT * FROM inmuebles")
    assert i["tipo"] == "CASA" and i["material_via"] == "TIERRA" and i["calidad"] == "ECONOMICA" and i["superficie"] == 300
    assert db.one("SELECT tipo, procedencia FROM vehiculos")["tipo"] == "CAMIONETA"
    liqs = db.all("SELECT * FROM liquidaciones ORDER BY gestion")
    assert [x["estado"] for x in liqs] == ["PAGADA", "PENDIENTE"] and liqs[0]["objeto_id"] == i["id"] and liqs[0]["origen"] == "SIIM98"
    p = db.one("SELECT * FROM pagos")
    assert p["total"] == 92 and p["descuento"] == 10 and p["sancion"] == 2 and p["fecha"] == "2019-03-01"
    assert db.scalar("SELECT COUNT(*) FROM cotizaciones") == 2 and db.scalar("SELECT estado FROM fuc") == "RECAUDADO"
    assert db.scalar("SELECT COUNT(*) FROM fuc_det") == 1 and db.scalar("SELECT COUNT(*) FROM zonas") == 2
    u = db.one("SELECT * FROM usuarios WHERE usuario='mariela'")
    assert u["activo"] == 0 and u["rol"] == "CAJERO" and u["cambiar_clave"] == 1
    assert db.integrity_check()[0]
    # el sistema nuevo sigue funcionando sobre los datos migrados
    from siim.services import recaudacion as R
    cc = R.cuenta_corriente(ctx, 10000001, incluir_no_liquidadas=False)
    assert {f["estado"] for f in cc} == {"PAGADA", "PENDIENTE"}


def test_rechaza_base_con_datos_y_zip_invalido(ctx, ids, zip_antiguo, tmp_path):
    with pytest.raises(ServiceError):
        M.restaurar_siim_antiguo(ctx, zip_antiguo)                  # ya hay datos (demo)
    (tmp_path / "malo.zip").write_bytes(b"no es zip")
    with pytest.raises(ServiceError):
        M.restaurar_siim_antiguo(ctx, tmp_path / "malo.zip", simular=True)
