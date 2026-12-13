"""Punto de entrada: python main.py   (python main.py --selftest para el autodiagnóstico)"""
import sys
import traceback

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        # El .exe es de ventana (sin consola): el resultado se escribe también en autodiagnostico.txt
        try:
            from anpe.selftest import run
            rc = run()
            msg = "AUTODIAGNÓSTICO OK: cifrado, PDF, motor, Word y Excel funcionan."
        except Exception:
            rc, msg = 1, "AUTODIAGNÓSTICO FALLÓ:\n" + traceback.format_exc()
        print(msg)
        open("autodiagnostico.txt", "w", encoding="utf-8").write(msg + "\n")
        sys.exit(rc)
    try:
        from anpe.ui.app import main
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        # pythonw no tiene consola: dejar el error en un archivo y mostrarlo al usuario
        import os
        import pathlib
        detalle = traceback.format_exc()
        try:
            carpeta = pathlib.Path(os.environ.get("APPDATA", ".")) / "EvaluadorANPE"
            carpeta.mkdir(parents=True, exist_ok=True)
            ruta = carpeta / "error_inicio.log"
            ruta.write_text(detalle, encoding="utf-8")
        except Exception:
            ruta = "(no se pudo escribir el registro)"
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"No se pudo iniciar Evaluador ANPE.\n\n{detalle[-700:]}\n\nDetalle completo en:\n{ruta}", "Evaluador ANPE", 0x10)
        except Exception:
            pass
        sys.exit(1)
