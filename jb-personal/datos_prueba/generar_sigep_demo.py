"""Genera «Reporte_Sigep_Personal_PRUEBA.xlsx»: un reporte con la MISMA ESTRUCTURA del Reporte de Personal del SIGEP
pero con personas, C.I. y documentos FICTICIOS (gestiones 2024–2026). Sirve para probar la importación.
Uso: python3 generar_sigep_demo.py [salida.xlsx]"""
import random
import sys
from datetime import datetime
import openpyxl

CAB = ["Modalidad de Contrat.", "Sub Mod", "Tipo de Mov. Personal", "No. Doc. Identif.", "Nombre Completo", "No. Doc. Designación",
       "Org.", "Unidad Org.", "Cargo", "Puesto", "Descripción Puesto /     Función (Contratos)", "Fecha de Incorporación",
       "Fecha de Baja", "Estado", "Fecha Aprobación", "Descripción Cargo", "Escala Salarial", "Item", "Grado",
       "Haber basico / Importe Mensual", "Fecha Real Ingreso", "D.A.", "U.E.", "PROGRAMA", "PROYECTO", "ACTIVIDAD", "FUENTE",
       "ORGANISMO", "OBJETO", "DESC. OBJETO", "ENT. TRF.", "MONTO EP", "MEMORANDUM"]
AP = ["QUISPE", "MAMANI", "CONDORI", "FLORES", "CHOQUE", "VARGAS", "ROJAS", "TICONA", "LIMACHI", "COPA", "APAZA", "CRUZ", "MENDOZA",
      "SALAS", "PINTO", "LUNA", "PAZ", "SOTO", "ARCE", "MIRANDA"]
NO = ["MARIA", "JUAN", "ROSA", "LUIS", "ELENA", "CARLOS", "ANA", "JORGE", "LUCIA", "PEDRO", "SONIA", "RAUL", "TERESA", "DIEGO", "NORMA"]


def d(s):
    return datetime.strptime(s, "%Y-%m-%d") if s else None


def fila(mod, tipo, ci, nombre, ini, fin, estado, haber, cargo, puesto, unidad, doc, n):
    r = [None] * len(CAB)
    v = {"Modalidad de Contrat.": mod, "Sub Mod": "2" if mod == "PER-PLA" else "6", "Tipo de Mov. Personal": tipo, "No. Doc. Identif.": ci,
         "Nombre Completo": nombre, "No. Doc. Designación": doc, "Unidad Org.": unidad, "Descripción Puesto /     Función (Contratos)": puesto,
         "Fecha de Incorporación": d(ini), "Fecha de Baja": d(fin), "Estado": estado, "Fecha Aprobación": d(ini) or d(fin),
         "Descripción Cargo": cargo, "Item": str(100 + n) if mod == "PER-PLA" else None, "Grado": "1" if mod == "PER-PLA" else None,
         "Haber basico / Importe Mensual": haber, "OBJETO": "1.1.7" if mod == "PER-PLA" else "2.5.2.20",
         "DESC. OBJETO": "Sueldos" if mod == "PER-PLA" else "CONSULTORES INDIVIDUALES DE LÍNEA", "MONTO EP": haber, "MEMORANDUM": n}
    for k, x in v.items():
        r[CAB.index(k)] = x
    return r


def generar(salida="Reporte_Sigep_Personal_PRUEBA.xlsx"):
    rnd = random.Random(7)
    filas, n = [], 0
    for i in range(18):
        ci = str(9200001 + i)
        nombre = f"{rnd.choice(AP)} {rnd.choice(AP)} {rnd.choice(NO)}"
        uni = str(rnd.choice([1, 2, 4, 5, 6]))
        n += 1
        if i < 4:            # permanentes (sin fecha de fin); algunos con aumento en 2026
            haber = rnd.choice([5200, 6100, 7000, 8400])
            filas.append(fila("PER-PLA", "Alta", ci, nombre, "2024-02-01", None, "APROBADO", haber, "PROFESIONAL I", "RESPONSABLE DE UNIDAD", uni, f"GAML/MAE/RR.HH./N°{n:03d}/2024", n))
            if i % 2 == 0:
                n += 1
                filas.append(fila("PER-PLA", "Modificación", ci, nombre, "2026-01-01", None, "APROBADO", haber + 400, "PROFESIONAL I", "RESPONSABLE DE UNIDAD", uni, f"GAML/MAE/RR.HH./N°{n:03d}/2026", n))
        elif i < 9:          # eventuales: contrato anual por gestión; uno con baja anticipada
            haber = rnd.choice([3200, 3800, 4500])
            for g in (2024, 2025, 2026):
                n += 1
                filas.append(fila("PER-PLA", "Alta" if g == 2024 else "Modificación", ci, nombre, f"{g}-01-0{2 if g == 2024 else 1}", f"{g}-12-31", "APROBADO", haber, "ADMINISTRATIVO II", "AUXILIAR ADMINISTRATIVO", uni, f"GAML/MAE/RR.HH./N°{n:03d}/{g}", n))
            if i == 8:
                n += 1
                filas.append(fila("PER-PLA", "Baja", ci, nombre, None, "2026-06-30", "APROBADO", haber, "ADMINISTRATIVO II", "AUXILIAR ADMINISTRATIVO", uni, f"GAML/MAE/RR.HH./N°{n:03d}/2026", n))
        else:                # consultores en línea: contratos trimestrales con adenda; algunos con rescisión
            haber = rnd.choice([3500, 4500, 5000, 9500])
            for g, (a, b, c2, e) in {2025: ("01-06", "03-31", "04-01", "06-30"), 2026: ("01-05", "03-31", "04-01", "07-31")}.items():
                n += 1
                filas.append(fila("CON-25220", "Registro Contrato", ci, nombre, f"{g}-{a}", f"{g}-{b}", "AMPLIADO", haber, None, "CONSULTOR EN LÍNEA - APOYO TÉCNICO", uni, f"GAML/RR.HH./C.L./N°{n:03d}/{g}", n))
                n += 1
                filas.append(fila("CON-25220", "Adenda", ci, nombre, f"{g}-{c2}", f"{g}-{e}", "CONCLUIDO", haber, None, "CONSULTOR EN LÍNEA - APOYO TÉCNICO", uni, f"GAML/RR.HH./C.L./AD/N°{n:03d}/{g}", n))
            if i % 3 == 0:
                n += 1
                filas.append(fila("CON-25220", "Rescision Contrato", ci, nombre, None, "2026-05-31", "CONCLUIDO", haber, None, "CONSULTOR EN LÍNEA - APOYO TÉCNICO", uni, "", n))
    # una fila anulada y una con complemento de C.I. (para probar el filtrado y el complemento)
    filas.append(fila("PER-PLA", "Alta", "9299999", "ANULADO PRUEBA UNO", "2025-03-01", "2025-12-31", "ANULADO", 3000, "ADMINISTRATIVO II", "REGISTRO ANULADO", "1", "ANULADO", n + 1))
    filas.append(fila("CON-25220", "Registro Contrato", "9200099-1S", "COMPLEMENTO PRUEBA DOS", "2026-02-02", "2026-04-30", "CONCLUIDO", 4000, None, "CONSULTOR CON COMPLEMENTO", "2", "GAML/RR.HH./C.L./N°999/2026", n + 2))
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "RAdpMemorandums"
    ws.append(["ENTIDAD.: 0000 - GOBIERNO AUTÓNOMO MUNICIPAL DE PRUEBA", *[None] * 9, "U.R.H.: 1 - URH - PRUEBA"])
    ws.append(CAB)
    for f in filas:
        ws.append(f)
    wb.save(salida)
    return len(filas)


if __name__ == "__main__":
    print(generar(sys.argv[1] if len(sys.argv) > 1 else "Reporte_Sigep_Personal_PRUEBA.xlsx"), "filas")
