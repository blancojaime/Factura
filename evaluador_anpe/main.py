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
    from anpe.ui.app import main
    sys.exit(main())
