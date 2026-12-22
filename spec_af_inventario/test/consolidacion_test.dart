import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/fusion.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/models/entidad.dart';
import 'package:spec_af_inventario/core/utils/paquete_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Simula equipos distintos: cada uno con su propia base SQLite en memoria.
class Equipo {
  Equipo(this.db, this.repo);
  final Database db;
  final Repository repo;
  void activar() => AppDatabase.instance.usar(db);
  static Future<Equipo> nuevo() async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        singleInstance: false,
        version: AppDatabase.versionEsquema,
        onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'),
        onCreate: AppDatabase.crearEsquema,
      ),
    );
    AppDatabase.instance.usar(db);
    return Equipo(db, Repository(AppDatabase.instance));
  }
}

Future<PaqueteDatos> paquete(Equipo e, {int? idEdif, Set<int>? ambs, bool activos = true}) async {
  e.activar();
  final r = await PaqueteService(e.repo).construirLibro(idEdificio: idEdif, idsAmbientes: ambs, incluirActivos: activos);
  return PaqueteService.leerPaquete(Uint8List.fromList(r.libro.save()!));
}

Future<void> crear(Equipo e, int amb, int cta, int aux, String desc, int n, {String estado = 'BUENO'}) async {
  e.activar();
  final ed = (await e.repo.edificios()).single['id_edificio'];
  await e.repo.crearActivos({
    'id_edificio': ed, 'id_ambiente': amb, 'id_cta': cta, 'id_aux_cta': aux,
    'descripcion': desc, 'estado': estado, 'ficha_completa': 1,
  }, copias: n);
}

void main() {
  sqfliteFfiInit();
  tearDown(() => AppDatabase.instance.cerrar());

  test('tres inventariadores, un ambiente cada uno, se consolidan sin conflictos', () async {
    // Coordinador: catálogo + edificio con 3 ambientes + entidad.
    final coord = await Equipo.nuevo();
    const ent = ConfigEntidad(nombre: 'Gobierno Autónomo Municipal de Sorata', sigla: 'GAMS', codInventariador: 'COORD');
    await coord.repo.setEntidad(ent);
    final e = await coord.repo.guardarEdificio({'cod_edif': '105', 'descripcion': 'ESTABLECIMIENTO DE SALUD COCOYO'});
    final amb = [
      for (final (c, d) in [('1', 'SALA DE ESPERA'), ('2', 'FARMACIA'), ('3', 'CONSULTORIO')])
        await coord.repo.guardarAmbiente({'id_edificio': e, 'cod_amb': c, 'des_ambiente': d})
    ];
    final cta = await coord.repo.guardarCuenta({'cod_cta': '1', 'descripcion_cuenta': 'MUEBLES'});
    final aux = await coord.repo.guardarAuxiliar({'id_cta': cta, 'cod_aux': '7', 'des_auxiliar': 'SILLA'});
    final aux2 = await coord.repo.guardarAuxiliar({'id_cta': cta, 'cod_aux': '5', 'des_auxiliar': 'MESA'});

    // Paquete de trabajo por inventariador (cada uno solo recibe su ambiente, sin activos).
    final trabajo = [for (final a in amb) await paquete(coord, idEdif: e, ambs: {a}, activos: false)];
    expect(trabajo[0].ambientes.length, 1);
    expect(trabajo[0].activos, isEmpty);

    final equipos = <Equipo>[];
    for (var i = 0; i < 3; i++) {
      final q = await Equipo.nuevo();
      final res = await Fusionador(q.repo).fusionar(trabajo[i], aplicarConfig: true);
      expect(res.edificiosNuevos, 1);
      expect(res.ambientesNuevos, 1);
      expect(res.configAplicada, isTrue);
      await q.repo.setEntidad((await q.repo.getEntidad()).copyWith(codInventariador: 'INV${i + 1}'));
      equipos.add(q);
    }
    expect((await equipos[1].repo.getEntidad()).nombre, 'Gobierno Autónomo Municipal de Sorata');

    // Cada inventariador codifica SU ambiente (ids locales distintos al del coordinador).
    for (var i = 0; i < 3; i++) {
      equipos[i].activar();
      final amb0 = (await equipos[i].repo.ambientes((await equipos[i].repo.edificios()).single['id_edificio'] as int)).single['id_ambiente'] as int;
      final c = (await equipos[i].repo.cuentas()).single['id_cta'] as int;
      final auxs = await equipos[i].repo.auxiliares(c);
      final aSilla = auxs.firstWhere((x) => x['cod_aux'] == '007')['id_aux_cta'] as int;
      final aMesa = auxs.firstWhere((x) => x['cod_aux'] == '005')['id_aux_cta'] as int;
      await crear(equipos[i], amb0, c, aSilla, 'SILLA', 3 + i);
      await crear(equipos[i], amb0, c, aMesa, 'MESA', 1);
    }

    // Consolidación en la base del coordinador: 3 paquetes de resultados.
    int total = 0;
    for (final q in equipos) {
      final p = await paquete(q);
      coord.activar();
      final r = await Fusionador(coord.repo).fusionar(p);
      expect(r.conflictos, isEmpty, reason: r.texto());
      expect(r.errores, isEmpty, reason: r.texto());
      total += r.activosNuevos;
    }
    expect(total, (3 + 4 + 5) + 3);
    coord.activar();
    final todos = await coord.repo.activos();
    expect(todos.length, 15);
    expect(todos.map((a) => a['codigo_af']).toSet().length, 15); // todos únicos
    expect(todos.every((a) => (a['codigo_af'] as String).length == 12 && (a['codigo_fmt'] as String).length == 15), isTrue);
    expect(todos.map((a) => a['inventariador']).toSet(), {'INV1', 'INV2', 'INV3'});
    expect(todos.first['codigo_fmt'], matches(RegExp(r'^105-\d\d-\d{5}-\d\d$')));
    expect(todos.first['codigo_fmt'], matches(RegExp(r'^105-\d\d-\d{5}-\d\d$')));
    // Reimportar el mismo paquete no duplica nada.
    final p1 = await paquete(equipos[0]);
    coord.activar();
    final again = await Fusionador(coord.repo).fusionar(p1);
    expect(again.activosNuevos, 0);
    expect(again.activosIguales, 4);
    expect((await coord.repo.activos()).length, 15);
    expect(aux2, isNonZero);
    expect(aux, isNonZero);
  });

  test('dos equipos en el mismo ambiente y auxiliar generan CONFLICTO (no se sobrescribe)', () async {
    final a = await Equipo.nuevo();
    await a.repo.setEntidad(const ConfigEntidad(codInventariador: 'INV1'));
    final e = await a.repo.guardarEdificio({'cod_edif': '1', 'descripcion': 'ESCUELA'});
    final m = await a.repo.guardarAmbiente({'id_edificio': e, 'cod_amb': '1', 'des_ambiente': 'AULA 1'});
    final c = await a.repo.guardarCuenta({'cod_cta': '1', 'descripcion_cuenta': 'MUEBLES'});
    final x = await a.repo.guardarAuxiliar({'id_cta': c, 'cod_aux': '1', 'des_auxiliar': 'PUPITRE'});
    final base = await paquete(a, activos: false);

    final b = await Equipo.nuevo();
    await Fusionador(b.repo).fusionar(base, aplicarConfig: true);
    await b.repo.setEntidad((await b.repo.getEntidad()).copyWith(codInventariador: 'INV2'));
    final mb = (await b.repo.ambientes((await b.repo.edificios()).single['id_edificio'] as int)).single['id_ambiente'] as int;
    final cb = (await b.repo.cuentas()).single['id_cta'] as int;
    final xb = (await b.repo.auxiliares(cb)).single['id_aux_cta'] as int;

    await crear(a, m, c, x, 'PUPITRE DOBLE', 1); // ...00001 en A
    await crear(b, mb, cb, xb, 'PUPITRE INDIVIDUAL', 1); // ...00001 en B (¡mismo código!)

    final pb = await paquete(b);
    a.activar();
    final r = await Fusionador(a.repo).fusionar(pb);
    expect(r.activosNuevos, 0);
    expect(r.conflictos.length, 1);
    expect(r.conflictos.single, contains('duplicado'));
    final locales = await a.repo.activos();
    expect(locales.single['descripcion'], 'PUPITRE DOBLE'); // se conserva el local

    // Resolución documentada: B elimina el suyo, importa el paquete de A y recodifica.
    b.activar();
    final idB = (await b.repo.activos()).single['id_activo'] as int;
    await b.repo.eliminarActivo(idB);
    final pa = await paquete(a);
    b.activar();
    final rb = await Fusionador(b.repo).fusionar(pa);
    expect(rb.conflictos, isEmpty);
    expect(rb.activosNuevos, 1);
    await crear(b, mb, cb, xb, 'PUPITRE INDIVIDUAL', 1);
    final codigos = (await b.repo.activos()).map((e) => e['codigo_af']).toList();
    expect(codigos, ['001010100101', '001010100102']); // A conserva 00001; B pasa a 00002

    // Reimportar en A: ya no hay conflicto.
    final pb2 = await paquete(b);
    a.activar();
    final ra = await Fusionador(a.repo).fusionar(pb2);
    expect(ra.conflictos, isEmpty);
    expect((await a.repo.activos()).length, 2);
  });

  test('un cambio posterior del mismo activo (mismo UID) actualiza; el más antiguo no pisa', () async {
    final a = await Equipo.nuevo();
    final e = await a.repo.guardarEdificio({'cod_edif': '1', 'descripcion': 'ESCUELA'});
    final m = await a.repo.guardarAmbiente({'id_edificio': e, 'cod_amb': '1', 'des_ambiente': 'AULA 1'});
    final c = await a.repo.guardarCuenta({'cod_cta': '1', 'descripcion_cuenta': 'MUEBLES'});
    final x = await a.repo.guardarAuxiliar({'id_cta': c, 'cod_aux': '1', 'des_auxiliar': 'PUPITRE'});
    await crear(a, m, c, x, 'PUPITRE', 1, estado: 'REGULAR');
    final v1 = await paquete(a);

    final coord = await Equipo.nuevo();
    await Fusionador(coord.repo).fusionar(v1);

    // El inventariador corrige el estado (nueva fecha_modificacion).
    a.activar();
    await Future<void>.delayed(const Duration(milliseconds: 5));
    final id = (await a.repo.activos()).single['id_activo'] as int;
    await a.repo.actualizarActivo(id, {'estado': 'MALO', 'descripcion': 'PUPITRE', 'ficha_completa': 1});
    final v2 = await paquete(a);

    coord.activar();
    final r2 = await Fusionador(coord.repo).fusionar(v2);
    expect(r2.activosActualizados, 1);
    expect((await coord.repo.activos()).single['estado'], 'MALO');

    final r1 = await Fusionador(coord.repo).fusionar(v1); // paquete viejo no pisa
    expect(r1.activosActualizados, 0);
    expect(r1.activosIguales, 1);
    expect((await coord.repo.activos()).single['estado'], 'MALO');
  });

  test('lote rápido: genera códigos PENDIENTE y no completa fichas', () async {
    final a = await Equipo.nuevo();
    final e = await a.repo.guardarEdificio({'cod_edif': '25', 'descripcion': 'ESCUELA'});
    final m = await a.repo.guardarAmbiente({'id_edificio': e, 'cod_amb': '2', 'des_ambiente': 'DIRECCION'});
    final c = await a.repo.guardarCuenta({'cod_cta': '35', 'descripcion_cuenta': 'EQUIPO'});
    final x = await a.repo.guardarAuxiliar({'id_cta': c, 'cod_aux': '21', 'des_auxiliar': 'ESCRITORIO'});
    final r = await a.repo.crearLote([
      (datos: {'id_edificio': e, 'id_ambiente': m, 'id_cta': c, 'id_aux_cta': x, 'descripcion': 'ESCRITORIO', 'estado': kEstadoPendiente, 'ficha_completa': 0}, copias: 2),
    ]);
    expect(r.map((e) => e.codigo), ['025023502101', '025023502102']);
    final act = await a.repo.activos(const ActivoFiltro(soloPendientes: true));
    expect(act.length, 2);
    expect(act.first['codigo_fmt'], '025-02-35021-01');
  });
}
