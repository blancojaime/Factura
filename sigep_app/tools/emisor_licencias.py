"""Emisor de licencias de JB Reportes SIGEP (uso EXCLUSIVO del proveedor; no se distribuye con el instalador).

  python tools/emisor_licencias.py init   --dir llaves_privadas        # crea el par de llaves (una sola vez)
  python tools/emisor_licencias.py emitir --privada JB_clave_privada.key --cliente "GAM Laja" --maquina 1A2B-3C4D-5E6F-7A8B --vence 2027-12-31
  python tools/emisor_licencias.py verificar --clave JB1-...  [--maquina ID]

--maquina *   : licencia no atada a un equipo.   --vence omitido: licencia perpetua.
Si ejecuta 'init' debe pegar la llave pública mostrada en app/licencia.py (PUBLIC_KEY_B64) y recompilar el instalador.
"""
import argparse
import base64
import json
import sys
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def b64e(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")


def comprobar_llave(privada: str) -> str | None:
    """Devuelve None si la llave privada corresponde a la aplicación (su pública coincide con la incluida en el programa);
    si no, un texto explicando el problema. Evita emitir licencias que luego la aplicación rechazaría."""
    try:
        k = Ed25519PrivateKey.from_private_bytes(base64.b64decode(Path(privada).read_text().strip()))
    except Exception:  # noqa: BLE001
        return "El archivo no es una llave privada válida de JB Reportes SIGEP."
    from app import licencia
    pub = base64.b64encode(k.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)).decode()
    if pub != licencia.PUBLIC_KEY_B64:
        return "Esta llave privada NO corresponde a la versión de la aplicación (las licencias emitidas serían rechazadas). Use la llave original JB_clave_privada."
    return None


def emitir_licencia(privada: str, cliente: str, maquina: str, vence: str | None = None, entidad: str | None = None, salida: str | None = None) -> tuple[str, Path]:
    """Firma una licencia y la guarda en un archivo .jbkey; además la anota en 'licencias_emitidas.csv' junto a la llave privada."""
    import csv
    k = Ed25519PrivateKey.from_private_bytes(base64.b64decode(Path(privada).read_text().strip()))
    if vence:
        date.fromisoformat(vence)
    maquina = maquina.strip().upper()
    if maquina != "*" and len(maquina.replace("-", "")) != 16:
        raise ValueError("El ID de equipo debe tener el formato XXXX-XXXX-XXXX-XXXX (o * para una licencia no atada a un equipo).")
    datos = {"v": 1, "cliente": cliente, "entidad": entidad or cliente, "emitida": date.today().isoformat(), "vence": vence or None, "maquina": maquina}
    db = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    clave = "JB1-" + b64e(db) + "." + b64e(k.sign(db))
    out = Path(salida or Path(privada).parent / f"licencia_{cliente.replace(' ', '_')}_{date.today():%Y%m%d}.jbkey")
    out.write_text(clave + "\n", encoding="utf-8")
    reg = Path(privada).parent / "licencias_emitidas.csv"
    nuevo = not reg.exists()
    with open(reg, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha_emision", "cliente", "entidad", "id_equipo", "vence", "archivo"])
        w.writerow([datos["emitida"], cliente, datos["entidad"], maquina, vence or "perpetua", out.name])
    return clave, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("init"); a.add_argument("--dir", default="llaves_privadas")
    e = sp.add_parser("emitir"); e.add_argument("--privada", required=True); e.add_argument("--cliente", required=True)
    e.add_argument("--maquina", required=True); e.add_argument("--vence"); e.add_argument("--entidad"); e.add_argument("--salida")
    v = sp.add_parser("verificar"); v.add_argument("--clave", required=True); v.add_argument("--maquina")
    x = ap.parse_args()
    if x.cmd == "init":
        k = Ed25519PrivateKey.generate()
        d = Path(x.dir); d.mkdir(parents=True, exist_ok=True)
        (d / "JB_clave_privada.key").write_text(base64.b64encode(k.private_bytes(ser.Encoding.Raw, ser.PrivateFormat.Raw, ser.NoEncryption())).decode() + "\n")
        pub = base64.b64encode(k.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)).decode()
        print("Llave privada guardada en", d / "JB_clave_privada.key", "(NO la comparta ni la suba a GitHub)")
        print("PUBLIC_KEY_B64 =", pub)
    elif x.cmd == "emitir":
        clave, out = emitir_licencia(x.privada, x.cliente, x.maquina, x.vence, x.entidad, x.salida)
        print(clave); print("\nArchivo:", out)
    else:
        from app import licencia
        r = licencia.verificar_clave(x.clave, mid=(x.maquina or licencia.machine_id()).upper())
        print(r.modo.upper(), "-", r.mensaje); print(r.datos)


if __name__ == "__main__":
    main()
