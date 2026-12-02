"""Normalización de claves de cruce (categoría programática, C-31, partidas)."""
from __future__ import annotations

import re

SEP = "."


def norm_cat_prg(value) -> str | None:
    """' 000 0  001' | '000.0.001' | '00000001' -> '000.0.001' (programa.proyecto.actividad, sin ceros espurios)."""
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() == "nan":
        return None
    nums = re.findall(r"\d+", s)
    if len(nums) >= 3:
        prog, proy, act = nums[0], nums[1], nums[2]
    elif len(nums) == 1 and len(nums[0]) >= 7:
        d = nums[0]
        prog, proy, act = d[:3], d[3:-3], d[-3:]
    else:
        return None
    return cat_prg_from_parts(prog, proy, act)


def cat_prg_from_parts(prog, proy, act) -> str | None:
    try:
        return f"{int(str(prog).strip()):03d}{SEP}{int(str(proy).strip() or 0)}{SEP}{int(str(act).strip()):03d}"
    except (ValueError, TypeError):
        return None


def clave_c31(prev, com, dev, pag, sec, sip=0) -> str:
    """Clave única C-31 con la estructura SIGEP: Nº Prev.Nº Com.Nº Dev.Nº Pag.Nº Sec.Nº SIP (ej. 113.1.1.1.0.0)."""
    def i(x):
        try:
            return str(int(float(x)))
        except (TypeError, ValueError):
            return "0"
    return SEP.join(i(x) for x in (prev, com, dev, pag, sec, sip))


def norm_cbte(value) -> tuple[str | None, str]:
    """Normaliza 'Nro. Cbte.' del Reporte 10. Devuelve (clave, tipo):
    - 6 partes  -> ('113.1.1.1.0.0', 'C31')
    - 2 partes  -> ('132.0', 'PLANILLA')  (comprobante de planilla; se cruza por Nro. Pago)
    - otro      -> (texto limpio, 'OTRO')"""
    if value is None:
        return None, "OTRO"
    s = re.sub(r"\s+", "", str(value))
    if not s:
        return None, "OTRO"
    parts = s.split(SEP)
    if not all(p.isdigit() for p in parts):
        return s, "OTRO"
    parts = [str(int(p)) for p in parts]
    if len(parts) == 6:
        return SEP.join(parts), "C31"
    if len(parts) == 5:
        return SEP.join(parts + ["0"]), "C31"
    if len(parts) == 2:
        return SEP.join(parts), "PLANILLA"
    return SEP.join(parts), "OTRO"


def norm_id(value) -> str | None:
    """Número de pago/documento: solo dígitos sin ceros a la izquierda; conserva texto si trae letras."""
    if value is None:
        return None
    s = re.sub(r"\s+", "", str(value))
    if not s or s.lower() == "nan":
        return None
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return s.lstrip("0") or "0" if s.isdigit() else s


def grupo_gasto(obj) -> str | None:
    if obj is None:
        return None
    s = str(obj).strip()
    return s[0] if s and s[0].isdigit() else None
