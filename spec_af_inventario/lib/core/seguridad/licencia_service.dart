import 'dart:math';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';
import 'package:sqflite/sqflite.dart';

import '../db/app_database.dart';
import 'clave_publica.dart';

enum EstadoLicencia { prueba, activa, vencida, fechaAlterada }

class InfoLicencia {
  final EstadoLicencia estado;
  final int? diasRestantes; // prueba o licencia con vencimiento
  final DateTime? vence;
  final bool perpetua;
  final String idEquipo;
  const InfoLicencia({required this.estado, this.diasRestantes, this.vence, this.perpetua = false, required this.idEquipo});

  bool get permiteUsar => estado == EstadoLicencia.prueba || estado == EstadoLicencia.activa;

  String get resumen => switch (estado) {
        EstadoLicencia.prueba => 'Prueba gratuita: quedan $diasRestantes día${diasRestantes == 1 ? '' : 's'}',
        EstadoLicencia.activa => perpetua
            ? 'Licencia activa (sin vencimiento)'
            : 'Licencia activa · vence en $diasRestantes día${diasRestantes == 1 ? '' : 's'}',
        EstadoLicencia.vencida => 'Licencia o prueba vencida',
        EstadoLicencia.fechaAlterada => 'Fecha del equipo alterada',
      };
}

/// Prueba de 15 días + activación por código firmado (Ed25519) generado solo por el autor.
///
/// Código = base32( payload[10] + firma[64] ), payload = versión(1) · tipo(1) · idEquipo(6) · días(2).
///   tipo 1 = licencia: días = vencimiento en días desde 2026-01-01 (0xFFFF = sin vencimiento).
///   tipo 2 = recuperación de la clave de administrador: días = fecha de emisión (válido ±3 días).
class LicenciaService {
  LicenciaService(this._adb, {Uint8List? clavePublica, DateTime Function()? ahora})
      : _pub = clavePublica ?? clavePublicaBytes(),
        _ahora = ahora ?? DateTime.now;

  final AppDatabase _adb;
  final Uint8List _pub;
  final DateTime Function() _ahora;

  static const diasPrueba = 15;
  static final DateTime epoca = DateTime.utc(2026, 1, 1);
  static const _alfabeto = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';

  Future<Database> get _db => _adb.db;

  Future<String?> _get(String k) async {
    final r = await (await _db).query('sistema', where: 'clave = ?', whereArgs: [k]);
    return r.isEmpty ? null : r.first['valor'] as String?;
  }

  Future<void> _set(String k, String v) async => (await _db)
      .insert('sistema', {'clave': k, 'valor': v}, conflictAlgorithm: ConflictAlgorithm.replace);

  /// Identificador del equipo (12 hex, formato XXXX-XXXX-XXXX). Se crea en el primer uso.
  Future<String> idEquipo() async {
    var id = await _get('id_equipo');
    if (id == null) {
      final r = Random.secure();
      id = List.generate(6, (_) => r.nextInt(256).toRadixString(16).padLeft(2, '0')).join().toUpperCase();
      await _set('id_equipo', id);
    }
    return formatearId(id);
  }

  static String formatearId(String hex12) =>
      '${hex12.substring(0, 4)}-${hex12.substring(4, 8)}-${hex12.substring(8, 12)}';

  static String _normalizarId(String s) => s.replaceAll(RegExp(r'[^0-9A-Fa-f]'), '').toUpperCase();

  Future<InfoLicencia> estado() async {
    final id = await idEquipo();
    final hoy = _ahora();
    var primer = await _get('primer_uso');
    if (primer == null) {
      primer = hoy.toIso8601String();
      await _set('primer_uso', primer);
    }
    final ultimoTxt = await _get('ultimo_uso');
    final ultimo = ultimoTxt == null ? null : DateTime.tryParse(ultimoTxt);
    // Reloj atrasado más de 1 día respecto al último uso → posible manipulación.
    final alterada = ultimo != null && hoy.isBefore(ultimo.subtract(const Duration(days: 1)));
    if (!alterada && (ultimo == null || hoy.isAfter(ultimo))) await _set('ultimo_uso', hoy.toIso8601String());

    final vence = await _get('lic_vence');
    if (vence != null) {
      if (vence == 'P') {
        return InfoLicencia(estado: EstadoLicencia.activa, perpetua: true, idEquipo: id);
      }
      if (alterada) return InfoLicencia(estado: EstadoLicencia.fechaAlterada, idEquipo: id);
      final fin = epoca.add(Duration(days: int.parse(vence)));
      final dias = fin.difference(DateTime.utc(hoy.year, hoy.month, hoy.day)).inDays;
      if (dias >= 0) {
        return InfoLicencia(estado: EstadoLicencia.activa, diasRestantes: dias, vence: fin, idEquipo: id);
      }
    }
    if (alterada) return InfoLicencia(estado: EstadoLicencia.fechaAlterada, idEquipo: id);
    final ini = DateTime.parse(primer);
    final usados = DateTime(hoy.year, hoy.month, hoy.day).difference(DateTime(ini.year, ini.month, ini.day)).inDays;
    final quedan = diasPrueba - usados;
    return quedan > 0
        ? InfoLicencia(estado: EstadoLicencia.prueba, diasRestantes: quedan, idEquipo: id)
        : InfoLicencia(estado: EstadoLicencia.vencida, diasRestantes: 0, idEquipo: id);
  }

  /// Activa con el código recibido. Devuelve `null` si fue correcto o el mensaje de error.
  Future<String?> activar(String codigo) async {
    final p = await _verificar(codigo, tipoEsperado: 1);
    if (p.error != null) return p.error;
    final dias = p.dias!;
    if (dias != 0xFFFF) {
      final fin = epoca.add(Duration(days: dias));
      final hoy = _ahora();
      if (fin.isBefore(DateTime.utc(hoy.year, hoy.month, hoy.day))) return 'Este código de activación ya venció.';
      await _set('lic_vence', '$dias');
    } else {
      await _set('lic_vence', 'P');
    }
    await _set('lic_codigo', codigo.trim());
    return null;
  }

  /// Valida un código de recuperación de administrador (tipo 2).
  Future<String?> validarRecuperacion(String codigo) async {
    final p = await _verificar(codigo, tipoEsperado: 2);
    if (p.error != null) return p.error;
    final emision = epoca.add(Duration(days: p.dias!));
    final hoy = _ahora();
    if (hoy.toUtc().difference(emision).inDays.abs() > 3) {
      return 'El código de recuperación venció (válido 3 días). Solicite uno nuevo.';
    }
    return null;
  }

  Future<({String? error, int? dias})> _verificar(String codigo, {required int tipoEsperado}) async {
    final bytes = _decodificar(codigo);
    if (bytes == null || bytes.length != 74) return (error: 'El código no es válido. Revise que esté completo.', dias: null);
    final payload = Uint8List.sublistView(bytes, 0, 10);
    final firma = Uint8List.sublistView(bytes, 10);
    final ok = await Ed25519().verify(payload,
        signature: Signature(firma, publicKey: SimplePublicKey(_pub, type: KeyPairType.ed25519)));
    if (!ok) return (error: 'El código no es válido (firma incorrecta).', dias: null);
    if (payload[0] != 1 || payload[1] != tipoEsperado) {
      return (error: tipoEsperado == 1 ? 'Ese código no es de activación.' : 'Ese código no es de recuperación.', dias: null);
    }
    final idLocal = _normalizarId(await idEquipo());
    final idCodigo = payload.sublist(2, 8).map((b) => b.toRadixString(16).padLeft(2, '0')).join().toUpperCase();
    if (idLocal != idCodigo) return (error: 'El código pertenece a otro equipo. Verifique el ID de equipo.', dias: null);
    return (error: null, dias: (payload[8] << 8) | payload[9]);
  }

  // ───── Base32 (RFC 4648, sin relleno) ─────
  static Uint8List? _decodificar(String s) {
    final limpio = s.toUpperCase().replaceAll(RegExp(r'[\s\-]'), '');
    if (limpio.isEmpty) return null;
    var buf = 0, bits = 0;
    final out = <int>[];
    for (final ch in limpio.split('')) {
      final v = _alfabeto.indexOf(ch);
      if (v < 0) return null;
      buf = (buf << 5) | v;
      bits += 5;
      if (bits >= 8) {
        bits -= 8;
        out.add((buf >> bits) & 0xFF);
        buf &= (1 << bits) - 1;
      }
    }
    return Uint8List.fromList(out);
  }

  /// Codifica bytes en base32 agrupado de 6 en 6 con guiones (lo usa el generador y las pruebas).
  static String codificar(List<int> bytes) {
    var buf = 0, bits = 0;
    final sb = StringBuffer();
    for (final b in bytes) {
      buf = (buf << 8) | b;
      bits += 8;
      while (bits >= 5) {
        bits -= 5;
        sb.write(_alfabeto[(buf >> bits) & 31]);
        buf &= (1 << bits) - 1;
      }
    }
    if (bits > 0) sb.write(_alfabeto[(buf << (5 - bits)) & 31]);
    final plano = sb.toString();
    final partes = <String>[];
    for (var i = 0; i < plano.length; i += 6) {
      partes.add(plano.substring(i, i + 6 > plano.length ? plano.length : i + 6));
    }
    return partes.join('-');
  }

  /// Arma el payload (para el generador de pruebas).
  static Uint8List payload({required int tipo, required String idEquipo, required int dias}) {
    final id = _normalizarId(idEquipo);
    final b = BytesBuilder()
      ..addByte(1)
      ..addByte(tipo)
      ..add(List.generate(6, (i) => int.parse(id.substring(i * 2, i * 2 + 2), radix: 16)))
      ..addByte((dias >> 8) & 0xFF)
      ..addByte(dias & 0xFF);
    return b.toBytes();
  }
}
