"""Licenciamiento por llave externa firmada (Ed25519) para JB Reportes SIGEP.

* La aplicación solo contiene la llave PÚBLICA (puede verse; no sirve para emitir licencias).
* La llave PRIVADA la conserva únicamente el proveedor (tools/emisor_licencias.py) y firma cada licencia.
* La licencia es una cadena 'JB1-<datos>.<firma>' (o un archivo .jbkey) atada al ID del equipo, con entidad y vencimiento.
* Sin licencia, la app corre en modo de prueba de 15 días.
Límites: es un control de uso razonable offline; no impide que alguien con conocimientos modifique el programa.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sys
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from app import config

PUBLIC_KEY_B64 = "z2JEtGw0ut9CiF9BDlUHCySdh4OJts1Ea4KFo9knJtA="
PREFIX = "JB1-"
TRIAL_DAYS = 15


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def machine_id() -> str:
    """ID estable del equipo (MachineGuid de Windows / machine-id de Linux), mostrado como XXXX-XXXX-XXXX-XXXX."""
    raw = ""
    try:
        if sys.platform.startswith("win"):
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                raw = winreg.QueryValueEx(k, "MachineGuid")[0]
        else:
            for p in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                if Path(p).exists():
                    raw = Path(p).read_text().strip(); break
    except Exception:  # noqa: BLE001
        raw = ""
    if not raw:
        raw = f"{uuid.getnode():x}"
    h = hashlib.sha256(("JB-SIGEP|" + raw).encode()).hexdigest().upper()[:16]
    return "-".join(h[i:i + 4] for i in range(0, 16, 4))


@dataclass
class Estado:
    ok: bool
    modo: str                       # licenciada | prueba | vencida | invalida | sin_licencia
    mensaje: str
    datos: dict = field(default_factory=dict)
    dias_restantes: int | None = None


def _pub():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    return Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64))


def verificar_clave(clave: str, hoy: date | None = None, mid: str | None = None) -> Estado:
    """Valida firma, equipo y vigencia de una llave."""
    hoy = hoy or date.today()
    mid = mid or machine_id()
    c = "".join((clave or "").split())
    if not c.startswith(PREFIX) or "." not in c:
        return Estado(False, "invalida", "Formato de llave no reconocido (debe iniciar con JB1-).")
    try:
        datos_b, firma_b = (_b64d(x) for x in c[len(PREFIX):].split(".", 1))
        _pub().verify(firma_b, datos_b)
    except Exception:  # noqa: BLE001
        return Estado(False, "invalida", "La llave no es auténtica (firma inválida o texto incompleto).")
    d = json.loads(datos_b.decode("utf-8"))
    if d.get("maquina") not in ("*", mid):
        return Estado(False, "invalida", "Esta llave fue emitida para otro equipo.", d)
    venc = d.get("vence")
    if venc:
        dias = (date.fromisoformat(venc) - hoy).days
        if dias < 0:
            return Estado(False, "vencida", f"La licencia venció el {venc}.", d, dias)
        return Estado(True, "licenciada", f"Licenciada a {d.get('entidad', '')} · vence el {venc} ({dias} días)", d, dias)
    return Estado(True, "licenciada", f"Licenciada a {d.get('entidad', '')} · perpetua", d, None)


def _dir() -> Path:
    return config.data_dir()


def _hmac(texto: str) -> str:
    return hmac.new(("JB|" + machine_id()).encode(), texto.encode(), hashlib.sha256).hexdigest()[:16]


def _no_retroceso(hoy: date) -> bool:
    """Detecta retroceso del reloj del sistema (guarda la mayor fecha vista)."""
    f = _dir() / ".jb_seen"
    try:
        if f.exists():
            fecha, sello = f.read_text().split("|")
            if sello == _hmac(fecha) and hoy < date.fromisoformat(fecha) - timedelta(days=1):
                return False
            hoy = max(hoy, date.fromisoformat(fecha)) if sello == _hmac(fecha) else hoy
        f.write_text(f"{hoy.isoformat()}|{_hmac(hoy.isoformat())}")
    except Exception:  # noqa: BLE001
        pass
    return True


def _prueba(hoy: date) -> Estado:
    f = _dir() / ".jb_trial"
    try:
        if f.exists():
            ini, sello = f.read_text().split("|")
            if sello != _hmac(ini):
                return Estado(False, "sin_licencia", "El período de prueba fue alterado. Active una licencia.")
        else:
            ini = hoy.isoformat(); f.write_text(f"{ini}|{_hmac(ini)}")
        dias = TRIAL_DAYS - (hoy - date.fromisoformat(ini)).days
    except Exception:  # noqa: BLE001
        return Estado(False, "sin_licencia", "No se pudo verificar el período de prueba.")
    if dias < 0:
        return Estado(False, "sin_licencia", f"El período de prueba de {TRIAL_DAYS} días terminó. Active una licencia.")
    return Estado(True, "prueba", f"Modo de prueba: {dias} días restantes", {}, dias)


def licencia_guardada() -> str | None:
    f = _dir() / "licencia.jbkey"
    return f.read_text(encoding="utf-8").strip() if f.exists() else None


def estado(hoy: date | None = None) -> Estado:
    """Estado actual: licencia guardada válida > prueba vigente > bloqueado."""
    hoy = hoy or date.today()
    if not _no_retroceso(hoy):
        return Estado(False, "invalida", "Se detectó que la fecha del equipo fue retrocedida. Corrija la fecha del sistema.")
    k = licencia_guardada()
    if k:
        e = verificar_clave(k, hoy)
        if e.ok:
            return e
        if e.modo == "vencida":
            return e
    return _prueba(hoy)


def activar(clave: str) -> Estado:
    """Valida y guarda la llave (texto o contenido de un .jbkey)."""
    e = verificar_clave(clave)
    if e.ok:
        (_dir() / "licencia.jbkey").write_text("".join(clave.split()), encoding="utf-8")
    return e
