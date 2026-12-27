"""Lógica de emisión de licencias (independiente de la interfaz). Firma Ed25519; formato SIIM1.<payload>.<firma>."""
import base64
import csv
import hashlib
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

PREFIX = "SIIM1"
RE_CODIGO = re.compile(r"[0-9A-F]{4}(-[0-9A-F]{4}){3}")


class LicError(Exception):
    pass


def b64e(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def vendor_dir() -> Path:
    env = os.environ.get("SIIM_VENDOR_DIR")
    if env:
        p = Path(env)
    elif os.name == "nt" and os.environ.get("APPDATA"):
        p = Path(os.environ["APPDATA"]) / "SIIM_Licencias"
    else:
        p = Path.home() / ".siim_vendor"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _priv_path() -> Path:
    return vendor_dir() / "license_private.pem"


def resource_pub_pem():
    """Clave pública que lleva incrustada la aplicación SIIM 2026 (si el emisor la trae incluida)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in (base / "siim" / "resources" / "license_pub.pem", base / "license_pub.pem"):
        if p.exists():
            return p.read_bytes()
    return None


def load_private():
    p = _priv_path()
    if not p.exists():
        return None
    return serialization.load_pem_private_key(p.read_bytes(), None)


def pub_pem(priv) -> bytes:
    return priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)


RAW = dict(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)


def _raw_pub(pem: bytes) -> bytes:
    """Bytes de la clave pública, sin depender de saltos de línea (LF/CRLF) ni espacios del archivo PEM."""
    return serialization.load_pem_public_key(pem).public_bytes(**RAW)


def fingerprint(priv=None, pem: bytes = None) -> str:
    if pem is not None:
        pem = serialization.load_pem_public_key(pem).public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    else:
        pem = pub_pem(priv)
    h = hashlib.sha256(pem).hexdigest().upper()[:16]
    return "-".join(h[i:i + 4] for i in range(0, 16, 4))


def clave_coincide_con_app(priv) -> bool:
    """True si la clave privada corresponde a la clave pública incrustada en SIIM 2026."""
    app = resource_pub_pem()
    try:
        return app is not None and _raw_pub(app) == priv.public_key().public_bytes(**RAW)
    except Exception:
        return False


def _pub_de(key_pem: bytes):
    try:
        k = serialization.load_pem_private_key(key_pem, None)
        return k, pub_pem(k)
    except Exception:
        return None, None


def buscar_clave_automatica():
    """Busca CLAVE_PRIVADA*.pem (o *.pem con clave privada) en la carpeta del programa, Descargas, Escritorio y Documentos.
    Devuelve la ruta de la que corresponde a SIIM 2026 (o la primera válida si el emisor no trae la clave pública)."""
    app = resource_pub_pem()
    home = Path.home()
    carpetas = [Path(sys.executable).parent if getattr(sys, "frozen", False) else Path.cwd(), Path.cwd(), home / "Downloads", home / "Descargas", home / "Desktop", home / "Escritorio",
                home / "Documents", home / "Documentos", home / "OneDrive" / "Desktop", home / "OneDrive" / "Escritorio", home / "OneDrive" / "Documentos"]
    vistos = set()
    for d in carpetas:
        try:
            if not d.exists() or d in vistos:
                continue
            vistos.add(d)
            for p in sorted(d.glob("*.pem")):
                k, pem = _pub_de(p.read_bytes())
                if k is not None and isinstance(k, Ed25519PrivateKey) and (app is None or _raw_pub(app) == _raw_pub(pem)):
                    return p
        except OSError:
            continue
    return None


def import_private(path):
    try:
        key = serialization.load_pem_private_key(Path(path).read_bytes(), None)
    except Exception:
        raise LicError("El archivo no es una clave privada válida de SIIM.")
    if not isinstance(key, Ed25519PrivateKey):
        raise LicError("La clave no es del tipo correcto (Ed25519).")
    _priv_path().write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    try:
        os.chmod(_priv_path(), 0o600)
    except OSError:
        pass
    return key


def generate_new():
    """Crea un par nuevo. ATENCIÓN: las apps ya instaladas con otra clave pública dejarán de aceptar licencias nuevas."""
    key = Ed25519PrivateKey.generate()
    _priv_path().write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (vendor_dir() / "license_public.pem").write_bytes(pub_pem(key))
    return key


def export_private(dest):
    Path(dest).write_bytes(_priv_path().read_bytes())


def emitir(priv, codigo, cliente, dias=None, vence=None, perpetua=False, universal=False, plan="COMPLETO", carpeta=None):
    cod = "*" if universal else (codigo or "").strip().upper()
    if not universal and not RE_CODIGO.fullmatch(cod):
        raise LicError("Código de instalación inválido. Debe tener el formato XXXX-XXXX-XXXX-XXXX (letras A‑F y números).")
    if not cliente.strip():
        raise LicError("Indique el nombre del cliente / municipio.")
    exp = None
    if perpetua:
        pass
    elif dias:
        exp = (date.today() + timedelta(days=int(dias))).isoformat()
    elif vence:
        exp = date.fromisoformat(str(vence)).isoformat()
        if exp < date.today().isoformat():
            raise LicError("La fecha de vencimiento ya pasó.")
    else:
        raise LicError("Indique la vigencia: días, fecha de vencimiento o perpetua.")
    if resource_pub_pem() is not None and not clave_coincide_con_app(priv):
        raise LicError("La clave de firma cargada NO corresponde a SIIM 2026: la licencia sería rechazada. Vaya a la pestaña «4. Clave de firma» e importe CLAVE_PRIVADA_SIIM_NO_COMPARTIR.pem (o use «Buscar clave automáticamente»).")
    payload = json.dumps(dict(cliente=cliente.strip(), maquina=cod, vence=exp, emitida=date.today().isoformat(), producto="SIIM2026", plan=plan, kid=fingerprint(priv)), sort_keys=True, ensure_ascii=False).encode()
    texto = f"{PREFIX}.{b64e(payload)}.{b64e(priv.sign(payload))}"
    carpeta = Path(carpeta) if carpeta else vendor_dir() / "licencias_emitidas"
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"licencia_{re.sub(r'[^A-Za-z0-9]+', '_', cliente.strip())}_{cod.replace('*', 'UNIVERSAL')}.siimlic"
    archivo = carpeta / nombre
    archivo.write_text(texto, encoding="utf-8")
    reg = vendor_dir() / "registro.csv"
    nuevo = not reg.exists()
    with open(reg, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha_emision", "cliente", "codigo", "vence", "plan", "archivo"])
        w.writerow([date.today().isoformat(), cliente.strip(), cod, exp or "perpetua", plan, str(archivo)])
    return texto, archivo


def registro():
    reg = vendor_dir() / "registro.csv"
    if not reg.exists():
        return []
    with open(reg, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))[::-1]


def verificar(texto, priv):
    try:
        pre, body, sig = texto.strip().split(".")
        if pre != PREFIX:
            raise ValueError
        priv.public_key().verify(b64d(sig), b64d(body))
        return json.loads(b64d(body))
    except Exception:
        raise LicError("La licencia NO es válida para esta clave (alterada o emitida con otra clave).")


# ---------------------------------------------------------------- clave incluida (cifrada con contraseña)
MAGIC = b"SIIMKEY1"


def _kdf(password: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return Scrypt(salt=salt, length=32, n=2 ** 17, r=8, p=1).derive(password.strip().upper().replace(" ", "").replace("-", "").encode())


def crear_paquete_clave(pem: bytes, password: str, destino) -> None:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, nonce = os.urandom(16), os.urandom(12)
    Path(destino).write_bytes(MAGIC + salt + nonce + AESGCM(_kdf(password, salt)).encrypt(nonce, pem, MAGIC))


def paquete_clave_path():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in (base / "licenciador" / "clave_cifrada.bin", Path(__file__).resolve().parent / "clave_cifrada.bin"):
        if p.exists():
            return p
    return None


def activar_clave_incluida(password: str):
    """Descifra la clave de firma incluida en el emisor con la contraseña del proveedor y la deja lista para usar."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    p = paquete_clave_path()
    if p is None:
        raise LicError("Este emisor no trae la clave incluida. Use «Importar clave privada…».")
    raw = p.read_bytes()
    try:
        pem = AESGCM(_kdf(password, raw[8:24])).decrypt(raw[24:36], raw[36:], MAGIC)
    except (InvalidTag, ValueError):
        raise LicError("Contraseña incorrecta.")
    _priv_path().write_bytes(pem)
    try:
        os.chmod(_priv_path(), 0o600)
    except OSError:
        pass
    return load_private()
