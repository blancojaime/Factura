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
        k = Ed25519PrivateKey.from_private_bytes(base64.b64decode(Path(x.privada).read_text().strip()))
        if x.vence:
            date.fromisoformat(x.vence)
        datos = {"v": 1, "cliente": x.cliente, "entidad": x.entidad or x.cliente, "emitida": date.today().isoformat(), "vence": x.vence, "maquina": x.maquina.upper()}
        db = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        clave = "JB1-" + b64e(db) + "." + b64e(k.sign(db))
        out = Path(x.salida or f"licencia_{x.cliente.replace(' ', '_')}.jbkey")
        out.write_text(clave + "\n", encoding="utf-8")
        print(clave); print("\nArchivo:", out)
    else:
        from app import licencia
        r = licencia.verificar_clave(x.clave, mid=(x.maquina or licencia.machine_id()).upper())
        print(r.modo.upper(), "-", r.mensaje); print(r.datos)


if __name__ == "__main__":
    main()
