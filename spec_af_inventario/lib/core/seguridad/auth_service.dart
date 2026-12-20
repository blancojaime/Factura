import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:sqflite/sqflite.dart';

import '../db/app_database.dart';

const kRolAdmin = 'ADMIN';
const kRolInventariador = 'INVENTARIADOR';
const kRolAlmacen = 'ALMACEN';
const kRoles = [kRolAdmin, kRolInventariador, kRolAlmacen];

String nombreRol(String rol) => switch (rol) {
      kRolAdmin => 'Administrador',
      kRolInventariador => 'Inventariador',
      kRolAlmacen => 'Unidad de Activos Fijos',
      _ => rol,
    };

class Usuario {
  final int id;
  final String usuario;
  final String nombre;
  final String? cargo;
  final String rol;
  final bool activo;
  const Usuario({required this.id, required this.usuario, required this.nombre, this.cargo, required this.rol, this.activo = true});

  bool get esAdmin => rol == kRolAdmin;

  /// Módulos de inventario/codificación (empresa inventariadora).
  bool get veInventario => rol == kRolAdmin || rol == kRolInventariador;

  /// Módulo de recepción y almacén (Unidad de Activos Fijos de la entidad).
  bool get veAlmacen => rol == kRolAdmin || rol == kRolAlmacen;

  factory Usuario.fromMap(Map<String, Object?> m) => Usuario(
        id: m['id_usuario'] as int,
        usuario: m['usuario'] as String,
        nombre: m['nombre'] as String,
        cargo: m['cargo'] as String?,
        rol: m['rol'] as String,
        activo: (m['activo'] as num?) != 0,
      );
}

class AuthException implements Exception {
  final String mensaje;
  AuthException(this.mensaje);
  @override
  String toString() => mensaje;
}

/// Usuarios y contraseñas locales (offline). La contraseña nunca se guarda: solo un hash con sal.
class AuthService {
  AuthService(this._adb);
  final AppDatabase _adb;

  Future<Database> get _db => _adb.db;
  static final _rnd = Random.secure();
  static const _iteraciones = 20000;

  static String nuevaSal() => base64UrlEncode(List.generate(16, (_) => _rnd.nextInt(256)));

  /// Hash iterado (SHA-256) con sal.
  static String hashClave(String clave, String sal, {int iteraciones = _iteraciones}) {
    final s = utf8.encode(sal);
    var h = sha256.convert([...s, ...utf8.encode(clave)]).bytes;
    for (var i = 0; i < iteraciones; i++) {
      h = sha256.convert([...h, ...s, ...utf8.encode(clave)]).bytes;
    }
    return base64UrlEncode(h);
  }

  static String? validarUsuario(String u) {
    if (!RegExp(r'^[A-Za-z0-9._-]{3,20}$').hasMatch(u.trim())) {
      return 'Usuario: 3 a 20 caracteres (letras, números, punto, guion).';
    }
    return null;
  }

  static String? validarClave(String c) => c.length < 6 ? 'La contraseña debe tener al menos 6 caracteres.' : null;

  Future<bool> hayUsuarios() async =>
      (Sqflite.firstIntValue(await (await _db).rawQuery('SELECT COUNT(*) FROM usuarios')) ?? 0) > 0;

  Future<int> crear({
    required String usuario,
    required String nombre,
    String? cargo,
    required String rol,
    required String clave,
  }) async {
    final eu = validarUsuario(usuario);
    if (eu != null) throw AuthException(eu);
    final ec = validarClave(clave);
    if (ec != null) throw AuthException(ec);
    if (nombre.trim().isEmpty) throw AuthException('Escriba el nombre completo.');
    if (!kRoles.contains(rol)) throw AuthException('Rol inválido.');
    final d = await _db;
    final sal = nuevaSal();
    try {
      return await d.insert('usuarios', {
        'usuario': usuario.trim(),
        'nombre': nombre.trim(),
        'cargo': (cargo ?? '').trim().isEmpty ? null : cargo!.trim(),
        'rol': rol,
        'salt': sal,
        'hash': hashClave(clave, sal),
        'activo': 1,
        'creado': DateTime.now().toIso8601String(),
      });
    } on DatabaseException catch (e) {
      if (e.isUniqueConstraintError()) throw AuthException('El usuario "$usuario" ya existe.');
      rethrow;
    }
  }

  int _fallos = 0;
  DateTime? _bloqueoHasta;

  /// Devuelve el usuario si las credenciales son correctas; lanza [AuthException] si no.
  Future<Usuario> ingresar(String usuario, String clave) async {
    final ahora = DateTime.now();
    if (_bloqueoHasta != null && ahora.isBefore(_bloqueoHasta!)) {
      final seg = _bloqueoHasta!.difference(ahora).inSeconds + 1;
      throw AuthException('Demasiados intentos. Espere $seg segundos.');
    }
    final d = await _db;
    final r = await d.query('usuarios', where: 'usuario = ?', whereArgs: [usuario.trim()], limit: 1);
    final ok = r.isNotEmpty &&
        (r.first['activo'] as num) != 0 &&
        hashClave(clave, r.first['salt'] as String) == r.first['hash'];
    if (!ok) {
      _fallos++;
      if (_fallos >= 5) {
        _fallos = 0;
        _bloqueoHasta = ahora.add(const Duration(seconds: 30));
      }
      throw AuthException(r.isNotEmpty && (r.first['activo'] as num) == 0
          ? 'El usuario está desactivado. Consulte al administrador.'
          : 'Usuario o contraseña incorrectos.');
    }
    _fallos = 0;
    await d.update('usuarios', {'ultimo_acceso': ahora.toIso8601String()},
        where: 'id_usuario = ?', whereArgs: [r.first['id_usuario']]);
    return Usuario.fromMap(r.first);
  }

  Future<List<Usuario>> listar() async {
    final r = await (await _db).query('usuarios', orderBy: 'usuario');
    return r.map(Usuario.fromMap).toList();
  }

  Future<void> cambiarClave(int id, String nueva) async {
    final e = validarClave(nueva);
    if (e != null) throw AuthException(e);
    final sal = nuevaSal();
    await (await _db).update('usuarios', {'salt': sal, 'hash': hashClave(nueva, sal)},
        where: 'id_usuario = ?', whereArgs: [id]);
  }

  /// El usuario cambia su propia clave verificando la actual.
  Future<void> cambiarClavePropia(int id, String actual, String nueva) async {
    final d = await _db;
    final r = await d.query('usuarios', where: 'id_usuario = ?', whereArgs: [id]);
    if (r.isEmpty || hashClave(actual, r.first['salt'] as String) != r.first['hash']) {
      throw AuthException('La contraseña actual no es correcta.');
    }
    await cambiarClave(id, nueva);
  }

  Future<void> actualizar(int id, {String? nombre, String? cargo, String? rol, bool? activo}) async {
    final d = await _db;
    final actual = (await d.query('usuarios', where: 'id_usuario = ?', whereArgs: [id])).first;
    final nuevoRol = rol ?? actual['rol'] as String;
    final seguiraActivo = activo ?? (actual['activo'] as num) != 0;
    // Siempre debe quedar al menos un administrador activo.
    if (actual['rol'] == kRolAdmin && (nuevoRol != kRolAdmin || !seguiraActivo)) {
      final otros = Sqflite.firstIntValue(await d.rawQuery(
              "SELECT COUNT(*) FROM usuarios WHERE rol = 'ADMIN' AND activo = 1 AND id_usuario <> ?", [id])) ??
          0;
      if (otros == 0) throw AuthException('Debe existir al menos un administrador activo.');
    }
    await d.update(
        'usuarios',
        {
          if (nombre != null) 'nombre': nombre.trim(),
          if (cargo != null) 'cargo': cargo.trim().isEmpty ? null : cargo.trim(),
          'rol': nuevoRol,
          'activo': seguiraActivo ? 1 : 0,
        },
        where: 'id_usuario = ?',
        whereArgs: [id]);
  }

  /// Restablece la clave de cualquier administrador (con código de recuperación del autor).
  Future<void> restablecerAdmin(String nuevaClave) async {
    final e = validarClave(nuevaClave);
    if (e != null) throw AuthException(e);
    final d = await _db;
    final r = await d.query('usuarios', where: "rol = 'ADMIN'", orderBy: 'id_usuario', limit: 1);
    if (r.isEmpty) throw AuthException('No hay administrador registrado.');
    final sal = nuevaSal();
    await d.update('usuarios', {'salt': sal, 'hash': hashClave(nuevaClave, sal), 'activo': 1},
        where: 'id_usuario = ?', whereArgs: [r.first['id_usuario']]);
  }

  Future<String> usuarioAdmin() async {
    final r = await (await _db).query('usuarios', where: "rol = 'ADMIN'", orderBy: 'id_usuario', limit: 1);
    return r.isEmpty ? '' : r.first['usuario'] as String;
  }
}
