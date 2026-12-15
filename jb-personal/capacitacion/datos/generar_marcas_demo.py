"""Genera marcaciones FICTICIAS de noviembre de 2026 para el personal de demostración (formato .dat de reloj: id, fecha-hora, verificación, E/S)."""
import random, datetime as dt, pathlib
random.seed(7)
SAL = pathlib.Path(__file__).parent / "marcas_demo_nov2026.dat"
PERSONAS = {"9000001": {"tarde": {3, 10, 17}}, "9000002": {}, "9000003": {"falta": {5, 6, 18}}, "9004": {"tarde": {12}, "falta": {20}}}
lineas = []
d = dt.date(2026, 11, 1)
while d.month == 11:
    if d.weekday() < 5:
        for cod, o in PERSONAS.items():
            if d.day in o.get("falta", ()):
                continue
            tarde = d.day in o.get("tarde", ())
            def hm(h, m, dm=0):
                t = dt.datetime.combine(d, dt.time(h, m)) + dt.timedelta(minutes=dm, seconds=random.randint(0, 59))
                return t.strftime("%Y-%m-%d %H:%M:%S")
            e1 = hm(8, 0, random.randint(-12, -1) if not tarde else random.randint(28, 40))
            lineas += [f"{cod}\t{e1}\t1\t0\t0\t0", f"{cod}\t{hm(12, 0, random.randint(1, 6))}\t1\t1\t0\t0",
                       f"{cod}\t{hm(14, 30, random.randint(-10, -1))}\t1\t0\t0\t0", f"{cod}\t{hm(18, 30, random.randint(1, 8))}\t1\t1\t0\t0"]
    d += dt.timedelta(days=1)
SAL.write_text("\n".join(lineas) + "\n")
print(SAL, len(lineas))
