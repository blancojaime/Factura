"""JB Reportes SIGEP · punto de entrada.

  python main.py                 -> abre la aplicación de escritorio
  python main.py --cli ...       -> procesa sin interfaz (útil para pruebas/automatización)
"""
from __future__ import annotations

import argparse
import sys


def cli(argv):
    for st in (sys.stdout, sys.stderr):                       # consolas Windows sin UTF-8: no fallar por tildes/flechas
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    if "--planillas-dir" in argv:                              # módulo independiente: normalización de planillas salariales
        ap = argparse.ArgumentParser(prog="JBReportesSIGEP --cli --planillas-dir")
        ap.add_argument("--cli", action="store_true"); ap.add_argument("--planillas-dir", required=True, help="Carpeta con los Excel de planillas salariales")
        ap.add_argument("--r7", help="Reporte 7 (Excel) para agregar la denominación de la apertura programática")
        ap.add_argument("--salida", required=True); ap.add_argument("--db"); ap.add_argument("--gestion", type=int)
        ap.add_argument("--recursivo", action="store_true", help="Incluir subcarpetas")
        a = ap.parse_args(argv)
        from app import licencia
        est = licencia.estado()
        if not est.ok:
            sys.exit("Licencia: " + est.mensaje)
        print("Licencia:", est.mensaje)
        from app.database.db import Database
        from app.service import Servicio
        sv = Servicio(Database(a.db) if a.db else Database())
        out, _ = sv.normalizar_planillas(a.planillas_dir, a.salida, a.r7, a.gestion, a.recursivo, log=print)
        print("\nArchivo generado:\n  ", out)
        return
    ap = argparse.ArgumentParser(prog="JBReportesSIGEP --cli")
    ap.add_argument("--cli", action="store_true")
    ap.add_argument("--r1", required=True); ap.add_argument("--r7"); ap.add_argument("--r8", help="Reporte 8 Cheques (Excel, opcional)"); ap.add_argument("--r9", required=True)
    ap.add_argument("--r10", required=True); ap.add_argument("--ctrl")
    ap.add_argument("--corte", required=True, help="Fecha de corte AAAA-MM-DD")
    ap.add_argument("--salida", required=True); ap.add_argument("--db")
    ap.add_argument("--entidad"); ap.add_argument("--sin-informes", action="store_true")
    ap.add_argument("--detalle-completo", action="store_true", help="Incluye todas las filas de las tablas detalladas en Word/PDF")
    ap.add_argument("--libretas", help="Excel de libretas (Nº libreta + denominación) a importar antes de procesar")
    ap.add_argument("--fuentes", help="Excel de fuentes (código + denominación)")
    ap.add_argument("--organismos", help="Excel de organismos financiadores (código + denominación)")
    ap.add_argument("--fuentes-organismos", help="Excel con 4 columnas: fuente (cód., denom.) y organismo (cód., denom.)")
    ap.add_argument("--programas", help="Excel de programas presupuestarios (código + denominación) a importar antes de procesar")
    a = ap.parse_args(argv)
    from app import licencia
    est = licencia.estado()
    if not est.ok:
        sys.exit("Licencia: " + est.mensaje)
    print("Licencia:", est.mensaje)
    from app.database.db import Database
    from app.service import Servicio
    db = Database(a.db) if a.db else Database()
    if a.entidad:
        db.save_entidad(nombre=a.entidad)
    sv = Servicio(db)
    if a.libretas:
        n, errs = db.import_libretas_excel(a.libretas); print(f"Libretas importadas: {n}", errs or "")
    if a.fuentes:
        print("Fuentes importadas:", db.import_catalogo_excel("catalogo_fuente", a.fuentes))
    if a.organismos:
        print("Organismos importados:", db.import_catalogo_excel("catalogo_organismo", a.organismos))
    if a.fuentes_organismos:
        print("Fuentes y organismos importados:", db.import_fuentes_organismos_excel(a.fuentes_organismos))
    if a.programas:
        n, errs = db.import_programas_excel(a.programas); print(f"Programas importados: {n}", errs or "")
    res = sv.procesar({"R1": a.r1, "R7": a.r7, "R8": a.r8, "R9": a.r9, "R10": a.r10, "CTRL": a.ctrl}, a.corte,
                      progress=lambda f, m: print(f"[{f * 100:5.1f}%] {m}"), log=print)
    files = sv.exportar_tablas_planas(res, a.salida)
    if not a.sin_informes:
        files += sv.generar_informes(res, a.salida, completo=a.detalle_completo)
    print("\nArchivos generados:")
    for f in files:
        print("  ", f)


def selftest(gui: bool = False):
    """Autodiagnóstico: verifica que la BD, los motores y los generadores (Excel/Word/PDF/gráficos) funcionan con datos sintéticos.
    Útil después de compilar el .exe:  JBReportesSIGEP.exe --selftest"""
    import tempfile
    from pathlib import Path

    import pandas as pd
    from app.database.db import Database
    from app.etl.merge import consolidar_ejecucion
    from app.reports import charts, excel_out, indicadores, informe, pdf_report, word_report
    tmp = Path(tempfile.mkdtemp(prefix="sigep_selftest_"))
    db = Database(tmp / "t.db")
    r1 = pd.DataFrame({"entidad": ["1"] * 3, "da": ["1"] * 3, "ue": ["1"] * 3, "cat_prg": ["000.0.001", "000.0.001", "001.0.001"], "fte": ["20", "41", "41"],
                       "org": ["210", "113", "113"], "objeto": ["2.1.2", "3.9.5", "1.1.1"], "desc_objeto": ["Energía", "Útiles", "Haberes"],
                       "pres_inicial": [100.0, 50, 10], "mod_aprobadas": [0.0, 0, 0], "pres_vigente": [100.0, 50, 10], "preventivo": [80.0, 40, 5], "compromiso": [70.0, 30, 5],
                       "devengado": [60.0, 25, 5], "pagado": [50.0, 25, 5], "saldo_por_pagar": [10.0, 0, 0], "porcentaje": [60.0, 50, 50], "saldo_devengar": [40.0, 25, 5]})
    r7 = pd.DataFrame({"cat_prg": ["000.0.001", "001.0.001"], "desc_cat_prg": ["FUNCIONAMIENTO", "CONCEJO"]})
    ej = consolidar_ejecucion(r1, r7)
    ind = indicadores.calcular(ej.df, None, "2026-03-31", 2026)
    imgs = charts.generar_todos(ind, tmp / "g")
    portada, bl = informe.construir(ind, db.get_entidad(), imgs)
    outs = [word_report.generar_docx(tmp / "i.docx", portada, bl), pdf_report.generar_pdf(tmp / "i.pdf", portada, bl),
            excel_out.write_flat(tmp / "p.xlsx", ej.df, excel_out.SPEC_EJECUCION), excel_out.write_anexos(tmp / "a.xlsx", ind, {"nombre": "Prueba"})]
    assert all(o.stat().st_size > 1000 for o in outs)
    if gui:
        from app.ui.main_window import App
        app = App(db)
        app.update()
        app.destroy()
    print("SELFTEST OK ·", ", ".join(o.name for o in outs), "· GUI" if gui else "")


if __name__ == "__main__":
    if "--selftest-ui" in sys.argv:
        from app.ui.main_window import run
        sys.exit(0 if run(selftest_ui=True) else 1)
    elif "--selftest" in sys.argv:
        selftest("--gui" in sys.argv)
    elif "--cli" in sys.argv:
        cli(sys.argv[1:])
    else:
        from app.ui.main_window import run
        run()
