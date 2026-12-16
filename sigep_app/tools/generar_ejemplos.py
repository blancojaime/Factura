"""Genera reportes SIGEP SINTÉTICOS (ficticios) para probar JB Reportes SIGEP:  python tools/generar_ejemplos.py [carpeta]

Archivos: 1_Ejecucion_Presupuestaria.xlsx (R1) · 7_Estructura_Programatica.xlsx (R7) · 9_Ejecucion_Prev_Com_Dev_Pag.xlsx (R9)
          10_Pago_Beneficiarios.pdf (R10) · Devengado_por_CatProg.pdf (control)
Escenarios incluidos (ver manual): pago por transferencia (clave C-31), pago por planilla (cruce por Nro. Pago), devengado pendiente de pago,
pago por cheque (sin R10), documento ELABORADO (no aprobado), preventivo revertido, pago SIP y pago anulado en Tesorería,
partida truncada por SIGEP en el R9 (2.2.2.10 -> 2.2.2.1), cabecera repetida y celda combinada en R1/R7."""
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import openpyxl
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

ENT, DA = 9999, 1
CUENTA, BANCO = "10000011486467", 1014
LIBRETA = {("20", "210"): "09999012001", ("41", "113"): "09999014101", ("41", "119"): "09999014103"}
CATS = {"000.0.001": "FUNCIONAMIENTO EJECUTIVO MUNICIPAL", "001.0.001": "FUNCIONAMIENTO CONCEJO MUNICIPAL", "099.0.001": "DEUDAS DE FUNCIONAMIENTO",
        "100.0.001": "PROMOCIÓN Y FOMENTO A LA PRODUCCIÓN AGROPECUARIA", "200.0.001": "FUNCIONAMIENTO DE LA RED DE SALUD MUNICIPAL", "210.0.002": "PROGRAMA DE ALIMENTACIÓN COMPLEMENTARIA (DESAYUNO ESCOLAR)",
        # proyectos con código largo (SIGEP los trunca a 6 dígitos en el Reporte 9)
        "100.12627058400000.000": "CONSTRUCCIÓN AULAS UNIDAD EDUCATIVA CAPACASI", "100.12627059200000.000": "MEJORAMIENTO CAMINO VECINAL TOLAPAMPA",
        "100.12627060000000.000": "ADQUISICIÓN DE EQUIPAMIENTO AGRÍCOLA COMUNAL"}
OBJ = {"1.1.1": "Haberes Básicos", "2.1.2": "Energía Eléctrica", "2.2.2.10": "Viáticos por Viajes al Interior del País", "3.9.5": "Útiles de Escritorio y Oficina",
       "3.1.1.3": "Alimentos para Personas", "4.2.2.30": "Construcciones y Mejoras de Bienes de Dominio Privado"}
BUD = [  # cat, fte, org, obj, inicial, modificaciones
    ("000.0.001", "20", "210", "1.1.1", 400000, 20000), ("000.0.001", "20", "210", "2.1.2", 60000, 0), ("000.0.001", "20", "210", "2.2.2.10", 30000, 5000),
    ("001.0.001", "41", "113", "1.1.1", 150000, 0), ("001.0.001", "41", "113", "3.9.5", 20000, 0), ("099.0.001", "41", "113", "2.1.2", 0, 80000),
    ("100.0.001", "41", "119", "3.9.5", 50000, 10000), ("100.0.001", "41", "119", "4.2.2.30", 300000, 0),
    ("200.0.001", "20", "210", "3.9.5", 40000, 0), ("200.0.001", "41", "113", "3.1.1.3", 90000, 0), ("210.0.002", "41", "113", "3.1.1.3", 250000, 0), ("210.0.002", "41", "119", "3.9.5", 30000, 0),
    ("100.12627058400000.000", "41", "113", "4.2.2.30", 200000, 0), ("100.12627059200000.000", "41", "113", "4.2.2.30", 150000, 0),
    ("100.12627060000000.000", "20", "210", "3.9.5", 30000, 0)]
# expedientes: (cat, fte, org, obj, monto, modo)
EXP = [("000.0.001", "20", "210", "1.1.1", 120000, "planilla"), ("000.0.001", "20", "210", "1.1.1", 118500, "planilla"), ("001.0.001", "41", "113", "1.1.1", 65000, "planilla"),
       ("000.0.001", "20", "210", "2.1.2", 12450.50, "trb"), ("000.0.001", "20", "210", "2.1.2", 9800, "trb"), ("000.0.001", "20", "210", "2.2.2.10", 3200, "trb"),
       ("001.0.001", "41", "113", "3.9.5", 7300.75, "trb"), ("099.0.001", "41", "113", "2.1.2", 15000, "trb"), ("100.0.001", "41", "119", "3.9.5", 18250, "trb"),
       ("200.0.001", "20", "210", "3.9.5", 11000, "trb"), ("200.0.001", "41", "113", "3.1.1.3", 26400, "trb"), ("210.0.002", "41", "113", "3.1.1.3", 82000, "trb"),
       ("210.0.002", "41", "113", "3.1.1.3", 82000, "trb"), ("210.0.002", "41", "119", "3.9.5", 9500.25, "trb"),
       ("100.0.001", "41", "119", "4.2.2.30", 150000, "pend"), ("200.0.001", "41", "113", "3.1.1.3", 33000, "pend"),
       ("000.0.001", "20", "210", "2.2.2.10", 4100, "cheque"), ("001.0.001", "41", "113", "3.9.5", 2800, "cheque"),
       ("100.0.001", "41", "119", "3.9.5", 6600, "elab"), ("001.0.001", "41", "113", "3.9.5", 5000, "rev"),
       # proyectos: mismos Fte/Org/Partida entre A y B (se separan por montos); C se separa por fuente y partida
       ("100.12627058400000.000", "41", "113", "4.2.2.30", 45000, "trb"), ("100.12627058400000.000", "41", "113", "4.2.2.30", 38000, "trb"),
       ("100.12627059200000.000", "41", "113", "4.2.2.30", 27500, "trb"), ("100.12627059200000.000", "41", "113", "4.2.2.30", 60000, "pend"),
       ("100.12627060000000.000", "20", "210", "3.9.5", 12000, "trb")]
NOMBRES = ["PEREZ MAMANI JUAN CARLOS", "QUISPE FLORES MARIA ELENA", "MAMANI CONDORI PEDRO", "FLORES APAZA ROSA", "CHOQUE VARGAS LUIS ALBERTO", "APAZA TICONA SILVIA",
           "COLQUE LIMACHI DAVID", "VARGAS MEDINA ANA LUCIA", "LIMACHI CRUZ MARTIN", "TICONA YUJRA CARMEN", "CRUZ ALANOCA JORGE", "MEDINA PACO NORMA", "YUJRA RAMOS WILSON", "PACO COPA GLADYS",
           "RAMOS HUANCA OSCAR", "COPA LUQUE ESTHER", "EMPRESA FERRETERIA EL PROGRESO S.R.L.", "LIBRERIA Y PAPELERIA LA PAZ S.R.L."]


EMPLEADOS = ["ALANOCA QUISPE MIRIAM", "BLANCO TORREZ HUGO", "CABRERA MAMANI ELIZABETH", "DELGADO APAZA FREDDY", "ESPINOZA CHOQUE LAURA", "FERNANDEZ LIMACHI RENE"]
PESOS = [30, 25, 20, 15, 10, 8]


def fmt_us(v):
    return f"({abs(v):,.2f})" if v < 0 else f"{v:,.2f}"


def construir():
    docs = []   # cada doc: dict(tipo, prev, com, dev, pag, sec, sist, nropago, estado, fecha, lines=[(fte,org,obj,(p,c,d,g))], hr)
    r10 = []
    f0 = datetime(2026, 2, 2, 9, 30, 0)
    nro_pago = 51000000; corr = 15300000; sip_n = 30
    for i, (cat, fte, org, obj, m, modo) in enumerate(EXP, start=1):
        f = f0 + timedelta(days=5 * i)
        base = dict(prev=i, hr=str(1000 + i * 7), cat=cat)
        L = lambda p, c, d, g: [(fte, org, obj, (p, c, d, g))]            # noqa: E731
        docs.append(dict(base, tipo="Original", com=0, dev=0, pag=0, sec=0, sist="EGA", nropago=None, estado="APROBADO", fecha=f, lines=L(m, 0, 0, 0)))
        if modo == "rev":
            docs.append(dict(base, tipo="Reversión", com=0, dev=0, pag=0, sec=1, sist="EGA", nropago=None, estado="APROBADO", fecha=f + timedelta(days=2), lines=L(-m, 0, 0, 0)))
            continue
        docs.append(dict(base, tipo="Original", com=1, dev=1, pag=0, sec=0, sist="EGA", nropago=None, estado="ELABORADO" if modo == "elab" else "FIRMADO",
                         fecha=None if modo == "elab" else f + timedelta(days=3), lines=L(0, m, m, 0)))
        if modo in ("trb", "planilla", "cheque"):
            nro_pago += 1; corr += 1
            docs.append(dict(base, tipo="Original", com=1, dev=1, pag=1, sec=0, sist="PAG", nropago=str(nro_pago) if modo != "cheque" else str(10 + i),
                             estado="CONCILIADO" if modo != "cheque" else "ENTREGADO", fecha=f + timedelta(days=6), lines=L(0, 0, 0, m)))
            if modo == "planilla":
                kpl = sum(1 for e in EXP[:i - 1] if e[5] == "planilla")            # 0,1,2 -> marzo, abril, mayo
                mes = ["MARZO", "ABRIL", "MAYO"][kpl % 3]
                emps = EMPLEADOS if kpl != 1 else EMPLEADOS[:-1]                    # en abril falta un empleado (sin pago): permite mostrar deuda/omisión
                pesos = [PESOS[EMPLEADOS.index(e)] for e in emps]
                montos = [round(m * w / sum(pesos), 2) for w in pesos]; montos[-1] = round(m - sum(montos[:-1]), 2)
                for j, (nom, mm_) in enumerate(zip(emps, montos)):
                    corr += 1
                    r10.append(dict(form="", cbte="5.0", nro_pago=str(nro_pago), corr=str(corr), tdoc="CI", doc=str(4000000 + EMPLEADOS.index(nom) * 31337), nombre=nom,
                                    cta=str(10000050000000 + EMPLEADOS.index(nom) * 53), glosa=f"REGISTRO DE PAGO DE SUELDOS MES DE {mes}/2026 AL PERSONAL, SEGUN PLANILLA DE PAGO (EJEMPLO)",
                                    fgen=f + timedelta(days=6), fconf=f + timedelta(days=9), fest=f + timedelta(days=10), total=mm_, liq=round(mm_ * 0.93, 2), estado="CONCILIADO"))
            elif modo != "cheque":
                nom = NOMBRES[(i * 5) % len(NOMBRES)]
                emp = nom.startswith(("EMPRESA", "LIBRERIA"))
                r10.append(dict(form="C" if modo == "trb" else "", cbte=f"{i}.1.1.1.0.0" if modo == "trb" else "5.0", nro_pago=str(nro_pago), corr=str(corr),
                                tdoc="NIT" if emp else "CI", doc=str(1020304050 + i * 7919) if emp else str(3000000 + i * 12345), nombre=nom, cta=str(10000040000000 + i * 977),
                                glosa=("REGISTRO DE PAGO " + ("DE SUELDOS MES DE MAYO/2026 AL PERSONAL, SEGUN PLANILLA DE PAGO Y OTROS DOCUMENTOS ADJUNTOS (EJEMPLO)" if modo == "planilla"
                                        else "POR COMPRA DE MATERIALES Y SERVICIOS SEGUN CONTRATO Y FACTURA, HOJA DE RUTA N° " + base["hr"] + " (EJEMPLO)")),
                                fgen=f + timedelta(days=6), fconf=f + timedelta(days=9), fest=f + timedelta(days=10), total=m, liq=round(m * (0.93 if modo == "planilla" else 1), 2), estado="CONCILIADO"))
    # SIP y pago anulado (solo Tesorería)
    for k, (nom, m) in enumerate([("CONSTRUCTORA ANDINA S.R.L.", 18500.0), ("MAMANI QUISPE FELIX", 4200.0)]):
        nro_pago += 1; corr += 1; sip_n += 1
        r10.append(dict(form="S", cbte=f"0.0.{sip_n}.1.0.0", nro_pago=str(nro_pago), corr=str(corr), tdoc="NIT" if k == 0 else "CI", doc=str(1020999000 + k) if k == 0 else "2999111",
                        nombre=nom, cta=str(10000049999000 + k), glosa="PAGO SIN IMPUTACION PRESUPUESTARIA, REGULARIZACION PENDIENTE (EJEMPLO)", fgen=datetime(2026, 5, 20 + k), fconf=datetime(2026, 5, 24 + k),
                        fest=datetime(2026, 5, 25 + k), total=m, liq=m, estado="CONCILIADO"))
    nro_pago += 1; corr += 1
    r10.append(dict(form="C", cbte="4.1.1.2.0.0", nro_pago=str(nro_pago), corr=str(corr), tdoc="CI", doc="3555555", nombre="CHOQUE VARGAS LUIS ALBERTO", cta="10000040001234",
                    glosa="PAGO ANULADO POR ERROR EN CUENTA DEL BENEFICIARIO (EJEMPLO)", fgen=datetime(2026, 3, 10), fconf=None, fest=datetime(2026, 3, 12), total=9800.0, liq=9800.0, estado="ANULADO"))
    return docs, r10


# ---------------------------------------------------------------------------------------- Excel
def r1_r7(docs, d):
    agg = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for dc in docs:
        if dc["estado"] in ("ELABORADO", "VERIFICADO"):
            continue
        for fte, org, obj, v in dc["lines"]:
            for j in range(4):
                agg[(dc["cat"], fte, org, obj)][j] += v[j]
    cab = ["Entidad", "DA", "UE", "Cat. Prg.", "FTE", "Org.", "Objeto", "Descripcion Objeto Del Gasto", "Presupuesto Inicial", "Mod. Aprobadas", "Presup. Vig.", "Preventivo",
           "Compromiso", "Devengado", "Pagado", "Saldo Por Pagar", "Porcen. ", "Saldo Deveng."]
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "REgaReportesMultiples"
    ws.append([]); ws.append([None] + cab)
    cp = lambda c: " " + c.split(".")[0] + " " + c.split(".")[1] + "  " + c.split(".")[2]          # noqa: E731
    tot_cat = defaultdict(lambda: [0.0] * 7)
    n = 0
    for cat, fte, org, obj, ini, mod in BUD:
        pv, cm, dv, pg = agg[(cat, fte, org, obj)]
        vig = ini + mod
        row = [str(ENT), "1", "1", cp(cat), fte, org, obj, OBJ[obj], ini, mod, vig, pv, cm, dv, pg, dv - pg, (dv / vig * 100) if vig else 0, vig - dv]
        ws.append([None] + row); n += 1
        for j, v in enumerate((ini, mod, vig, pv, cm, dv, pg)):
            tot_cat[cat][j] += v
        if n == 6:                                           # cabecera repetida por salto de página (se elimina sola)
            ws.append([None] + cab)
    ws.merge_cells(start_row=3, start_column=9, end_row=4, end_column=9)   # celda combinada (se descombina sola)
    wb.save(d / "1_Ejecucion_Presupuestaria.xlsx")
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "REgaReportesMultiples"
    ws.append([]); ws.append([None, "Entidad", "Cat. Prg.", "Descripción Cat. Prg.", "Presupuesto Inicial", "Mod. Aprobadas", "Presup. Vig.", "Preventivo", "Compromiso", "Devengado", "Pagado",
                              "Saldo Por Pagar", "Porcen. ", "Saldo Deveng."])
    for cat, name in CATS.items():
        ini, mod, vig, pv, cm, dv, pg = tot_cat[cat]
        ws.append([None, str(ENT), cp(cat), name, ini, mod, vig, pv, cm, dv, pg, dv - pg, (dv / vig * 100) if vig else 0, vig - dv])
    wb.save(d / "7_Estructura_Programatica.xlsx")


def r9(docs, d):
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "RClaEntidades"
    def put(vals):
        r = [None] * 31
        for c, v in vals.items(): r[c] = v
        ws.append(r)
    DL = {0: "Tipo ", 2: "Tipo ", 5: "Ent.", 7: "DA", 9: "Nº Prev.", 12: "Nº ", 13: "Nº ", 14: "Nº ", 15: "Sec. ", 16: "C. ", 17: "SISIN", 18: "SIGADE", 19: "Sist", 20: "Tipo Doc. ", 21: "Nº Doc. ",
          22: "Nº de ", 23: "Fecha de Aprobación", 25: "Fecha de Firma", 26: "Total Autorizado", 27: "Deducciones ", 28: "Multas", 29: "Liquido Pagable", 30: "Estado"}
    BL = {3: "Fte.", 6: "Org.", 8: "Banco", 12: "Cuenta", 15: "Libreta"}
    TL = {3: "UE", 6: "Prog.", 8: "Proy.", 10: "Act.", 12: "Obj.", 13: "Ent. Trans.", 15: "Importe Preventivo", 18: "Importe Compromiso", 21: "Importe Devengado", 24: "Importe Pago"}
    G = [0.0] * 4
    for dc in docs:
        tot = sum(v[0] + v[1] + v[2] + v[3] for *_, v in dc["lines"]) if dc["sist"] != "EGA" else sum(abs(v[0]) + abs(v[1]) for *_, v in dc["lines"])
        monto = sum(v[3] for *_, v in dc["lines"]) if dc["sist"] == "PAG" else sum((v[0] if dc["com"] == 0 else v[1]) for *_, v in dc["lines"])
        put(DL)
        put({0: dc["tipo"], 2: "NO", 5: ENT, 7: DA, 9: dc["prev"], 12: dc["com"], 13: dc["dev"], 14: dc["pag"], 15: dc["sec"], 16: 4, 19: dc["sist"], 20: 74, 21: dc["hr"], 22: dc["nropago"],
             23: dc["fecha"], 26: monto, 27: 0, 28: 0, 29: monto if dc["sist"] == "PAG" or dc["com"] else 0, 30: dc["estado"]})
        T = [0.0] * 4
        for fte, org, obj, v in dc["lines"]:
            put(BL)
            put({3: int(fte), 6: int(org), 8: BANCO if dc["sist"] == "PAG" else None, 12: CUENTA if dc["sist"] == "PAG" else None, 15: LIBRETA[(fte, org)] if dc["sist"] == "PAG" else None})
            put(TL)
            prog, proy, act = dc["cat"].split(".")
            put({3: 1, 6: int(prog), 8: proy[:6], 10: int(act), 12: obj[:7], 13: 0, 15: v[0], 18: v[1], 21: v[2], 24: v[3]})   # SIGEP trunca la partida a 7 caracteres
            put({13: "Total:", 15: v[0], 18: v[1], 21: v[2], 24: v[3]})
            T = [a + b for a, b in zip(T, v)]
        put({13: "Total Documento:", 15: T[0], 18: T[1], 21: T[2], 24: T[3]})
        put({1: "Resumen:", 4: f"REGISTRO DE EJEMPLO · HOJA DE RUTA {dc['hr']} · DATOS FICTICIOS"})
        G = [a + b for a, b in zip(G, T)]
    put({13: "Total ", 15: G[0], 18: G[1], 21: G[2], 24: G[3]})
    wb.save(d / "9_Ejecucion_Prev_Com_Dev_Pag.xlsx")
    return G


# ---------------------------------------------------------------------------------------- PDF
BOUNDS = [(20, 33), (33, 68), (68, 87), (87, 117), (117, 146), (146, 175), (175, 192), (192, 227), (227, 253), (253, 307), (307, 354), (354, 494), (494, 524), (524, 554), (554, 588),
          (588, 618), (618, 663), (663, 708), (708, 737), (737, 780)]
HEAD = ["Form", "Nro. Cbte.", "Cod\nBanco", "Cuenta\nOrigen", "Nro. Pago", "Correlativo", "Tipo\nDoc.", "Documento", "Nro.\nAcreedor", "Nombre o Razón\nSocial", "Cta a Acreditar", "GLOSA",
        "Fecha Gen.\nPago", "Fecha\nAnulación", "Fecha\nConfirmación", "Fecha\nEstado", "Total Autorizado", "Total Liquido", "SIN", "Estado"]
FS = 5.0


def wrap(txt, width):
    out, cur = [], ""
    for w in txt.split():
        t = (cur + " " + w).strip()
        if stringWidth(t, "Helvetica", FS) <= width - 3:
            cur = t
        else:
            if cur: out.append(cur)
            while stringWidth(w, "Helvetica", FS) > width - 3:
                k = len(w)
                while stringWidth(w[:k], "Helvetica", FS) > width - 3: k -= 1
                out.append(w[:k]); w = w[k:]
            cur = w
    return out + ([cur] if cur else [])


def r10_pdf(recs, d):
    c = canvas.Canvas(str(d / "10_Pago_Beneficiarios.pdf"), pagesize=landscape(letter))
    H = 612
    rows_pages, page, y = [], [], 178.0
    cells_all = []
    for r in recs:
        vals = [r["form"], r["cbte"], str(BANCO), CUENTA, r["nro_pago"], r["corr"], r["tdoc"], r["doc"], "", r["nombre"], r["cta"], r["glosa"],
                r["fgen"].strftime("%d/%m/%Y") if r["fgen"] else "", "", r["fconf"].strftime("%d/%m/%Y") if r["fconf"] else "", r["fest"].strftime("%d/%m/%Y") if r["fest"] else "",
                fmt_us(r["total"]), fmt_us(r["liq"]), "N", r["estado"]]
        lines = [wrap(v, b - a) if v else [] for v, (a, b) in zip(vals, BOUNDS)]
        nl = max(1, max(len(x) for x in lines))
        hgt = nl * FS + 4
        if y + hgt > 585:
            rows_pages.append(page); page, y = [], 178.0
        page.append((y, lines)); y += hgt
    rows_pages.append(page)
    total = (sum(r["total"] for r in recs), sum(r["liq"] for r in recs))
    npg = len(rows_pages)
    for pn, page in enumerate(rows_pages, start=1):
        c.setFont("Helvetica", 7)
        c.drawString(20, H - 24, "MINISTERIO DE ECONOMIA Y FINANZAS PUBLICAS (DOCUMENTO DE EJEMPLO - DATOS FICTICIOS)"); c.drawString(600, H - 24, "Fecha:30/06/2026 10:00:00")
        c.setFont("Helvetica-Bold", 9); c.drawString(300, H - 40, "REPORTE DE PAGO A BENEFICIARIO POR CUENTA")
        c.setFont("Helvetica", 7); c.drawString(20, H - 52, "Gestión:2026"); c.drawString(20, H - 62, "TRB TRANSFERENCIA ELECTRÓNICA BANCARIA")
        c.drawString(20, H - 76, f"Página {pn} de {npg}   Fecha Desde:01/01/2026 Fecha Hasta: 30/06/2026   Reporte: RPagosElectronicosCuenta")
        c.drawString(123, H - 96, "D.A.:      U.E.:      Fte:      Org:      Prog:      Proy:      Act:      Objeto")
        c.drawString(21, H - 124, f"ENTIDAD:  {ENT}  Gobierno Autónomo Municipal de Ejemplo")
        c.drawString(21, H - 144, "D.A.:  1  DIRECCION ADMINISTRATIVA Y FINANCIERA.")
        c.drawString(21, H - 153, "TIPO FORMULARIO:  EGA  EJECUCION DEL GASTO")
        c.setFont("Helvetica-Bold", FS)
        for (a, b), h in zip(BOUNDS, HEAD):                                # cabecera con celdas (rejilla) como en el SIGEP
            c.rect(a, H - 175, b - a, 16)
            for k, ln in enumerate(h.split("\n")):
                c.drawCentredString((a + b) / 2, H - 166 - k * FS, ln)
        c.setFont("Helvetica", FS)
        for y0, lines in page:
            for (a, b), ls in zip(BOUNDS, lines):
                for k, t in enumerate(ls):
                    if b - a > 40 and a >= 618 and t[:1].isdigit():
                        c.drawRightString(b - 2, H - y0 - 4 - k * FS, t)
                    else:
                        c.drawString(a + 1.5, H - y0 - 4 - k * FS, t)
        if pn == npg:
            c.setFont("Helvetica-Bold", 6)
            c.drawString(541, H - 596, "Total General:"); c.drawRightString(660, H - 596, fmt_us(total[0])); c.drawRightString(705, H - 596, fmt_us(total[1]))
        c.showPage()
    c.save()
    return total


def control_pdf(docs, G, d):
    c = canvas.Canvas(str(d / "Devengado_por_CatProg.pdf"), pagesize=landscape(letter))
    H = 612
    y = 90
    def cab(pg):
        c.setFont("Helvetica", 7)
        c.drawString(20, H - 24, "MINISTERIO DE ECONOMIA Y FINANZAS PUBLICAS"); c.drawString(300, H - 24, "Devengado por Categoria Programática (EJEMPLO - DATOS FICTICIOS)")
        c.drawString(20, H - 50, "REgaC31Xcatpro"); c.drawString(20, H - 62, f"Desde: 01/01/2026 Hasta: 30/06/2026 Pagina {pg}")
    pg = 1; cab(pg); c.setFont("Helvetica", 6.5)
    for dc in docs:
        monto = sum(v[3] for *_, v in dc["lines"]) if dc["sist"] == "PAG" else sum((v[0] if dc["com"] == 0 else v[1]) for *_, v in dc["lines"])
        T = [sum(v[j] for *_, v in dc["lines"]) for j in range(4)]
        fecha = dc["fecha"].strftime("%d/%m/%Y %H:%M:%S") + " " if dc["fecha"] else ""
        liq = monto if dc["sist"] == "PAG" or dc["com"] else 0
        mid = f"{dc['sist']} 74 {dc['hr']}" + (f" {dc['nropago']}" if dc["nropago"] else "")
        ln = (f"{dc['tipo']} NO {ENT} {DA} {dc['prev']} {dc['com']} {dc['dev']} {dc['pag']} {dc['sec']} 4 {mid} {fecha}{fmt_us(monto)} 0.00 0.00 {fmt_us(liq)} {dc['estado']}")
        if y > 560:
            c.showPage(); pg += 1; cab(pg); c.setFont("Helvetica", 6.5); y = 90
        c.drawString(20, H - y, ln); y += 9
        c.drawString(200, H - y, f"Total Documento: {fmt_us(T[0])} {fmt_us(T[1])} {fmt_us(T[2])} {fmt_us(T[3])}"); y += 12
    c.drawString(200, H - y - 6, f"Total {fmt_us(G[0])} {fmt_us(G[1])} {fmt_us(G[2])} {fmt_us(G[3])}")
    c.save()


PROGRAMAS = {"000": "Funcionamiento del Ejecutivo Municipal", "001": "Funcionamiento del Concejo Municipal", "099": "Servicio de la Deuda de Funcionamiento",
             "100": "Desarrollo Productivo Agropecuario", "200": "Salud Municipal", "210": "Educación y Alimentación Complementaria"}
LIBRETAS = [("09999012001", "Recursos Específicos Municipales", "20", "210"), ("09999014101", "Coparticipación Tributaria", "41", "113"), ("09999014103", "Otros Recursos TGN", "41", "119")]


def catalogos(d):
    """Excel de configuración: libretas (Nº libreta + denominación) y programas presupuestarios (código + denominación)."""
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Libretas"
    ws.append(["LIBRETAS BANCARIAS DE LA ENTIDAD (EJEMPLO)"]); ws.append(["Nº Libreta", "Denominación", "Cuenta", "Banco", "Fuente", "Organismo"])
    for lib, den, f, o in LIBRETAS:
        ws.append([lib, den, CUENTA, str(BANCO), f, o])
    wb.save(d / "Config_Libretas_Ejemplo.xlsx")
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Programas"
    ws.append(["Programa", "Denominación"])
    for cod, den in PROGRAMAS.items():
        ws.append([cod, den])
    wb.save(d / "Config_Programas_Ejemplo.xlsx")


FUENTES = {"20": "Recursos Específicos", "41": "Transferencias del TGN"}
ORGANISMOS = {"210": "Recursos Específicos de los Municipios", "113": "Coparticipación Tributaria", "119": "Otros Recursos del TGN"}


def catalogos_fuentes(d):
    """Excel de fuentes y organismos financiadores: 2 columnas por cada uno (Código y Denominación), en archivos separados y en uno solo de 4 columnas."""
    for nombre, cab, datos in (("Config_Fuentes_Ejemplo.xlsx", ["Código Fuente", "Denominación"], FUENTES), ("Config_Organismos_Ejemplo.xlsx", ["Código Organismo", "Denominación"], ORGANISMOS)):
        wb = openpyxl.Workbook(); ws = wb.active; ws.append(cab)
        for k, v in datos.items():
            ws.append([k, v])
        wb.save(d / nombre)
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["Código Fuente", "Denominación Fuente", "Código Organismo", "Denominación Organismo"])
    f, o = list(FUENTES.items()), list(ORGANISMOS.items())
    for i in range(max(len(f), len(o))):
        ws.append([*(f[i] if i < len(f) else (None, None)), *(o[i] if i < len(o) else (None, None))])
    wb.save(d / "Config_Fuentes_y_Organismos_Ejemplo.xlsx")


def r8_cheques(docs, d):
    """Reporte 8 · Cheques en el formato nativo de SIGEP (RPagListadoCheques): bloques ACR, EGA y PLA en una sola hoja."""
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "RPagListadoCheques"
    H1 = {0: "Nro. Doc. Origen Acr/Ega", 4: "Tipo Doc.", 9: "Documento", 13: "Nombre o Razon Social", 24: "Nro CHEQUE", 27: "Nro RECIBO", 29: "Nro SIGEP", 31: "Nro GRUPO",
          32: "ACR", 38: "GLOSA", 45: "Fecha Generado", 50: "Fecha Impreso", 55: "Fecha Entregado", 59: "Fecha Anulado o Cancelad", 62: "Fecha Conciliación", 64: "Monto", 67: "Estado"}
    H2 = {1: "Tipo Planilla", 2: "Modalidad", 12: "Nro. Formulario", 16: "Tipo Doc.", 20: "Documento", 22: "Nombre o Razon Social", 30: "Nro CHEQUE", 34: "Nro RECIBO", 40: "Nro PAGO",
          41: "Nro GRUPO", 42: "GLOSA", 47: "Fecha Generado", 53: "Fecha Impreso", 57: "Fecha Entregado", 61: "Fecha Anulado o Cancelado", 64: "Monto", 67: "Estado"}
    B1 = dict(c31=1, tdoc=5, doc=10, nom=14, chq=24, rec=26, sig=29, grp=31, par=33, glo=38, gen=44, imp=49, ent=54, anu=58, con=63, mon=66, est=69)
    B2 = dict(tipo=1, mod=3, tdoc=15, doc=21, nom=23, chq=30, rec=33, pago=40, glo=42, gen=46, imp=52, ent=56, anu=60, mon=66, est=69)

    def put(r, cols, val):
        for k, v in val.items():
            if v is not None:
                ws.cell(row=r, column=cols[k] + 1, value=v)
    for c, t in H1.items():
        ws.cell(row=1, column=c + 1, value=t)
    ws.cell(row=2, column=8, value="Gobierno Autónomo Municipal de Ejemplo (DATOS FICTICIOS)")
    ws.cell(row=3, column=9, value="DIRECCION ADMINISTRATIVA Y FINANCIERA.")
    r = 4; ws.cell(row=r, column=2, value="ACR")
    ch = 10890
    f0 = datetime(2026, 3, 12, 13, 41, 42)
    acr = [("ADMINISTRACION CENTRAL - CNS", "ENT", "1327", 34277.5, None), ("GESTORA PUBLICA DE LA SEGURIDAD SOCIAL DE LARGO PLAZO", "NIT", "310630029", 20877.76, "401"),
           ("GESTORA PUBLICA DE LA SEGURIDAD SOCIAL DE LARGO PLAZO", "NIT", "310630029", 6855.5, "79")]
    for n, (nom, td, dc, mo, par) in enumerate(acr, start=1):
        r += 1; ch += 1
        put(r, B1, dict(c31=f"{n}.1", tdoc=td, doc=dc, nom=nom, chq=str(ch), rec=str(40 + n), sig=40 + n, grp=n, par=par, glo=f"PAGO GENERADO CORRESPONDIENTE AL COMPROBANTE A01-{n}.",
                        gen=f0 + timedelta(days=n), imp=f0 + timedelta(days=n, hours=1), ent=f0 + timedelta(days=n, hours=2), con=f0 + timedelta(days=n + 6), mon=mo, est="CONCILIADO"))
    r += 1; ws.cell(row=r, column=2, value="EGA")
    r8recs = {d_["prev"]: d_ for d_ in docs if d_["pag"] == 1}                       # C-31 de pago por expediente
    for i, (cat, fte, org, obj, m, modo) in enumerate(EXP, start=1):
        if modo not in ("trb", "cheque"):
            continue
        dc_ = r8recs.get(i)
        if not dc_:
            continue
        f = dc_["fecha"]
        nom = NOMBRES[(i * 5) % len(NOMBRES)]
        key = f"{i}.1.1.1.0.0"
        if i % 7 == 3:                                                           # cheque anulado y reemplazado por otro vigente
            r += 1; ch += 1
            put(r, B1, dict(c31=key, tdoc="CI", doc=str(3000000 + i * 12345), nom=nom, chq=str(ch), rec=str(ch - 10800), sig=ch - 10800, grp=1, glo="REGISTRO DE PAGO (EJEMPLO)",
                            gen=f, imp=f + timedelta(hours=1), anu=f + timedelta(days=1), mon=m, est="ANULADO"))
        r += 1; ch += 1
        entregado = None if modo == "cheque" and i % 2 == 0 else f + timedelta(days=1)
        put(r, B1, dict(c31=key, tdoc="CI", doc=str(3000000 + i * 12345), nom=nom, chq=str(ch), rec=str(ch - 10800), sig=ch - 10800, grp=1, glo="REGISTRO DE PAGO (EJEMPLO)",
                        gen=f, imp=f + timedelta(hours=1), ent=entregado, con=(f + timedelta(days=5) if modo == "trb" else None), mon=m,
                        est="CONCILIADO" if modo == "trb" else ("ENTREGADO" if entregado else "IMPRESO")))
    r += 1; ws.cell(row=r, column=2, value="PLA")
    r += 1
    for c, t in H2.items():
        ws.cell(row=r, column=c + 1, value=t)
    r += 1; ws.cell(row=r, column=8, value="URH - ")
    for rr in _R10_CACHE:                                                         # cada empleado de planilla = un cheque (cheque por beneficiario)
        if rr["cbte"] != "5.0":
            continue
        r += 1; ch += 1
        put(r, B2, dict(tipo="Extraordinaria", mod="PERSONAL DE PLANTA", tdoc=rr["tdoc"], doc=rr["doc"], nom=rr["nombre"], chq=str(ch), rec=str(ch - 10800), pago=rr["nro_pago"],
                        glo=rr["glosa"], gen=rr["fgen"], imp=rr["fgen"] + timedelta(hours=1), ent=rr["fgen"] + timedelta(days=1), mon=rr["liq"], est="CONCILIADO"))
    wb.save(d / "8_Reporte_Cheques.xlsx")


_R10_CACHE: list = []


def planillas_salariales(d):
    """Carpeta ejemplos/planillas: 3 archivos de estructura similar (numeración distinta), uno con 2 meses en hojas y otro con la apertura como fila de grupo."""
    d = Path(d) / "planillas"; d.mkdir(parents=True, exist_ok=True)
    pers = [("Pérez Mamani Juan", "4567890", "Profesional I", 101, 6200.0), ("Quispe Condori María", "5123456", "Técnico II", 102, 4800.0),
            ("Rojas Vargas Carlos", "3987654", "Jefe de Unidad", 103, 8400.0), ("Mamani Flores Ana", "6234567", "Secretaria", 104, 3600.0),
            ("Choque Ticona Luis", "4789012", "Chofer", 105, 3300.0), ("Villca Apaza Rosa", "5678901", "Analista", 106, 5500.0)]
    cats = ["000.0.001", "000.0.001", "000.0.001", "001.0.001", "001.0.001", "001.0.001"]
    cab = ["N°", "Cédula de Identidad", "Apellidos y Nombres", "Cargo", "Ítem", "Haber Básico", "Bono Antigüedad", "Total Ganado", "Aporte AFP", "RC-IVA", "Líquido Pagable"]

    def fila(i, p, mult=1.0, base=0):
        hb = round(p[4] * mult, 2); bono = round(hb * 0.05, 2); tg = hb + bono; afp = round(tg * 0.1271, 2); iva = round(tg * 0.02, 2)
        return [base + i + 1, p[1], p[0], p[2], p[3], hb, bono, tg, afp, iva, round(tg - afp - iva, 2)]

    def hoja(ws, titulo, meses_txt, cat_col, rows, ncat=None):
        ws.append([titulo]); ws.append([meses_txt]); ws.append([])
        c = cab[:] if not cat_col else cab[:4] + ["Cat. Prg."] + cab[4:]
        ws.append(c)
        tot = None
        for r in rows:
            ws.append(r)
        ws.append(["", "", "TOTAL"] + [None] * (len(c) - 3))
    # Archivo 1: marzo, categoría programática como columna, numeración 1..6
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Planilla"
    rows = []
    for i, p in enumerate(pers):
        r = fila(i, p); r.insert(4, cats[i]); rows.append(r)
    hoja(ws, "PLANILLA DE SUELDOS DEL PERSONAL PERMANENTE", "Correspondiente al mes de MARZO 2026", True, rows)
    wb.save(d / "Planilla_01_Marzo.xlsx")
    # Archivo 2: dos hojas (Abril, Mayo), numeración que empieza en 101, apertura como fila de grupo; en abril falta el último empleado
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    for mes, mult, quitar in (("Abril", 1.0, 1), ("Mayo", 1.03, 0)):
        ws = wb.create_sheet(mes)
        ws.append(["GOBIERNO AUTÓNOMO — PLANILLA SALARIAL"]); ws.append([]); ws.append(cab)
        for cat in ("000.0.001", "001.0.001"):
            ws.append([f"CATEGORÍA PROGRAMÁTICA: {cat}"])
            idx = [i for i, c in enumerate(cats) if c == cat]
            sub = []
            for i in idx:
                if quitar and i == 5:
                    continue
                r = fila(i, pers[i], mult, 100); ws.append(r); sub.append(r)
            ws.append(["", "", "Subtotal"] + [None] * 3 + [round(sum(r[j] for r in sub), 2) for j in (5, 6, 7, 8, 9, 10)])
        ws.append(["", "", "TOTAL GENERAL"])
    wb.save(d / "Planilla_02_Abril_Mayo.xlsx")
    # Archivo 3: mes en el nombre del archivo (junio 2026), cabecera en 2 filas, numeración con ceros (A-001..)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Hoja1"
    ws.append(["Planilla de haberes"]); ws.append([])
    ws.append(["Nro", "CI", "Nombre", "Cargo", "Cat. Prg.", "Haberes", None, None, "Descuentos", None, "Líquido Pagable"])
    ws.append([None, None, None, None, None, "Haber Básico", "Bono Antigüedad", "Total Ganado", "Aporte AFP", "RC-IVA", None])
    for i, p in enumerate(pers):
        r = fila(i, p, 1.03)
        ws.append([f"A-{i + 1:03d}", r[1], r[2], r[3], cats[i].replace(".", "-"), r[5], r[6], r[7], r[8], r[9], r[10]])
    wb.save(d / "Planilla_03_2026-06.xlsx")


def planillas_sigep(d):
    """Planillas en el formato real del SIGEP (reporte RAdpPlanillaSld): celdas combinadas, Planilla Nº/Tipo/Modalidad, período de pago y estructura programática por bloque."""
    from datetime import datetime, timedelta
    d = Path(d) / "planillas"
    spans_h = [("Nombre Completo", 0, 0), ("Doc. de Identificación", 1, 2), ("Nacionalidad", 3, 5), ("Fecha de Nac.", 6, 6), ("Ítem", 7, 9), ("Días Trab.", 10, 11),
               ("Nro. Cuenta Bancaria", 12, 14), ("Puesto Organiz. / Función (Contratos)", 15, 17), ("Haber Básico", 18, 19), ("Bono Antigueda", 20, 21), ("Otros Ingresos", 22, 23),
               ("Total Ingresos", 24, 24), ("RC-IVA", 25, 27), ("AFP", 28, 29), ("Otros Descuentos", 30, 31), ("Total Descuentos", 32, 32), ("Liquido Pagable", 33, 34)]

    def put(ws, r, items):                      # items: [(col_ini, col_fin, valor)]
        for a, b, v in items:
            ws.cell(r, a + 1, v)
            if b > a:
                ws.merge_cells(start_row=r, start_column=a + 1, end_row=r, end_column=b + 1)

    def libro(nombre, nro, tipo, modalidad, mes, gente_por_bloque, afp=True):
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "RAdpPlanillaSld"
        put(ws, 1, [(0, 1, "Entidades     Desde:"), (2, 3, "1262"), (4, 7, "Hasta:"), (8, 10, "1262"), (13, 15, "Planilla Nº:"), (16, 16, f"{nro}.0"), (21, 22, "Tipo "), (23, 25, tipo),
                    (26, 28, "Modalidad:"), (29, 33, modalidad)])
        ini = datetime(2026, mes, 1); fin = datetime(2026, mes + 1, 1) - timedelta(days=1)
        put(ws, 2, [(0, 1, "URH              Desde:"), (2, 3, "1"), (4, 7, "Hasta:"), (8, 10, "1"), (13, 15, "Periodo de Pago: Del"), (16, 16, ini), (17, 18, "Al"), (19, 20, fin),
                    (21, 22, "Estado:"), (23, 25, "FIRMADO"), (27, 30, "Fecha Elaboración:"), (31, 33, datetime(2026, mes + 1, 7, 16, 40, 15))])
        put(ws, 3, [(a, b, t) for t, a, b in spans_h])
        r = 4; tot = [0.0] * 8; n = 0
        for (prg, pry, act), gente in gente_por_bloque:
            put(ws, r, [(10, 11, "UE:"), (12, 14, "1"), (15, 17, "Programa:"), (18, 19, str(prg)), (20, 21, "Proyecto:"), (22, 23, str(pry)), (24, 24, "Actividad:"), (25, 27, str(act)),
                        (28, 29, "Fuente:"), (30, 31, "41"), (32, 32, "Organismo:"), (33, 34, "113")])
            r += 1
            for nom, ci, item, cargo, hb in gente:
                afp_v = round(hb * 0.1271, 2) if afp else 0.0
                vals = [hb, 0, 0, hb, 0, afp_v, 0, afp_v, round(hb - afp_v, 2)]
                put(ws, r, [(0, 0, nom), (1, 2, ci), (3, 5, "BO"), (6, 6, datetime(1980, 1, 15)), *([(7, 9, str(item))] if item else []), (10, 11, 30), (12, 14, f"1000{ci}00"),
                            (15, 17, cargo), (18, 19, hb), (20, 21, 0), (22, 23, 0), (24, 24, hb), (25, 27, 0), (28, 29, afp_v), (30, 31, 0), (32, 32, afp_v), (33, 34, round(hb - afp_v, 2))])
                for j, v in enumerate((hb, 0, 0, hb, 0, afp_v, 0, afp_v)):
                    tot[j] += v
                tot[7] = tot[7]; n += 1; r += 1
        liq = round(tot[3] - tot[7], 2)
        for etq in ("Totales por Estructura Programática:", "Totales :"):
            put(ws, r, [(14, 17, etq), (18, 19, tot[0]), (20, 21, 0), (22, 23, 0), (24, 24, tot[3]), (25, 27, 0), (28, 29, round(tot[5], 2)), (30, 31, 0), (32, 32, round(tot[7], 2)), (33, 34, liq)]); r += 1
        put(ws, r, [(0, 3, "Total Funcionarios :"), (5, 8, n)])
        wb.save(d / nombre)

    planta = [(("0", "0", "1"), [("ALVAREZ MAMANI ROSA", "4100001", 101, "DIRECTOR JURIDICO", 7000.0), ("BARRIOS QUISPE LUIS", "4100002", 102, "SECRETARIO MUNICIPAL", 8000.0)]),
              (("1", "0", "1"), [("CONDORI APAZA ANA", "4100003", 103, "RESPONSABLE DE ARCHIVOS", 3500.0)])]
    consult = [(("100", "0", "1"), [("DELGADO FLORES JUAN", "6100001", None, "OPERADOR VOLQUETA I", 3500.0), ("ESPINOZA TARQUI MARIA", "6100002", None, "LIMPIEZA I", 2800.0)])]
    for mes, nom in ((10, "Octubre"), (11, "Noviembre")):
        libro(f"Planilla_170_Mensual_{nom}_RAdpPlanillaSld.xlsx", 170 + (mes - 10) * 10, "Mensual", "PERSONAL DE PLANTA", mes, planta)
        libro(f"Planilla_175_Consultores_{nom}_RAdpPlanillaSld.xlsx", 175 + (mes - 10) * 10, "Extraordinaria", "CONSULTORES DE LINEA - 25220", mes, consult, afp=False)


def main(out="ejemplos"):
    d = Path(out); d.mkdir(parents=True, exist_ok=True)
    docs, r10 = construir()
    _R10_CACHE[:] = r10
    r1_r7(docs, d)
    r8_cheques(docs, d)
    planillas_salariales(d)
    planillas_sigep(d)
    G = r9(docs, d)
    tot = r10_pdf(r10, d)
    control_pdf(docs, G, d)
    catalogos(d)
    catalogos_fuentes(d)
    print(f"Ejemplos generados en {d.resolve()}  ·  {len(docs)} documentos R9 · {len(r10)} pagos R10 · totales R9 {[round(x, 2) for x in G]} · R10 {tot}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ejemplos")
