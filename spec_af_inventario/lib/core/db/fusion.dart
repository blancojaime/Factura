import 'package:sqflite/sqflite.dart';

import '../models/entidad.dart';
import '../utils/codificacion.dart';
import 'repository.dart';

/// Contenido de un paquete (hojas del Excel ya leídas; claves de columna en minúsculas).
class PaqueteDatos {
  final Map<String, String> config;
  final List<Map<String, String>> edificios;
  final List<Map<String, String>> ambientes;
  final List<Map<String, String>> cuentas;
  final List<Map<String, String>> auxiliares;
  final List<Map<String, String>> activos;

  const PaqueteDatos({
    this.config = const {},
    this.edificios = const [],
    this.ambientes = const [],
    this.cuentas = const [],
    this.auxiliares = const [],
    this.activos = const [],
  });
}

class ResumenFusion {
  int edificiosNuevos = 0;
  int ambientesNuevos = 0;
  int cuentasNuevas = 0;
  int auxiliaresNuevos = 0;
  int activosNuevos = 0;
  int activosActualizados = 0;
  int activosIguales = 0;
  bool configAplicada = false;
  final List<String> conflictos = [];
  final List<String> errores = [];

  void sumar(ResumenFusion o) {
    edificiosNuevos += o.edificiosNuevos;
    ambientesNuevos += o.ambientesNuevos;
    cuentasNuevas += o.cuentasNuevas;
    auxiliaresNuevos += o.auxiliaresNuevos;
    activosNuevos += o.activosNuevos;
    activosActualizados += o.activosActualizados;
    activosIguales += o.activosIguales;
    configAplicada = configAplicada || o.configAplicada;
    conflictos.addAll(o.conflictos);
    errores.addAll(o.errores);
  }

  String texto() {
    final b = StringBuffer()
      ..writeln('Edificios nuevos: $edificiosNuevos · Ambientes nuevos: $ambientesNuevos')
      ..writeln('Cuentas nuevas: $cuentasNuevas · Auxiliares nuevos: $auxiliaresNuevos')
      ..writeln('Activos nuevos: $activosNuevos · actualizados: $activosActualizados · sin cambios: $activosIguales');
    if (configAplicada) b.writeln('Configuración de entidad y codificación aplicada.');
    if (conflictos.isNotEmpty) {
      b.writeln('\n⚠ ${conflictos.length} CONFLICTOS (no se importaron):');
      for (final c in conflictos.take(10)) {
        b.writeln('• $c');
      }
      if (conflictos.length > 10) b.writeln('… y ${conflictos.length - 10} más.');
    }
    if (errores.isNotEmpty) {
      b.writeln('\n${errores.length} filas con error:');
      for (final e in errores.take(10)) {
        b.writeln('• $e');
      }
      if (errores.length > 10) b.writeln('… y ${errores.length - 10} más.');
    }
    return b.toString().trim();
  }
}

/// Fusiona un paquete en la base local usando CLAVES NATURALES (códigos), no ids:
/// edificio por `cod_edif`, ambiente por (edificio, `cod_amb`), cuenta por `cod_cta`,
/// auxiliar por (cuenta, `cod_aux`) y activo por `codigo_af` + `uid`.
class Fusionador {
  Fusionador(this._repo);
  final Repository _repo;

  static int? _i(String? s) => int.tryParse((s ?? '').trim());
  static double? _d(String? s) => double.tryParse((s ?? '').trim().replaceAll(',', '.'));
  static bool _si(String? s) {
    final v = (s ?? '').trim().toUpperCase();
    return v == 'SI' || v == 'SÍ' || v == '1' || v == 'TRUE';
  }

  static String? _n(String? s) => (s == null || s.trim().isEmpty) ? null : s.trim();

  Future<ResumenFusion> fusionar(PaqueteDatos p, {bool aplicarConfig = false}) async {
    final r = ResumenFusion();
    final d = await _repo.database;
    await d.transaction((t) async {
      if (aplicarConfig) await _config(t, p.config, r);
      final cfgRows = await t.query('config_codificacion', limit: 1);
      final cfg = cfgRows.isEmpty ? const ConfigCodificacion() : ConfigCodificacion.fromMap(cfgRows.first);

      final idEdif = <String, int>{};
      final idAmb = <String, int>{};
      final idCta = <String, int>{};
      final idAux = <String, int>{};

      Future<void> run(String etiqueta, int fila, Future<void> Function() f) async {
        try {
          await f();
        } on CodificacionException catch (e) {
          r.errores.add('$etiqueta fila $fila: $e');
        }
      }

      var n = 1;
      for (final f in p.edificios) {
        n++;
        await run('EDIFICIOS', n, () async {
          final cod = Codificador.pad(f['cod_edif'] ?? '', cfg.lenEdif, campo: 'cod_edif');
          final ex = await t.query('edificios', where: 'cod_edif = ?', whereArgs: [cod]);
          if (ex.isEmpty) {
            idEdif[cod] = await t.insert('edificios', {
              'cod_edif': cod,
              'descripcion': f['descripcion'] ?? '',
              for (final k in ['sector', 'ubicacion_gps', 'direccion', 'responsable', 'cargo', 'foto_1', 'foto_acta', 'observacion'])
                k: _n(f[k]),
            });
            r.edificiosNuevos++;
          } else {
            idEdif[cod] = ex.first['id_edificio'] as int;
            final rell = <String, Object?>{};
            for (final k in ['sector', 'ubicacion_gps', 'direccion', 'responsable', 'cargo', 'foto_1', 'foto_acta', 'observacion']) {
              final loc = (ex.first[k] as String?)?.trim() ?? '';
              if (loc.isEmpty && _n(f[k]) != null) rell[k] = _n(f[k]);
            }
            if (rell.isNotEmpty) {
              await t.update('edificios', rell, where: 'id_edificio = ?', whereArgs: [idEdif[cod]]);
            }
          }
        });
      }

      Future<int?> edif(String? c) async {
        final cod = Codificador.pad(c ?? '', cfg.lenEdif, campo: 'cod_edif');
        if (idEdif.containsKey(cod)) return idEdif[cod];
        final ex = await t.query('edificios', columns: ['id_edificio'], where: 'cod_edif = ?', whereArgs: [cod]);
        return ex.isEmpty ? null : idEdif[cod] = ex.first['id_edificio'] as int;
      }

      n = 1;
      for (final f in p.ambientes) {
        n++;
        await run('AMBIENTES', n, () async {
          final e = await edif(f['cod_edif']);
          if (e == null) {
            r.errores.add('AMBIENTES fila $n: el edificio ${f['cod_edif']} no existe en el paquete ni en esta base.');
            return;
          }
          final cod = Codificador.pad(f['cod_amb'] ?? '', cfg.lenAmb, campo: 'cod_amb');
          final ex = await t.query('ambientes', where: 'id_edificio = ? AND cod_amb = ?', whereArgs: [e, cod]);
          if (ex.isEmpty) {
            idAmb['$e|$cod'] = await t.insert('ambientes', {
              'id_edificio': e,
              'cod_amb': cod,
              'des_ambiente': f['des_ambiente'] ?? '',
              'responsable': _n(f['responsable']),
              'observacion': _n(f['observacion']),
            });
            r.ambientesNuevos++;
          } else {
            idAmb['$e|$cod'] = ex.first['id_ambiente'] as int;
            final loc = (ex.first['des_ambiente'] as String).trim().toUpperCase();
            final inc = (f['des_ambiente'] ?? '').trim().toUpperCase();
            if (inc.isNotEmpty && loc != inc) {
              r.conflictos.add('Ambiente ${f['cod_edif']}-$cod: local "${ex.first['des_ambiente']}" ≠ paquete "${f['des_ambiente']}". Se mantiene el local.');
            }
            if ((ex.first['responsable'] as String?)?.trim().isNotEmpty != true && _n(f['responsable']) != null) {
              await t.update('ambientes', {'responsable': _n(f['responsable'])},
                  where: 'id_ambiente = ?', whereArgs: [idAmb['$e|$cod']]);
            }
          }
        });
      }

      n = 1;
      for (final f in p.cuentas) {
        n++;
        await run('CUENTAS', n, () async {
          final cod = Codificador.pad(f['cod_cta'] ?? '', cfg.lenCta, campo: 'cod_cta');
          final ex = await t.query('cuentas', where: 'cod_cta = ?', whereArgs: [cod]);
          if (ex.isEmpty) {
            idCta[cod] = await t.insert('cuentas', {
              'cod_cta': cod,
              'partida': _n(f['partida']),
              'descripcion_partida': _n(f['descripcion_partida']),
              'cuenta': _n(f['cuenta']),
              'descripcion_cuenta': f['descripcion_cuenta'] ?? '',
              'tipo_ficha': Repository.tipoFichaDeTexto(f['tipo_ficha']) ?? kFichaGeneral,
            });
            r.cuentasNuevas++;
          } else {
            idCta[cod] = ex.first['id_cta'] as int;
            final loc = (ex.first['descripcion_cuenta'] as String).trim().toUpperCase();
            final inc = (f['descripcion_cuenta'] ?? '').trim().toUpperCase();
            if (inc.isNotEmpty && loc != inc) {
              r.conflictos.add('Cuenta $cod: local "${ex.first['descripcion_cuenta']}" ≠ paquete "${f['descripcion_cuenta']}". Se mantiene el local.');
            }
          }
        });
      }

      Future<int?> cta(String? c) async {
        final cod = Codificador.pad(c ?? '', cfg.lenCta, campo: 'cod_cta');
        if (idCta.containsKey(cod)) return idCta[cod];
        final ex = await t.query('cuentas', columns: ['id_cta'], where: 'cod_cta = ?', whereArgs: [cod]);
        return ex.isEmpty ? null : idCta[cod] = ex.first['id_cta'] as int;
      }

      n = 1;
      for (final f in p.auxiliares) {
        n++;
        await run('AUX_CTA', n, () async {
          final c = await cta(f['cod_cta']);
          if (c == null) {
            r.errores.add('AUX_CTA fila $n: la cuenta ${f['cod_cta']} no existe.');
            return;
          }
          final cod = Codificador.pad(f['cod_aux'] ?? '', cfg.lenAux, campo: 'cod_aux');
          final ex = await t.query('aux_cta', where: 'id_cta = ? AND cod_aux = ?', whereArgs: [c, cod]);
          if (ex.isEmpty) {
            idAux['$c|$cod'] = await t.insert('aux_cta', {
              'id_cta': c,
              'cod_aux': cod,
              'des_auxiliar': f['des_auxiliar'] ?? '',
              'tipo_ficha': Repository.tipoFichaDeTexto(f['tipo_ficha']) ?? kFichaGeneral,
            });
            r.auxiliaresNuevos++;
          } else {
            idAux['$c|$cod'] = ex.first['id_aux_cta'] as int;
            final loc = (ex.first['des_auxiliar'] as String).trim().toUpperCase();
            final inc = (f['des_auxiliar'] ?? '').trim().toUpperCase();
            if (inc.isNotEmpty && loc != inc) {
              r.conflictos.add('Auxiliar ${f['cod_cta']}.$cod: local "${ex.first['des_auxiliar']}" ≠ paquete "${f['des_auxiliar']}". Se mantiene el local.');
            }
          }
        });
      }

      // ── Activos ──
      n = 1;
      for (final f in p.activos) {
        n++;
        await run('AUXILIAR', n, () async {
          final e = await edif(f['cod_edif']);
          final codAmb = Codificador.pad(f['cod_amb'] ?? '', cfg.lenAmb, campo: 'cod_amb');
          final a = e == null
              ? null
              : (idAmb['$e|$codAmb'] ??
                  (await t.query('ambientes', columns: ['id_ambiente'], where: 'id_edificio = ? AND cod_amb = ?', whereArgs: [e, codAmb]))
                      .map((x) => x['id_ambiente'] as int)
                      .firstOrNull);
          final c = await cta(f['cod_cta']);
          final codAux = Codificador.pad(f['cod_aux'] ?? '', cfg.lenAux, campo: 'cod_aux');
          final x = c == null
              ? null
              : (idAux['$c|$codAux'] ??
                  (await t.query('aux_cta', columns: ['id_aux_cta'], where: 'id_cta = ? AND cod_aux = ?', whereArgs: [c, codAux]))
                      .map((y) => y['id_aux_cta'] as int)
                      .firstOrNull);
          if (e == null || a == null || c == null || x == null) {
            r.errores.add('AUXILIAR fila $n (${f['codigo_num'] ?? f['codigo_15'] ?? f['codigo_af']}): falta edificio, ambiente, cuenta o auxiliar en la base.');
            return;
          }
          final corr = _i(f['correlativo']);
          if (corr == null) {
            r.errores.add('AUXILIAR fila $n: correlativo inválido.');
            return;
          }
          final codigo = Codificador.generar(
            codEdif: Codificador.pad(f['cod_edif'] ?? '', cfg.lenEdif),
            codAmb: codAmb,
            codCta: Codificador.pad(f['cod_cta'] ?? '', cfg.lenCta),
            codAux: codAux,
            correlativo: corr,
            cfg: cfg,
          );
          final declarado = (f['codigo_num'] ?? f['codigo_15'] ?? '').trim();
          if (declarado.isNotEmpty && declarado != codigo) {
            r.errores.add('AUXILIAR fila $n: el código $declarado no coincide con $codigo; ¿longitudes de codificación distintas entre equipos?');
            return;
          }

          final campos = <String, Object?>{
            'codigo_ant': _n(f['codigo_ant']),
            'descripcion': f['descripcion'] ?? '',
            'cantidad': _i(f['cantidad']) ?? 1,
            'estado': _n(f['estado']) ?? kEstadoPendiente,
            'material': _n(f['material']),
            'color': _n(f['color']),
            'marca': _n(f['marca']),
            'serie': _n(f['serie']),
            'alto': _d(f['alto']),
            'ancho': _d(f['ancho']),
            'largo': _d(f['largo']),
            'costo_unit': _d(f['costo_unit']) ?? 0,
            'donacion': _si(f['donacion']) ? 1 : 0,
            'des_responsable': _n(f['responsable']),
            'cargo_responsable': _n(f['cargo']),
            'foto_1': _n(f['foto_1']),
            'foto_2': _n(f['foto_2']),
            'foto_3': _n(f['foto_3']),
            'foto_serie': _n(f['foto_serie']),
            'observacion': _n(f['observacion']),
            'ficha_completa': _si(f['ficha_completa']) ? 1 : 0,
            'sticker_impreso': _si(f['sticker_impreso']) ? 1 : 0,
            'inventariador': _n(f['inventariador']),
            'fecha_modificacion': _n(f['fecha_modificacion']) ?? _n(f['fecha_registro']),
            'anulado': _si(f['anulado']) ? 1 : 0,
            'motivo_anulacion': _n(f['motivo_anulacion']),
            'fecha_anulacion': _n(f['fecha_anulacion']),
            'anulado_por': _n(f['anulado_por']),
            'foto_4': _n(f['foto_4']),
            'tipo_ficha': Repository.tipoFichaDeTexto(f['tipo_ficha']) ?? kFichaGeneral,
            'datos_tec': _n(f['datos_tec']),
            'situacion': _n(f['situacion']) ?? 'EN_USO',
          };
          final uidInc = _n(f['uid']);
          var ex = await t.query('activos_fijos', where: 'codigo_af = ?', whereArgs: [codigo]);
          if (uidInc != null) {
            // El mismo activo (uid) puede haber cambiado de código (recorrelativado o reasignado).
            final porUid = await t.query('activos_fijos', where: 'uid = ?', whereArgs: [uidInc]);
            if (porUid.isNotEmpty && porUid.first['codigo_af'] != codigo) {
              final loc = porUid.first;
              final fLoc = (loc['fecha_modificacion'] as String?) ?? '';
              final fInc = (campos['fecha_modificacion'] as String?) ?? '';
              if (fInc.compareTo(fLoc) <= 0) {
                r.activosIguales++;
                return;
              }
              if (ex.isNotEmpty) {
                r.conflictos.add(
                    'El activo ${loc['codigo_af']} pasó a tener el código $codigo, pero ese código ya lo usa otro activo local. Revise manualmente.');
                return;
              }
              await t.update(
                  'activos_fijos',
                  {
                    ...campos,
                    'id_edificio': e,
                    'id_ambiente': a,
                    'id_cta': c,
                    'id_aux_cta': x,
                    'correlativo': corr,
                    'codigo_af': codigo,
                  },
                  where: 'id_activo = ?',
                  whereArgs: [loc['id_activo']]);
              r.activosActualizados++;
              return;
            }
          }
          if (ex.isEmpty) {
            await t.insert('activos_fijos', {
              ...campos,
              'id_edificio': e,
              'id_ambiente': a,
              'id_cta': c,
              'id_aux_cta': x,
              'correlativo': corr,
              'codigo_af': codigo,
              'fecha_registro': _n(f['fecha_registro']) ?? DateTime.now().toIso8601String(),
              'uid': uidInc ?? Repository.nuevoUid(_n(f['inventariador']) ?? 'IMP'),
            });
            r.activosNuevos++;
            return;
          }
          final loc = ex.first;
          final mismo = uidInc != null
              ? uidInc == loc['uid']
              : (loc['descripcion'] as String).trim().toUpperCase() == (f['descripcion'] ?? '').trim().toUpperCase();
          if (!mismo) {
            r.conflictos.add(
                'Código $codigo duplicado: local "${loc['descripcion']}" (equipo ${loc['inventariador'] ?? '?'}) ≠ paquete "${f['descripcion']}" (equipo ${f['inventariador'] ?? '?'}). Dos equipos codificaron el mismo ambiente y auxiliar.');
            return;
          }
          final fLoc = (loc['fecha_modificacion'] as String?) ?? '';
          final fInc = (campos['fecha_modificacion'] as String?) ?? '';
          if (fInc.compareTo(fLoc) > 0) {
            await t.update('activos_fijos', campos, where: 'id_activo = ?', whereArgs: [loc['id_activo']]);
            r.activosActualizados++;
          } else {
            r.activosIguales++;
          }
        });
      }
    });
    return r;
  }

  Future<void> _config(Transaction t, Map<String, String> c, ResumenFusion r) async {
    if (c.isEmpty) return;
    // Plan de trabajo enviado por el coordinador (sistema web): se instala junto con el paquete y
    // deja al equipo identificado con el código del inventariador asignado. Es independiente de
    // si ya hay activos, porque no modifica la codificación.
    for (final e in c.entries) {
      if (e.key.startsWith('plan_') && e.value.isNotEmpty) {
        await t.insert('config_app', {'clave': e.key, 'valor': e.value}, conflictAlgorithm: ConflictAlgorithm.replace);
      }
    }
    final codPlan = (c['plan_cod_inv'] ?? '').trim();
    if (codPlan.isNotEmpty) {
      await t.insert('config_app', {'clave': 'cod_inventariador', 'valor': codPlan}, conflictAlgorithm: ConflictAlgorithm.replace);
      await t.insert('config_app', {'clave': 'nombre_inventariador', 'valor': (c['plan_inventariador'] ?? '').trim()}, conflictAlgorithm: ConflictAlgorithm.replace);
    }
    final hay = Sqflite.firstIntValue(await t.rawQuery('SELECT COUNT(*) FROM activos_fijos')) ?? 0;
    if (hay > 0) {
      // Con activos ya emitidos no se cambian las longitudes de codificación.
      r.errores.add('Configuración del paquete no aplicada: esta base ya tiene activos codificados.');
      return;
    }
    final cod = ConfigCodificacion(
      lenEdif: _i(c['len_edif']) ?? 3,
      lenAmb: _i(c['len_amb']) ?? 2,
      lenCta: _i(c['len_cta']) ?? 2,
      lenAux: _i(c['len_aux']) ?? 2,
      lenCorr: _i(c['len_corr']) ?? 2,
    );
    if (cod.validar() == null) {
      await t.delete('config_codificacion');
      await t.insert('config_codificacion', cod.toMap());
    }
    const locales = ConfigEntidad.locales; // propios de cada equipo
    for (final k in ConfigEntidad.claves) {
      if (locales.contains(k) || !c.containsKey(k)) continue;
      await t.insert('config_app', {'clave': k, 'valor': c[k]}, conflictAlgorithm: ConflictAlgorithm.replace);
    }
    r.configAplicada = true;
  }
}
