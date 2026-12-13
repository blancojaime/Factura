"""SQLite cifrado en reposo.

El archivo ``.anpedb`` es:  MAGIC | salt(16) | nonce(12) | AES-256-GCM(sqlite serializado)
La clave se deriva de la «clave de la base de datos» con scrypt. La base se opera
en memoria (``sqlite3.deserialize``) y se persiste de forma atómica con ``flush()``.
Sin dependencias nativas (no requiere SQLCipher), funciona igual en Windows.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
from contextlib import contextmanager
from importlib import resources
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"ANPEDB01"


class ClaveIncorrecta(Exception):
    pass


def _derivar(clave: str, salt: bytes) -> bytes:
    return hashlib.scrypt(clave.encode("utf-8"), salt=salt, n=2 ** 15, r=8, p=1, dklen=32, maxmem=128 * 1024 * 1024)


def _schema() -> str:
    return (Path(__file__).with_name("schema.sql")).read_text(encoding="utf-8")


class SecureDB:
    def __init__(self, ruta: str | os.PathLike, clave: str, crear: bool = False):
        self.ruta = Path(ruta)
        self._clave = clave
        if crear:
            if self.ruta.exists():
                raise FileExistsError(f"Ya existe {self.ruta}")
            self._salt = os.urandom(16)
            self._key = _derivar(clave, self._salt)
            self.con = self._nueva_conexion()
            self.con.executescript(_schema())
            self.flush()
        else:
            raw = self.ruta.read_bytes()
            if raw[: len(MAGIC)] != MAGIC:
                raise ValueError("El archivo no es una base de datos del Evaluador ANPE.")
            self._salt = raw[8:24]
            nonce, ct = raw[24:36], raw[36:]
            self._key = _derivar(clave, self._salt)
            try:
                datos = AESGCM(self._key).decrypt(nonce, ct, MAGIC + self._salt)
            except InvalidTag as e:
                raise ClaveIncorrecta("Clave de base de datos incorrecta o archivo alterado.") from e
            shutil.copyfile(self.ruta, str(self.ruta) + ".bak")  # respaldo de la última sesión
            self.con = self._nueva_conexion()
            self.con.deserialize(datos)
            self.con.execute("PRAGMA foreign_keys = ON")
            self.con.executescript(_schema())  # migraciones idempotentes (CREATE IF NOT EXISTS)
        self._profundidad = 0

    @staticmethod
    def _nueva_conexion():
        con = sqlite3.connect(":memory:", check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    # ---------------------------------------------------------- persistencia
    def flush(self):
        datos = self.con.serialize()
        nonce = os.urandom(12)
        ct = AESGCM(self._key).encrypt(nonce, datos, MAGIC + self._salt)
        tmp = self.ruta.with_suffix(self.ruta.suffix + ".tmp")
        tmp.write_bytes(MAGIC + self._salt + nonce + ct)
        os.replace(tmp, self.ruta)

    def cambiar_clave(self, nueva: str):
        self._salt = os.urandom(16)
        self._key = _derivar(nueva, self._salt)
        self.flush()

    def close(self):
        try:
            self.flush()
        finally:
            self.con.close()

    # ---------------------------------------------------------- API de consulta
    def query(self, sql: str, params=()) -> list:
        return [dict(r) for r in self.con.execute(sql, params).fetchall()]

    def one(self, sql: str, params=()):
        r = self.con.execute(sql, params).fetchone()
        return dict(r) if r else None

    def execute(self, sql: str, params=()) -> int:
        cur = self.con.execute(sql, params)
        if self._profundidad == 0:
            self.con.commit()
        return cur.lastrowid

    @contextmanager
    def transaccion(self, persistir: bool = True):
        """Agrupa escrituras: todo o nada. Al salir con éxito persiste cifrado."""
        self._profundidad += 1
        try:
            yield self
            if self._profundidad == 1:
                self.con.commit()
        except Exception:
            if self._profundidad == 1:
                self.con.rollback()
            raise
        finally:
            self._profundidad -= 1
        if self._profundidad == 0 and persistir:
            self.flush()
