import 'package:flutter_test/flutter_test.dart';
import 'package:spec_af_inventario/core/db/almacen_repository.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/models/entidad.dart';
import 'package:spec_af_inventario/core/pdf/almacen_pdf.dart';
import 'package:spec_af_inventario/core/utils/codificacion.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  sqfliteFfiInit();
  late Repository repo;
  late AlmacenRepository alm;
  late int e1, a1, a2, c1, x1;

  setUp(() async {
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
    repo = Repository(AppDatabase.instance);
    alm = AlmacenRepository(repo);
    e1 = await repo.guardarEdificio({'cod_edif': '25', 'descripcion': 'ALCALDIA'});
    a1 = await repo.guardarAmbiente({'id_edificio': e1, 'cod_amb': '2', 'des_ambiente': 'ALMACÉN'});
    a2 = await repo.guardarAmbiente({'id_edificio': e1, 'cod_amb': '5', 'des_ambiente': 'SECRETARÍA'});
    c1 = await repo.guardarCuenta({'cod_cta': '35', 'descripcion_cuenta': 'MUEBLES'});
    x1 = await repo.guardarAuxiliar({'id_cta': c1, 'cod_aux': '21', 'des_auxiliar': 'SILLAS'});
  });

  tearDown(() => AppDatabase.instance.cerrar());

  Map<String, Object?> nuevo({bool lista = true}) => {
        'id_edificio': e1, 'id_ambiente': a1, 'id_cta': c1, 'id_aux_cta': x1, 'descripcion': 'SILLA EJECUTIVA', 'estado': 'NUEVO',
        'costo_unit': 450, 'situacion': kSitPorIngresar, 'ficha_completa': lista ? 1 : 0, 'foto_1': lista ? 'fotos/a.jpg' : null,
      };

  test('recepción de activos codificados con ficha y fotos → ingreso → salida → Kardex', () async {
    await repo.crearActivos(nuevo(), copias: 3);
    await repo.crearActivos(nuevo(lista: false), copias: 1);
    final pend = await alm.porRecepcionar();
    expect(pend.length, 4);
    expect(pend.where(AlmacenRepository.listoParaRecepcion).length, 3);
    final sinFicha = pend.firstWhere((a) => !AlmacenRepository.listoParaRecepcion(a));
    expect(AlmacenRepository.faltante(sinFicha), contains('ficha técnica'));
    await expectLater(
        alm.recepcionarActivos(idsActivos: [sinFicha['id_activo'] as int], fecha: DateTime(2026, 6, 1), proveedor: 'PROV SRL'),
        throwsA(isA<CodificacionException>()));
    final listos = pend.where(AlmacenRepository.listoParaRecepcion).toList();
    final ids = [for (final a in listos) a['id_activo'] as int];
    final r = await alm.recepcionarActivos(idsActivos: ids, fecha: DateTime(2026, 6, 1), proveedor: 'PROV SRL', docNumero: 'OC-12', usuario: 'almacen');
    expect(r.n, 3);
    expect((await alm.existencias()).length, 3);
    expect((await alm.porRecepcionar()).length, 1);
    // el código asignado se conserva (no se recodifica)
    final it = await alm.items(r.idIngreso);
    expect(it.map((i) => i['cod_nuevo']).toSet(), listos.map((a) => a['codigo_fmt']).toSet());
    expect(numeroDoc((await alm.documento(r.idActa))!), 'ACP-0001/2026');
    expect(numeroDoc((await alm.documento(r.idIngreso))!), 'IAF-0001/2026');
    // no se puede recepcionar dos veces
    await expectLater(alm.recepcionarActivos(idsActivos: ids, fecha: DateTime.now(), proveedor: 'X'), throwsA(isA<CodificacionException>()));

    var k = await alm.kardex();
    expect(k.length, 1);
    expect(k.first.codigoContable, '35021');
    expect(k.first.entradas, 3);
    expect(k.first.saldo, 3);
    expect(k.first.saldoValor, 1350);

    final sal = await alm.registrarSalida(
      fecha: DateTime(2026, 6, 10),
      idsActivos: ids.take(2).toList(),
      idEdificioDestino: e1,
      idAmbienteDestino: a2,
      unidadSolicitante: 'SECRETARÍA MUNICIPAL',
      receptorNombre: 'LUIS MAMANI',
    );
    expect((await alm.documento(sal.idActa))!['tipo'], kDocActaUnidad);
    k = await alm.kardex();
    expect(k.first.salidas, 2);
    expect(k.first.saldo, 1);
    expect(k.first.saldoValor, 450);
    expect(k.first.movs.map((m) => m.saldoCant).toList(), [3, 1]);
    expect(k.first.movs.last.detalle, contains('SECRETARÍA MUNICIPAL'));
    expect(k.first.movs.first.codigos.length, 3);
    // PDF del Kardex y del acta con códigos
    final pdf = await KardexPdf.generar(k, const ConfigEntidad(nombre: 'GOBIERNO AUTÓNOMO MUNICIPAL DE PRUEBA'));
    expect(pdf.length, greaterThan(1500));
    final acta = await alm.documento(r.idActa);
    final bytes = await AlmacenPdf.generar(acta!, await alm.items(r.idActa), const ConfigEntidad(nombre: 'GAM PRUEBA'));
    expect(bytes.length, greaterThan(1500));
  });
}
