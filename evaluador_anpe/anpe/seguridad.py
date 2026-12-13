"""Usuarios, roles, contraseñas (PBKDF2-HMAC-SHA256), permisos y bitácora de auditoría."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
from datetime import datetime, timedelta

from .db.securedb import SecureDB

ITERACIONES = 600_000
MAX_INTENTOS = 5
BLOQUEO_MIN = 10

ROLES = {"ADMIN": "Administrador", "RESPONSABLE": "Responsable de Evaluación", "COMISION": "Comisión de Calificación"}

# Separación de funciones: el administrador gestiona usuarios/auditoría; no evalúa ni firma informes.
PERMISOS = {
    "ADMIN": {"proceso.ver", "usuarios", "bitacora", "respaldo"},
    "RESPONSABLE": {"proceso.ver", "proceso.crear", "proceso.editar", "evaluar", "decidir", "informe", "bitacora.propia"},
    "COMISION": {"proceso.ver", "proceso.editar", "evaluar", "informe.borrador"},
}


class AccesoDenegado(Exception):
    pass


class AuthError(Exception):
    pass


def hash_pwd(pwd: str, salt: bytes, it: int = ITERACIONES) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", pwd.encode("utf-8"), salt, it, dklen=32)


def validar_politica(pwd: str):
    if len(pwd) < 8 or not re.search(r"[A-Za-z]", pwd) or not re.search(r"\d", pwd):
        raise ValueError("La contraseña debe tener al menos 8 caracteres, con letras y números.")


class Usuario:
    def __init__(self, id, usuario, nombre, rol, cargo=""):
        self.id, self.usuario, self.nombre, self.rol, self.cargo = id, usuario, nombre, rol, cargo

    def puede(self, permiso: str) -> bool:
        return permiso in PERMISOS.get(self.rol, set())

    def exigir(self, permiso: str):
        if not self.puede(permiso):
            raise AccesoDenegado(f"El rol «{ROLES.get(self.rol, self.rol)}» no tiene permiso para: {permiso}")


class Bitacora:
    def __init__(self, db: SecureDB):
        self.db = db

    def registrar(self, usuario: str, accion: str, entidad: str = "", entidad_id=None, detalle: str = ""):
        prev = self.db.one("SELECT hash FROM bitacora ORDER BY id DESC LIMIT 1")
        hprev = prev["hash"] if prev else "0" * 64
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        payload = "|".join([hprev, fecha, usuario, accion, entidad, str(entidad_id or ""), detalle])
        h = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        self.db.execute(
            "INSERT INTO bitacora(fecha,usuario,accion,entidad,entidad_id,detalle,hash_prev,hash) VALUES (?,?,?,?,?,?,?,?)",
            (fecha, usuario, accion, entidad, entidad_id, detalle, hprev, h))

    def verificar_cadena(self) -> tuple:
        """(íntegra?, id del primer registro alterado)"""
        prev = "0" * 64
        for r in self.db.query("SELECT * FROM bitacora ORDER BY id"):
            payload = "|".join([prev, r["fecha"], r["usuario"], r["accion"], r["entidad"] or "", str(r["entidad_id"] or ""), r["detalle"] or ""])
            if r["hash_prev"] != prev or hashlib.sha256(payload.encode("utf-8")).hexdigest() != r["hash"]:
                return False, r["id"]
            prev = r["hash"]
        return True, None

    def listar(self, limite=500, usuario=None) -> list:
        if usuario:
            return self.db.query("SELECT * FROM bitacora WHERE usuario=? ORDER BY id DESC LIMIT ?", (usuario, limite))
        return self.db.query("SELECT * FROM bitacora ORDER BY id DESC LIMIT ?", (limite,))


class Usuarios:
    def __init__(self, db: SecureDB, bitacora: Bitacora):
        self.db, self.bit = db, bitacora

    def hay_usuarios(self) -> bool:
        return bool(self.db.one("SELECT 1 x FROM usuarios LIMIT 1"))

    def crear(self, usuario: str, nombre: str, rol: str, pwd: str, cargo: str = "", por: str = "sistema") -> int:
        if rol not in ROLES:
            raise ValueError("Rol inválido")
        validar_politica(pwd)
        usuario = usuario.strip().lower()
        if not re.fullmatch(r"[a-z0-9_.-]{3,32}", usuario):
            raise ValueError("Usuario: 3-32 caracteres (letras, números, . _ -)")
        salt = os.urandom(16)
        uid = self.db.execute(
            "INSERT INTO usuarios(usuario,nombre,cargo,rol,pwd_hash,salt,iteraciones) VALUES (?,?,?,?,?,?,?)",
            (usuario, nombre.strip(), cargo, rol, hash_pwd(pwd, salt), salt, ITERACIONES))
        self.bit.registrar(por, "USUARIO_CREADO", "usuarios", uid, f"{usuario} ({rol})")
        self.db.flush()
        return uid

    def autenticar(self, usuario: str, pwd: str) -> Usuario:
        u = self.db.one("SELECT * FROM usuarios WHERE usuario=?", (usuario.strip().lower(),))
        ahora = datetime.now()
        if not u or not u["activo"]:
            hash_pwd(pwd, b"0" * 16)  # tiempo constante aproximado
            self.bit.registrar(usuario or "?", "LOGIN_FALLIDO", detalle="usuario inexistente/inactivo")
            raise AuthError("Usuario o contraseña incorrectos.")
        if u["bloqueado_hasta"] and datetime.fromisoformat(u["bloqueado_hasta"]) > ahora:
            raise AuthError(f"Usuario bloqueado hasta {u['bloqueado_hasta'][11:16]} por intentos fallidos.")
        ok = hmac.compare_digest(hash_pwd(pwd, u["salt"], u["iteraciones"]), u["pwd_hash"])
        if not ok:
            n = u["intentos_fallidos"] + 1
            bloq = (ahora + timedelta(minutes=BLOQUEO_MIN)).isoformat(timespec="seconds") if n >= MAX_INTENTOS else None
            self.db.execute("UPDATE usuarios SET intentos_fallidos=?, bloqueado_hasta=? WHERE id=?", (0 if bloq else n, bloq, u["id"]))
            self.bit.registrar(u["usuario"], "LOGIN_FALLIDO", "usuarios", u["id"], "bloqueado" if bloq else f"intento {n}")
            self.db.flush()
            raise AuthError("Usuario o contraseña incorrectos.")
        self.db.execute("UPDATE usuarios SET intentos_fallidos=0, bloqueado_hasta=NULL WHERE id=?", (u["id"],))
        self.bit.registrar(u["usuario"], "LOGIN", "usuarios", u["id"])
        self.db.flush()
        return Usuario(u["id"], u["usuario"], u["nombre"], u["rol"], u["cargo"])

    def cambiar_password(self, usuario: str, nueva: str, por: str):
        validar_politica(nueva)
        salt = os.urandom(16)
        self.db.execute("UPDATE usuarios SET pwd_hash=?, salt=?, iteraciones=?, intentos_fallidos=0, bloqueado_hasta=NULL WHERE usuario=?",
                        (hash_pwd(nueva, salt), salt, ITERACIONES, usuario))
        self.bit.registrar(por, "PASSWORD_CAMBIADA", "usuarios", detalle=usuario)
        self.db.flush()

    def activar(self, usuario: str, activo: bool, por: str):
        if not activo and self.db.one("SELECT COUNT(*) n FROM usuarios WHERE rol='ADMIN' AND activo=1 AND usuario<>?", (usuario,))["n"] == 0:
            raise ValueError("Debe quedar al menos un administrador activo.")
        self.db.execute("UPDATE usuarios SET activo=? WHERE usuario=?", (1 if activo else 0, usuario))
        self.bit.registrar(por, "USUARIO_ACTIVADO" if activo else "USUARIO_DESACTIVADO", "usuarios", detalle=usuario)
        self.db.flush()

    def listar(self) -> list:
        return self.db.query("SELECT id,usuario,nombre,cargo,rol,activo,creado FROM usuarios ORDER BY usuario")
