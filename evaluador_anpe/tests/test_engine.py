from decimal import Decimal as Dd

import pytest

from anpe.rules import catalogo as C
from anpe.rules import engine as E
from anpe.util.numeros import literal_a_numero, parse_monto


def cfg(modelo="BIENES", metodo=C.PEMB, ref="100000", forma=C.TOTAL, unidades=None, **kw):
    return E.ProcesoCfg(C.MODELOS[modelo], metodo, forma, Dd(ref), unidades or [], **kw)


def docs(modelo, tipo=C.PJ, metodo=C.PEMB, faltan=(), sin_firma=()):
    out = {}
    for f in C.formularios_aplicables(C.MODELOS[modelo], tipo, metodo):
        out[f.codigo] = E.DocPresentado(f.codigo, f.codigo not in faltan, "NINGUNA" if f.codigo in sin_firma else "DIGITAL")
    return out


def prop(i, precio, modelo="BIENES", metodo=C.PEMB, tipo=C.PJ, **kw):
    p = E.Proponente(i, f"Empresa {i}", tipo, orden=i, documentos=docs(modelo, tipo, metodo), **kw)
    p.ofertas = [E.LineaOferta(0, Dd(1), Dd(precio), Dd(precio), "Total")]
    p.totales = {0: E.TotalDeclarado(Dd(precio), Dd(precio))}
    return p


REQ = [E.Requisito(1, "1", "Procesador mínimo 8 GB RAM"), E.Requisito(2, "2", "Garantía 12 meses")]


def tec_ok(*ids, pend=(), no=()):
    t = {}
    for pid in ids:
        for r in REQ:
            t[(pid, r.id)] = E.TecInput(E.CUMPLE)
    for pid, rid in no:
        t[(pid, rid)] = E.TecInput(E.NO_CUMPLE)
    return t


def test_pemb_menor_precio_ajustado_con_margen():
    c = cfg(ref="100000")
    a = prop(1, "90000")
    b = prop(2, "95000")
    b.preferencias = {"MYPE_OECAS_APP"}  # factor 0,80 -> 76.000 ajustado: gana aunque ofertó más
    res = E.evaluar(c, [a, b], REQ, tec_ok(1, 2))
    d = res.decisiones[0]
    assert d.tipo == E.ADJUDICAR and d.proponente_id == 2
    assert d.monto == Dd("95000.00")  # se adjudica por el monto OFERTADO, no el ajustado
    assert res.economica[(2, 0)].precio_ajustado == Dd("76000.00")
    assert any("PROVISIONAL" in x for x in res.advertencias)


def test_cascada_tecnica_pasa_al_siguiente():
    c = cfg()
    res = E.evaluar(c, [prop(1, "80000"), prop(2, "90000")], REQ, tec_ok(1, 2, no=[(1, 1)]))
    assert res.decisiones[0].proponente_id == 2
    f1 = [f for f in res.resumen if f.proponente_id == 1][0]
    assert f1.estado == E.DESCALIFICA and "No cumple" in f1.motivo


def test_precio_superior_referencial_descalifica_y_desierta_c():
    c = cfg(ref="50000")
    res = E.evaluar(c, [prop(1, "60000"), prop(2, "70000")], REQ, tec_ok(1, 2))
    d = res.decisiones[0]
    assert d.tipo == E.DESIERTA and d.causal == "C"


def test_desierta_a_sin_propuestas_y_b_ninguna_cumple():
    assert E.evaluar(cfg(), [], REQ, {}).decisiones[0].causal == "A"
    p = prop(1, "10000", borrones=True)
    r = E.evaluar(cfg(), [p], REQ, tec_ok(1))
    assert r.decisiones[0].tipo == E.DESIERTA and r.decisiones[0].causal == "B"
    assert r.preliminar[1].causales[0].codigo == "BORRONES"


def test_garantia_exigible_solo_sobre_200000():
    bajo = cfg(ref="150000")
    assert E.garantia_exigida(bajo, prop(1, "1"))[0] is False
    alto = cfg(ref="300000")
    req, monto = E.garantia_exigida(alto, prop(1, "1"))
    assert req and monto == Dd("3000.00")  # 1 %
    p = prop(1, "250000")
    res = E.evaluar(alto, [p], REQ, tec_ok(1))
    assert res.preliminar[1].estado == E.DESCALIFICA and res.preliminar[1].causales[0].codigo == "GARANTIA"
    p.garantia = E.GarantiaCfg(True, Dd("3000"))
    assert E.evaluar(alto, [p], REQ, tec_ok(1)).preliminar[1].estado == E.CONTINUA


def test_garantia_consultoria_0_5_por_ciento():
    c = cfg("CONSULTORIA_EMPRESAS", C.CPTC, ref="400000")
    req, monto = E.garantia_exigida(c, E.Proponente(1, "x", C.PJ))
    assert req and monto == Dd("2000.00")


def test_error_aritmetico_mayor_2pct_descalifica_y_menor_corrige():
    c = cfg(ref="100000")
    p = prop(1, "0")
    p.ofertas = [E.LineaOferta(0, Dd(10), Dd(1000), Dd(10000), "a")]
    p.totales = {0: E.TotalDeclarado(Dd("9500"), Dd("9500"))}  # 10000 corregido vs 9500 declarado: 5,26 %
    r = E.evaluar(c, [p], REQ, tec_ok(1))
    assert r.economica[(1, 0)].estado == E.DESCALIFICA
    assert r.economica[(1, 0)].causales[0].codigo == "ERROR_ARIT"
    p.totales = {0: E.TotalDeclarado(Dd("9900"), Dd("9900"))}  # 1,01 %
    r = E.evaluar(c, [p], REQ, tec_ok(1))
    assert r.economica[(1, 0)].estado == E.CONTINUA and r.economica[(1, 0)].total_corregido == Dd("10000.00")
    assert r.economica[(1, 0)].correcciones


def test_numeral_literal_mayor_2pct_descalifica():
    p = prop(1, "10000")
    p.totales = {0: E.TotalDeclarado(Dd("10000"), Dd("12000"))}
    r = E.evaluar(cfg(), [p], REQ, tec_ok(1))
    assert r.economica[(1, 0)].causales[0].codigo == "ERROR_NUM_LIT"


def test_precio_unitario_prevalece():
    p = prop(1, "0")
    p.ofertas = [E.LineaOferta(0, Dd(3), Dd("100.50"), Dd("999"), "x")]
    p.totales = {0: E.TotalDeclarado(Dd("301.50"), Dd("301.50"))}
    r = E.evaluar(cfg(), [p], REQ, tec_ok(1))
    assert r.economica[(1, 0)].total_corregido == Dd("301.50")


def test_cptc_puntajes_30_35_35():
    c = cfg(metodo=C.CPTC, ref="100000")
    reqs = REQ + [E.Requisito(10, "C2-1", "Garantía extendida", "PUNTAJE", Dd(20), False),
                  E.Requisito(11, "C2-2", "Capacitación", "PUNTAJE", Dd(15), False)]
    a, b = prop(1, "80000", metodo=C.CPTC), prop(2, "100000", metodo=C.CPTC)
    t = tec_ok(1, 2)
    t[(1, 10)] = E.TecInput(E.CUMPLE, Dd(20))
    t[(1, 11)] = E.TecInput(E.CUMPLE, Dd(0))
    t[(2, 10)] = E.TecInput(E.CUMPLE, Dd(20))
    t[(2, 11)] = E.TecInput(E.CUMPLE, Dd(15))
    r = E.evaluar(c, [a, b], reqs, t)
    ra = {f.proponente_id: f for f in r.resumen}
    assert ra[1].puntaje_econ == Dd("30.00") and ra[1].puntaje_tec == Dd("55.00") and ra[1].puntaje_total == Dd("85.00")
    assert ra[2].puntaje_econ == Dd("24.00") and ra[2].puntaje_tec == Dd("70.00") and ra[2].puntaje_total == Dd("94.00")
    assert r.decisiones[0].proponente_id == 2 and ra[2].orden == 1


def test_cptc_tope_condiciones_adicionales():
    c = cfg(metodo=C.CPTC)
    reqs = REQ + [E.Requisito(10, "C2-1", "x", "PUNTAJE", Dd(30), False), E.Requisito(11, "C2-2", "y", "PUNTAJE", Dd(30), False)]
    t = tec_ok(1)
    t[(1, 10)] = E.TecInput(E.CUMPLE, Dd(30))
    t[(1, 11)] = E.TecInput(E.CUMPLE, Dd(30))
    r = E.evaluar(c, [prop(1, "100", metodo=C.CPTC)], reqs, t)
    assert r.tecnica[(1, 0)].puntaje_tec == Dd("70.00")
    assert any("exceden" in a for a in r.advertencias)


def test_tecnica_pendiente_bloquea_decision():
    r = E.evaluar(cfg(), [prop(1, "100")], REQ, {})
    assert r.decisiones[0].tipo == E.PENDIENTE


def test_margen_empresa_nacional_obras_095_y_bpm_090():
    c = cfg("OBRAS", ref="1000000")
    p = prop(1, "1000", "OBRAS")
    p.preferencias = {"EMPRESA_NACIONAL"}
    c.garantia_exceptuada = True
    r = E.evaluar(c, [p], REQ, tec_ok(1))
    assert r.economica[(1, 0)].factor == Dd("0.95") and r.economica[(1, 0)].precio_ajustado == Dd("950.00")
    assert not any("PROVISIONAL" in a for a in r.advertencias)
    c = cfg("MEDICAMENTOS", ref="1000000", forma=C.ITEMS, unidades=[E.UnidadCfg(5, "1", "Paracetamol", Dd(1), Dd("1000000"))])
    p = prop(1, "1000", "MEDICAMENTOS")
    p.ofertas = [E.LineaOferta(5, Dd(1), Dd(1000), Dd(1000))]
    p.totales = {5: E.TotalDeclarado(Dd(1000), Dd(1000))}
    p.preferencias = {"BPM"}
    for k in ("RS", "CONCAMYT"):
        p.documentos[k] = E.DocPresentado(k, True)
    c.garantia_exceptuada = True
    r = E.evaluar(c, [p], REQ, tec_ok(1))
    assert r.economica[(1, 5)].precio_ajustado == Dd("900.00")


def test_medicamentos_sin_registro_sanitario_descalifica():
    c = cfg("MEDICAMENTOS", ref="1000", forma=C.ITEMS, unidades=[E.UnidadCfg(5, "1", "x", Dd(1), Dd("1000"))])
    p = prop(1, "10", "MEDICAMENTOS")
    r = E.evaluar(c, [p], REQ, tec_ok(1))
    assert r.preliminar[1].estado == E.DESCALIFICA
    assert any("Registro Sanitario" in x.detalle for x in r.preliminar[1].causales)


def test_adjudicacion_por_items_independiente():
    us = [E.UnidadCfg(1, "1", "Ítem 1", Dd(1), Dd("1000")), E.UnidadCfg(2, "2", "Ítem 2", Dd(1), Dd("1000"))]
    c = cfg(ref="2000", forma=C.ITEMS, unidades=us)
    a = prop(1, "0")
    a.ofertas = [E.LineaOferta(1, Dd(1), Dd(900), Dd(900)), E.LineaOferta(2, Dd(1), Dd(1200), Dd(1200))]  # ítem 2 > ref
    a.totales = {1: E.TotalDeclarado(Dd(900), Dd(900)), 2: E.TotalDeclarado(Dd(1200), Dd(1200))}
    b = prop(2, "0")
    b.ofertas = [E.LineaOferta(1, Dd(1), Dd(950), Dd(950)), E.LineaOferta(2, Dd(1), Dd(990), Dd(990))]
    b.totales = {1: E.TotalDeclarado(Dd(950), Dd(950)), 2: E.TotalDeclarado(Dd(990), Dd(990))}
    r = E.evaluar(c, [a, b], REQ, tec_ok(1, 2))
    d = {x.unidad_id: x for x in r.decisiones}
    assert d[1].proponente_id == 1 and d[2].proponente_id == 2


def test_consultoria_umbral_70():
    c = cfg("CONSULTORIA_EMPRESAS", C.CPTC, ref="100000")
    reqs = [E.Requisito(1, "EXP", "Experiencia", "PUNTAJE", Dd(60)), E.Requisito(2, "MET", "Metodología", "PUNTAJE", Dd(40))]
    a, b = prop(1, "90000", "CONSULTORIA_EMPRESAS", C.CPTC), prop(2, "100000", "CONSULTORIA_EMPRESAS", C.CPTC)
    for x in (a, b):
        x.preferencias = set()
    t = {(1, 1): E.TecInput(E.CUMPLE, Dd(60)), (1, 2): E.TecInput(E.CUMPLE, Dd(30)),  # 90 -> ok
         (2, 1): E.TecInput(E.CUMPLE, Dd(40)), (2, 2): E.TecInput(E.CUMPLE, Dd(20))}  # 60 < 70 -> no
    r = E.evaluar(c, [a, b], reqs, t)
    assert r.tecnica[(1, 0)].puntaje_tec == Dd("63.00")
    assert r.tecnica[(2, 0)].estado == E.DESCALIFICA
    assert r.economica[(1, 0)].puntaje_econ == Dd("30.00")
    assert r.decisiones[0].proponente_id == 1


def test_subsanable_continua_y_vence():
    p = prop(1, "100")
    p.documentos["A-2a"].presento = False
    c = cfg()
    r = E.evaluar(c, [p], REQ, tec_ok(1))
    assert r.preliminar[1].estado == E.CONTINUA and r.preliminar[1].subsanables
    p.subsanacion_vencida = True
    assert E.evaluar(c, [p], REQ, tec_ok(1)).preliminar[1].estado == E.DESCALIFICA
    p.subsanacion_vencida = False
    p.subsanados = {"A-2a"}
    assert not E.evaluar(c, [p], REQ, tec_ok(1)).preliminar[1].subsanables


def test_a1_ausente_o_sin_firma_o_dj_descalifica():
    p = prop(1, "100")
    p.documentos["A-1"].firma = "NINGUNA"
    assert E.evaluar(cfg(), [p], REQ, tec_ok(1)).preliminar[1].estado == E.DESCALIFICA
    p = prop(1, "100", dj_cumple=False)
    assert E.evaluar(cfg(), [p], REQ, tec_ok(1)).preliminar[1].causales[0].codigo == "DJ_A1"


def test_elegibilidad_consultoria_individual_solo_persona_natural():
    c = cfg("CONSULTORIA_INDIVIDUAL", C.CAL, ref="50000")
    p = prop(1, "40000", "CONSULTORIA_INDIVIDUAL", C.CAL, tipo=C.PJ)
    r = E.evaluar(c, [p], [], {})
    assert r.preliminar[1].causales[0].codigo == "ELEGIBILIDAD"


def test_seguros_cuantia():
    r = E.evaluar(cfg("SEGUROS", ref="70000"), [], [], {})
    assert any("cuantía" in a for a in r.advertencias)
    assert not any("cuantía" in a for a in E.evaluar(cfg("SEGUROS", ref="30000"), [], [], {}).advertencias)


def test_literal_y_montos():
    assert literal_a_numero("Son: Diez mil quinientos 50/100 Bolivianos") == Dd("10500.50")
    assert parse_monto("Bs. 1.234.567,89") == Dd("1234567.89")


def test_los_9_modelos_cargan():
    assert len(C.MODELOS) == 9 and sorted(m.id for m in C.MODELOS.values()) == list(range(1, 10))
    for m in C.MODELOS.values():
        assert m.metodos and m.formularios and m.ponderacion is not None
