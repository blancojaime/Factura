// Genera las capturas de pantalla del manual renderizando las pantallas reales con datos de ejemplo.
//   CAPTURAS_OUT=/ruta/salida flutter test test/capturas/capturas_test.dart
// Sin CAPTURAS_OUT la prueba se omite.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:spec_af_inventario/app_theme.dart';
import 'package:spec_af_inventario/core/db/app_database.dart';
import 'package:spec_af_inventario/core/db/repository.dart';
import 'package:spec_af_inventario/core/models/entidad.dart';
import 'package:spec_af_inventario/core/db/almacen_repository.dart';
import 'package:spec_af_inventario/core/models/ficha_tecnica.dart';
import 'package:spec_af_inventario/core/pdf/acta_visita_pdf.dart';
import 'package:spec_af_inventario/core/pdf/almacen_pdf.dart';
import 'package:spec_af_inventario/core/pdf/ficha_activo_pdf.dart';
import 'package:spec_af_inventario/core/pdf/reporte_anulados_pdf.dart';
import 'package:spec_af_inventario/core/providers/providers.dart';
import 'package:spec_af_inventario/core/seguridad/auth_service.dart';
import 'package:spec_af_inventario/features/almacen/acta_proveedor_form.dart';
import 'package:spec_af_inventario/features/almacen/almacen_hub_screen.dart';
import 'package:spec_af_inventario/features/almacen/recepcion_form.dart';
import 'package:spec_af_inventario/features/almacen/salida_form.dart';
import 'package:spec_af_inventario/features/inicio/activacion_screen.dart';
import 'package:spec_af_inventario/core/seguridad/licencia_service.dart';
import 'package:spec_af_inventario/features/inicio/login_screen.dart';
import 'package:spec_af_inventario/features/inicio/puerta_inicio.dart';
import 'package:spec_af_inventario/core/pdf/etiquetas_pdf.dart';
import 'package:spec_af_inventario/core/pdf/reporte_asignacion.dart';
import 'package:spec_af_inventario/core/utils/excel_service.dart';
import 'package:spec_af_inventario/features/activos/activo_detalle_screen.dart';
import 'package:spec_af_inventario/features/activos/activo_form.dart';
import 'package:spec_af_inventario/features/activos/activos_screen.dart';
import 'package:spec_af_inventario/features/activos/codificar_screen.dart';
import 'package:spec_af_inventario/features/catalogo/catalogo_screen.dart';
import 'package:spec_af_inventario/features/config/config_screen.dart';
import 'package:spec_af_inventario/features/edificios/ambientes_screen.dart';
import 'package:spec_af_inventario/features/edificios/edificios_screen.dart';
import 'package:spec_af_inventario/features/etiquetas/etiquetas_screen.dart';
import 'package:spec_af_inventario/features/exportar/exportar_screen.dart';
import 'package:spec_af_inventario/features/home/home_screen.dart';
import 'package:spec_af_inventario/features/paquetes/carpeta_trabajo_screen.dart';
import 'package:spec_af_inventario/features/paquetes/paquetes_screen.dart';
import 'package:spec_af_inventario/features/reportes/reportes_screen.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

final _out = Platform.environment['CAPTURAS_OUT'];
final _clave = GlobalKey();

Future<void> _fuentes() async {
  final root = Platform.environment['FLUTTER_ROOT'] ?? '/opt/sdk/flutter';
  final dir = '$root/bin/cache/artifacts/material_fonts';
  Future<ByteData> f(String n) async => ByteData.sublistView(File('$dir/$n').readAsBytesSync());
  final roboto = FontLoader('Roboto');
  for (final n in ['Roboto-Regular.ttf', 'Roboto-Medium.ttf', 'Roboto-Bold.ttf', 'Roboto-Italic.ttf', 'Roboto-Light.ttf']) {
    roboto.addFont(f(n));
  }
  await roboto.load();
  // El entorno de prueba no trae fuente monoespaciada: se sustituye por Roboto solo para la captura.
  final mono = FontLoader('monospace')..addFont(f('Roboto-Bold.ttf'));
  await mono.load();
  final iconos = FontLoader('MaterialIcons')..addFont(f('MaterialIcons-Regular.otf'));
  await iconos.load();
}

Future<void> _reposo(WidgetTester t, {int veces = 8}) async {
  for (var i = 0; i < veces; i++) {
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 120)));
    await t.pump(const Duration(milliseconds: 120));
  }
}

const _admin = Usuario(id: 1, usuario: 'jblanco', nombre: 'Jaime Blanco', cargo: 'Consultor', rol: kRolAdmin);

Future<void> _mostrar(WidgetTester t, Widget pantalla) async {
  t.view.physicalSize = const Size(1080, 2200);
  t.view.devicePixelRatio = 2.75;
  await t.pumpWidget(ProviderScope(
    overrides: [sesionProvider.overrideWith((ref) => _admin)],
    child: RepaintBoundary(key: _clave, child: MaterialApp(debugShowCheckedModeBanner: false, theme: temaJb(), home: pantalla)),
  ));
  await _reposo(t);
}

Future<void> _captura(WidgetTester t, String nombre) async {
  await t.pump(const Duration(milliseconds: 400));
  final b = t.renderObject<RenderRepaintBoundary>(find.byKey(_clave));
  await t.runAsync(() async {
    final img = await b.toImage(pixelRatio: 2);
    final bd = await img.toByteData(format: ui.ImageByteFormat.png);
    File('$_out/$nombre.png').writeAsBytesSync(bd!.buffer.asUint8List());
  });
}

Future<void> _elegir(WidgetTester t, int indiceDropdown, String texto) async {
  await t.tap(find.byType(DropdownButtonFormField<int>).at(indiceDropdown));
  await t.pump(const Duration(milliseconds: 400));
  await t.tap(find.textContaining(texto).last);
  await _reposo(t, veces: 3);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  sqfliteFfiInit();
  kAnimacionesContinuas = false;
  late Directory docs;
  late Repository repo;
  late AlmacenRepository alm;
  late int idEdif, idAmb1, idAmb2, idAmb3, idVeh, idInm;
  late int idVehiculo, idInmueble, idAnulado;

  setUpAll(() async {
    if (_out == null) return;
    Directory(_out!).createSync(recursive: true);
    await _fuentes();
    docs = Directory.systemTemp.createTempSync('jb_docs');
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('plugins.flutter.io/path_provider'), (c) async => docs.path);
    Directory(p.join(docs.path, 'fotos')).createSync(recursive: true);
    Directory(p.join(docs.path, 'config')).createSync(recursive: true);
    for (var i = 1; i <= 3; i++) {
      File('docs/ejemplos/foto_ejemplo_$i.jpg').copySync(p.join(docs.path, 'fotos', 'af_INV1_$i.jpg'));
    }
    File('docs/ejemplos/logo_ejemplo.png').copySync(p.join(docs.path, 'config', 'logo.png'));

    final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath,
        options: OpenDatabaseOptions(
          singleInstance: false,
          version: AppDatabase.versionEsquema,
          onConfigure: (d) => d.execute('PRAGMA foreign_keys = ON'),
          onCreate: AppDatabase.crearEsquema,
        ));
    AppDatabase.instance.usar(db);
    repo = Repository(AppDatabase.instance);
    alm = AlmacenRepository(repo);
    await repo.setEntidad(const ConfigEntidad(
      nombre: 'Gobierno Autónomo Municipal de Sorata',
      sigla: 'GAMS',
      logo: 'config/logo.png',
      logoEjecutora: 'config/logo.png',
      ejecutora: 'Jaime Blanco · Consultor Administrativo Financiero',
      pieDireccion: 'La Paz, Calle Ejemplo N° 50',
      pieEmail: 'contacto@ejemplo.bo',
      pieCelular: '70000000',
      codInventariador: 'INV1',
      nombreInventariador: 'Luis Flores',
      moduloAlmacen: true,
      unidadAf: 'Unidad de Activos Fijos',
      jefeUnidadAf: 'Lic. María Choque',
      cargoJefeUnidadAf: 'Responsable de Activos Fijos',
      almacenCodEdif: '001',
      almacenCodAmb: '09',
    ));
    final svc = ExcelService(repo);
    File('docs/ejemplos/plantilla_catalogo_contable.xlsx').writeAsBytesSync(ExcelService.plantillaCatalogo());
    await svc.importarCatalogo(ExcelService.plantillaCatalogo());
    // Edificio del almacén y edificio de trabajo
    final idAlm = await repo.guardarEdificio({'cod_edif': '1', 'descripcion': 'ALCALDÍA MUNICIPAL', 'sector': 'ADMINISTRATIVO', 'responsable': 'Lic. María Choque', 'cargo': 'Responsable de Activos Fijos'});
    await repo.guardarAmbiente({'id_edificio': idAlm, 'cod_amb': '9', 'des_ambiente': 'ALMACÉN DE ACTIVOS FIJOS'});
    idEdif = await repo.guardarEdificio({
      'cod_edif': '25', 'descripcion': 'ESTABLECIMIENTO DE SALUD COCOYO', 'sector': 'SALUD',
      'ubicacion_gps': '-15.775800,-68.640200', 'direccion': 'Comunidad Cocoyo', 'responsable': 'Juana Quispe', 'cargo': 'Directora',
    });
    idAmb1 = await repo.guardarAmbiente({'id_edificio': idEdif, 'cod_amb': '1', 'des_ambiente': 'SALA DE ESPERA 1'});
    idAmb2 = await repo.guardarAmbiente({'id_edificio': idEdif, 'cod_amb': '2', 'des_ambiente': 'FARMACIA 2', 'responsable': 'Pedro Mamani'});
    idAmb3 = await repo.guardarAmbiente({'id_edificio': idEdif, 'cod_amb': '3', 'des_ambiente': 'CONSULTORIO 3', 'responsable': 'Dra. Rosa Condori'});
    idVeh = await repo.guardarEdificio({'cod_edif': '30', 'descripcion': 'PATIO DE MAQUINARIA MUNICIPAL', 'sector': 'ADMINISTRATIVO', 'responsable': 'Ing. Carlos Rojas', 'cargo': 'Director de Obras'});
    idInm = idVeh;
    final idAmbPatio = await repo.guardarAmbiente({'id_edificio': idVeh, 'cod_amb': '1', 'des_ambiente': 'PLAYA DE ESTACIONAMIENTO'});
    final cuentas = {for (final c in await repo.cuentas()) c['cod_cta']: c['id_cta'] as int};
    Future<int> aux(String cta, String cod) async =>
        (await repo.auxiliares(cuentas[cta]!)).firstWhere((x) => int.parse(x['cod_aux'] as String) == int.parse(cod))['id_aux_cta'] as int;
    Map<String, Object?> d(int amb, String cta, int a, String desc, {int? edif}) =>
        {'id_edificio': edif ?? idEdif, 'id_ambiente': amb, 'id_cta': cuentas[cta], 'id_aux_cta': a, 'descripcion': desc, 'estado': kEstadoPendiente, 'ficha_completa': 0};
    await repo.crearLote([
      (datos: d(idAmb1, '01', await aux('01', '02'), 'SILLAS'), copias: 4),
      (datos: d(idAmb1, '01', await aux('01', '01'), 'ESCRITORIOS'), copias: 2),
      (datos: d(idAmb2, '01', await aux('01', '03'), 'ESTANTES'), copias: 2),
      (datos: d(idAmb3, '04', await aux('04', '01'), 'CAMILLAS'), copias: 2),
    ]);
    final todos = await repo.activos();
    var i = 0;
    for (final a in todos.take(6)) {
      await repo.actualizarActivo(a['id_activo'] as int, {
        'estado': i == 4 ? 'REGULAR' : 'BUENO', 'material': i < 4 ? 'METAL' : 'MADERA', 'color': 'GRIS', 'marca': 'SIN MARCA',
        'alto': 0.9, 'ancho': 0.5, 'largo': 0.5, 'costo_unit': 250, 'des_responsable': 'Juana Quispe', 'cargo_responsable': 'Directora',
        'foto_1': 'fotos/af_INV1_1.jpg', 'foto_2': 'fotos/af_INV1_2.jpg', 'foto_3': 'fotos/af_INV1_3.jpg', 'ficha_completa': 1, 'sticker_impreso': 0,
      });
      i++;
    }
    // Vehículo e inmueble con ficha técnica
    final rv = await repo.crearLote([
      (datos: d(idAmbPatio, '05', await aux('05', '02'), 'VAGONETA TOYOTA HILUX', edif: idVeh), copias: 1),
    ]);
    idVehiculo = rv.single.id;
    await repo.actualizarActivo(idVehiculo, {
      'estado': 'BUENO', 'marca': 'TOYOTA', 'color': 'BLANCO', 'serie': 'MR0EX3CB4K0123456', 'costo_unit': 245000, 'ficha_completa': 1,
      'foto_1': 'fotos/af_INV1_1.jpg', 'foto_2': 'fotos/af_INV1_2.jpg', 'foto_3': 'fotos/af_INV1_3.jpg', 'foto_4': 'fotos/af_INV1_1.jpg',
      'datos_tec': codificarDatosTec({
        'placa': '3456-XYZ', 'clase': 'VAGONETA', 'categoria': 'LIVIANO', 'modelo': 'HILUX 4x4 DC', 'anio': '2019',
        'chasis': 'MR0EX3CB4K0123456', 'motor': '1GD0123456', 'combustible': 'DIÉSEL', 'cilindrada': '2.8 L', 'transmision': 'MANUAL', 'traccion': '4x4',
        'pasajeros': '5', 'capacidad_carga': '1', 'kilometraje': '86500', 'unidad_uso': 'KILÓMETROS', 'est_motor': 'BUENO', 'est_carroceria': 'REGULAR',
        'est_neumaticos': 'REGULAR', 'est_electrico': 'BUENO', 'est_cabina': 'BUENO', 'funciona': 'OPERATIVO', 'fecha_adq': '2019-08-14',
        'valor_adq': '245000', 'vida_util': '10', 'vida_restante': '5', 'valor_mercado': '150000', 'equipamiento': 'Llanta de auxilio, gata, extintor, botiquín.',
      }),
    });
    final ri = await repo.crearLote([
      (datos: d(idAmbPatio, '06', await aux('06', '01'), 'CENTRO DE SALUD COCOYO (EDIFICACIÓN)', edif: idInm), copias: 1),
    ]);
    idInmueble = ri.single.id;
    await repo.actualizarActivo(idInmueble, {
      'estado': 'BUENO', 'costo_unit': 1850000, 'ficha_completa': 1,
      'foto_1': 'fotos/af_INV1_1.jpg', 'foto_2': 'fotos/af_INV1_2.jpg', 'foto_3': 'fotos/af_INV1_3.jpg', 'foto_4': 'fotos/af_INV1_2.jpg',
      'datos_tec': codificarDatosTec({for (final c in camposInmueble.take(12)) c.clave: c.opciones.isNotEmpty ? c.opciones.first : (c.tipo == TipoCampo.numero ? '120' : 'Dato de ejemplo')}),
    });
    // Código anulado (sticker impreso con error)
    final act = (await repo.activos()).where((a) => a['id_ambiente'] == idAmb3).first;
    idAnulado = act['id_activo'] as int;
    await repo.marcarEtiquetasImpresas([idAnulado]);
    await repo.anularActivo(idAnulado, 'Sticker dañado o ilegible', usuario: 'jblanco', reponer: true);
    // Almacén
    final acta = await alm.crearActaProveedor(
      fecha: DateTime(2026, 12, 10),
      proveedor: 'MUEBLES ALTIPLANO S.R.L.',
      nit: '1020304050',
      docNumero: 'OC-045/2026',
      unidadSolicitante: 'Establecimiento de Salud Cocoyo',
      lugar: 'Almacén central de la Alcaldía',
      entregaNombre: 'Roberto Alanoca',
      entregaCi: '4567890 LP',
      comision: const [(nombre: 'Lic. María Choque', cargo: 'Responsable de Activos Fijos'), (nombre: 'Ing. Pablo Ticona', cargo: 'Técnico de Obras')],
      items: [
        ItemRecepcion(idAuxCta: await aux('01', '02'), descripcion: 'SILLA FIJA DE METAL', marca: 'ALTIPLANO', modelo: 'SF-100', cantidad: 5, costoUnit: 320),
        ItemRecepcion(idAuxCta: await aux('04', '01'), descripcion: 'CAMILLA DE EXAMEN', marca: 'MEDIC', modelo: 'CE-2', cantidad: 2, costoUnit: 1850),
      ],
      usuario: 'almacen',
    );
    final alAmb = (await repo.ambientes((await repo.edificios()).firstWhere((e) => e['cod_edif'] == '001')['id_edificio'] as int)).single['id_ambiente'] as int;
    final alEd = (await repo.edificios()).firstWhere((e) => e['cod_edif'] == '001')['id_edificio'] as int;
    final ing = await alm.registrarIngreso(idActa: acta, fecha: DateTime(2026, 12, 11), idEdificio: alEd, idAmbiente: alAmb, usuario: 'almacen');
    await alm.registrarSalida(
      fecha: DateTime(2026, 12, 15),
      idsActivos: ing.idsActivos.take(3).toList(),
      idEdificioDestino: idEdif,
      idAmbienteDestino: idAmb2,
      unidadSolicitante: 'Establecimiento de Salud Cocoyo',
      receptorNombre: 'Juana Quispe',
      receptorCargo: 'Directora',
      solicitud: 'CITE-SOL-112/2026',
      entregaNombre: 'Lic. María Choque',
      entregaCargo: 'Responsable de Activos Fijos',
      usuario: 'almacen',
    );
    // Nuevas adquisiciones codificadas: 2 con ficha y fotos completas (listas) y 1 pendiente
    for (final (desc, lista) in [('COMPUTADORA PORTÁTIL', true), ('IMPRESORA LÁSER', true), ('ESCRITORIO DE MADERA', false)]) {
      await repo.crearActivos({
        'id_edificio': alEd, 'id_ambiente': alAmb, 'id_cta': cuentas['01'], 'id_aux_cta': await aux('01', '02'),
        'descripcion': desc, 'estado': 'NUEVO', 'costo_unit': 3200, 'marca': 'GENERICA', 'situacion': kSitPorIngresar,
        'ficha_completa': lista ? 1 : 0, 'foto_1': lista ? 'fotos/ejemplo.jpg' : null,
      });
    }
  });

  tearDownAll(() async {
    if (_out != null) await AppDatabase.instance.cerrar();
  });

  final skip = _out == null ? 'defina CAPTURAS_OUT' : false;

  testWidgets('acceso: presentación, login, administrador, activación', (t) async {
    await _mostrar(t, const PantallaPresentacion());
    await _captura(t, '00a_presentacion');
    await _mostrar(t, const CrearAdminScreen());
    await _captura(t, '00b_crear_admin');
    await _mostrar(t, const LoginScreen());
    await _captura(t, '00c_login');
    final lic = (await t.runAsync(() => LicenciaService(AppDatabase.instance).estado()))!;
    await _mostrar(t, ActivacionScreen(info: lic));
    await _captura(t, '00d_activacion');
  }, skip: skip != false);

  testWidgets('inicio', (t) async {
    await _mostrar(t, const HomeScreen());
    await _captura(t, '01_inicio');
  }, skip: skip != false);

  testWidgets('configuración', (t) async {
    await _mostrar(t, const ConfigScreen());
    await _captura(t, '02a_config_entidad');
    await t.tap(find.text('Codificación'));
    await _reposo(t, veces: 4);
    await _captura(t, '02b_config_codificacion');
    await t.tap(find.text('Equipo'));
    await _reposo(t, veces: 4);
    await _captura(t, '02c_config_equipo');
    await t.tap(find.text('Usuarios'));
    await _reposo(t, veces: 4);
    await _captura(t, '02d_config_usuarios');
    await t.tap(find.text('Unidad AF'));
    await _reposo(t, veces: 4);
    await _captura(t, '02e_config_unidad_af');
  }, skip: skip != false);

  testWidgets('edificios y ambientes', (t) async {
    await _mostrar(t, const EdificiosScreen());
    await _captura(t, '03a_edificios');
    final e = (await t.runAsync(() => repo.edificios()))!.firstWhere((x) => x['cod_edif'] == '025');
    await _mostrar(t, AmbientesScreen(edificio: e));
    await _captura(t, '03c_ambientes');
    await t.tap(find.text('Ambiente'));
    await _reposo(t, veces: 4);
    await t.tap(find.byType(DropdownButtonFormField<String>).last);
    await _reposo(t, veces: 3);
    await _captura(t, '03d_responsable_lista');
  }, skip: skip != false);

  testWidgets('catálogo contable', (t) async {
    await _mostrar(t, const CatalogoScreen());
    await t.tap(find.text('EQUIPO DE TRANSPORTE, TRACCION Y ELEVACION'));
    await _reposo(t, veces: 4);
    await _captura(t, '04a_catalogo');
    await t.tap(find.byIcon(Icons.upload_file));
    await _reposo(t, veces: 3);
    await _captura(t, '04b_catalogo_menu');
  }, skip: skip != false);

  testWidgets('codificar ambiente con auxiliar nuevo', (t) async {
    await _mostrar(t, const CodificarScreen());
    await _captura(t, '05a_codificar_vacio');
    await _elegir(t, 0, 'ESTABLECIMIENTO DE SALUD COCOYO');
    await _elegir(t, 1, 'CONSULTORIO 3');
    await t.tap(find.text('Agregar'));
    await _reposo(t, veces: 4);
    await _captura(t, '05b_elegir_auxiliar');
    await t.tap(find.textContaining('Crear auxiliar nuevo'));
    await _reposo(t, veces: 5);
    await t.enterText(find.byType(TextField).last, 'LÁMPARAS CIALÍTICAS');
    await _reposo(t, veces: 3);
    await _captura(t, '05c_auxiliar_nuevo');
  }, skip: skip != false);

  testWidgets('etiquetas', (t) async {
    await _mostrar(t, EtiquetasScreen(idEdificio: idEdif, idAmbiente: idAmb1));
    await _captura(t, '06_etiquetas');
  }, skip: skip != false);

  testWidgets('fichas de activos', (t) async {
    await _mostrar(t, const ActivosScreen());
    await _captura(t, '07a_activos');
    final veh = (await t.runAsync<Fila?>(() => repo.activo(idVehiculo)))!;
    await _mostrar(t, ActivoForm(activo: veh));
    await t.drag(find.byType(ListView).first, const Offset(0, -1500));
    await _reposo(t, veces: 3);
    await _captura(t, '07b_ficha_vehiculo');
    await t.drag(find.byType(ListView).first, const Offset(0, -2200));
    await _reposo(t, veces: 3);
    await _captura(t, '07c_ficha_vehiculo_fotos');
    await _mostrar(t, ActivoDetalleScreen(idActivo: idAnulado));
    await _captura(t, '07d_detalle_anulado');
    final c = (await t.runAsync(() => repo.activos()))!.first;
    await _mostrar(t, ActivoDetalleScreen(idActivo: c['id_activo'] as int));
    await _captura(t, '07e_detalle_qr');
  }, skip: skip != false);

  testWidgets('reportes, paquetes y exportar', (t) async {
    await _mostrar(t, const ReportesScreen());
    await _captura(t, '08a_reportes');
    await _mostrar(t, ActaForm(idEdificio: idEdif));
    await _captura(t, '08b_acta_form');
    await _mostrar(t, const PaquetesScreen());
    await _captura(t, '09_paquetes');
    await _mostrar(t, const ExportarScreen());
    await _captura(t, '10_exportar');
    final entPlan = await t.runAsync(() => repo.getEntidad());
    await t.runAsync(() => repo.setEntidad(entPlan!.copyWith(plan: {
          'plan_cod_inv': 'INV2',
          'plan_inventariador': 'María Quispe',
          'plan_coordinador': 'Jaime Blanco',
          'plan_fecha_ini': '2026-12-22',
          'plan_fecha_fin': '2026-12-30',
          'plan_edificios': '001 Unidad Educativa Central (ambientes 01 a 12)',
          'plan_instrucciones': 'Fotografiar cada activo y completar la ficha de vehículos.',
        })));
    await _mostrar(t, const CarpetaTrabajoScreen());
    await _reposo(t, veces: 30);
    await _captura(t, '10b_carpeta_trabajo');
  }, skip: skip != false);

  testWidgets('almacén (Unidad de Activos Fijos)', (t) async {
    await _mostrar(t, const AlmacenHubScreen());
    await _captura(t, '11a_almacen_recepcion');
    await t.tap(find.text('Almacén'));
    await _reposo(t, veces: 4);
    await _captura(t, '11b_almacen_existencias');
    await t.tap(find.text('Documentos'));
    await _reposo(t, veces: 4);
    await _captura(t, '11c_almacen_documentos');
    await t.tap(find.text('Kardex'));
    await _reposo(t, veces: 6);
    await _captura(t, '11f_kardex');
    await _mostrar(t, const ActaProveedorForm());
    await _captura(t, '11d_acta_proveedor');
    final pend = (await t.runAsync(() => alm.porRecepcionar()))!.where(AlmacenRepository.listoParaRecepcion).toList();
    await _mostrar(t, RecepcionForm(activos: pend));
    await _captura(t, '11g_recepcion_form');
    final ids = [for (final a in (await t.runAsync(() => alm.existencias()))!) a['id_activo'] as int];
    await _mostrar(t, SalidaForm(ids: ids));
    await _captura(t, '11e_salida');
  }, skip: skip != false);

  testWidgets('prueba vencida (último)', (t) async {
    final bloqueada = (await t.runAsync(() => LicenciaService(AppDatabase.instance, ahora: () => DateTime.now().add(const Duration(days: 40))).estado()))!;
    await _mostrar(t, ActivacionScreen(info: bloqueada, bloqueada: true));
    await _captura(t, '00e_prueba_vencida');
  }, skip: skip != false);

  test('PDF de muestra', () async {
    final cfg = await repo.getEntidad();
    final logo = File('docs/ejemplos/logo_ejemplo.png').readAsBytesSync();
    final activos = await repo.activos();
    File('$_out/pdf_etiquetas.pdf').writeAsBytesSync(await EtiquetasPdf.generar(activos, cfg, logoBytes: logo));
    File('$_out/pdf_asignacion.pdf').writeAsBytesSync(await ReporteAsignacionPdf.generar(
        [(nombre: 'ESTABLECIMIENTO DE SALUD COCOYO', filas: await repo.asignacionFilas(idEdif))], cfg));
    File('$_out/pdf_acta.pdf').writeAsBytesSync(await ActaVisitaPdf.generar(
      cfg: cfg,
      edificio: 'ESTABLECIMIENTO DE SALUD COCOYO',
      sectorTipo: 'Establecimiento de Salud',
      fecha: DateTime(2026, 12, 17),
      ambientes: await repo.ambientesResumen(idEdif),
      firmantes: const [Firmante('Juana Quispe', 'Directora'), Firmante('Luis Flores', 'Inventariador')],
      logoEntidadBytes: logo,
      logoEjecutoraBytes: logo,
    ));
    File('$_out/pdf_ficha_vehiculo.pdf').writeAsBytesSync(await FichaActivoPdf.generar((await repo.activo(idVehiculo))!, cfg));
    File('$_out/pdf_ficha_inmueble.pdf').writeAsBytesSync(await FichaActivoPdf.generar((await repo.activo(idInmueble))!, cfg));
    File('$_out/pdf_ficha_general.pdf').writeAsBytesSync(await FichaActivoPdf.generar(activos.firstWhere((a) => a['ficha_completa'] == 1 && a['tipo_ficha'] == 'GENERAL'), cfg));
    File('$_out/pdf_anulados.pdf').writeAsBytesSync(await ReporteAnuladosPdf.generar(await repo.anulados(), cfg, filtroTexto: 'Todos los edificios'));
    for (final doc in await alm.documentos()) {
      final tipo = doc['tipo'] as String;
      File('$_out/pdf_almacen_$tipo.pdf').writeAsBytesSync(await AlmacenPdf.generar(doc, await alm.items(doc['id_doc'] as int), cfg));
    }
    File('$_out/pdf_kardex.pdf').writeAsBytesSync(await KardexPdf.generar(await alm.kardex(), cfg));
    // Excel de ejemplos para docs/ejemplos
    final cat = await ExcelService(repo).exportarCatalogo();
    File('$_out/catalogo_exportado.xlsx').writeAsBytesSync(cat);
  }, skip: _out == null ? 'defina CAPTURAS_OUT' : false);
}
