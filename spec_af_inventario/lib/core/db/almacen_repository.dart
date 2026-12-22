import 'dart:convert';

import 'package:sqflite/sqflite.dart';

import '../utils/codificacion.dart';
import 'repository.dart';

const kDocActaProv = 'ACTA_PROV';
const kDocIngreso = 'INGRESO';
const kDocSalida = 'SALIDA';
const kDocActaUnidad = 'ACTA_UNIDAD';

/// Situación de un activo nuevo ya codificado que espera su recepción en almacén.
const kSitPorIngresar = 'POR_INGRESAR';

class KardexMov {
  final DateTime fecha;
  final String documento;
  final String detalle;
  final bool esIngreso;
  int cantidad = 0;
  double valor = 0;
  int saldoCant = 0;
  double saldoValor = 0;
  final List<String> codigos = [];
  KardexMov({required this.fecha, required this.documento, required this.detalle, required this.esIngreso});
}

/// Kardex de un auxiliar contable: ingresos, salidas y saldo.
class KardexAux {
  final int idAux;
  final String codCta, codAux, desAux, desCuenta;
  final List<KardexMov> movs = [];
  KardexAux({required this.idAux, required this.codCta, required this.codAux, required this.desAux, required this.desCuenta});
  int get entradas => movs.where((m) => m.esIngreso).fold(0, (a, m) => a + m.cantidad);
  int get salidas => movs.where((m) => !m.esIngreso).fold(0, (a, m) => a + m.cantidad);
  int get saldo => entradas - salidas;
  double get saldoValor => movs.isEmpty ? 0 : movs.last.saldoValor;
  String get codigoContable => '$codCta$codAux';
}

String nombreDoc(String tipo) => switch (tipo) {
      kDocActaProv => 'Acta de Conformidad de Entrega (Proveedor)',
      kDocIngreso => 'Formulario de Ingreso a Almacén de Activos Fijos',
      kDocSalida => 'Formulario de Salida de Almacén de Activos Fijos',
      kDocActaUnidad => 'Acta de Conformidad de Entrega (Unidad Solicitante)',
      _ => tipo,
    };

String prefijoDoc(String tipo) => switch (tipo) {
      kDocActaProv => 'ACP',
      kDocIngreso => 'IAF',
      kDocSalida => 'SAF',
      kDocActaUnidad => 'ACE',
      _ => 'DOC',
    };

/// Número legible: `IAF-0003/2026`.
String numeroDoc(Fila d) =>
    '${prefijoDoc(d['tipo'] as String)}-${(d['numero'] as num).toInt().toString().padLeft(4, '0')}/${d['gestion']}';

class ItemRecepcion {
  final int idAuxCta;
  final String descripcion;
  final String? marca;
  final String? modelo;
  final int cantidad;
  final double costoUnit;
  const ItemRecepcion({
    required this.idAuxCta,
    required this.descripcion,
    this.marca,
    this.modelo,
    required this.cantidad,
    this.costoUnit = 0,
  });
}

/// Módulo de la Unidad de Activos Fijos: Acta de conformidad del proveedor → Ingreso a almacén
/// (codifica los activos nuevos) → Salida de almacén + Acta de entrega a la unidad solicitante.
class AlmacenRepository {
  AlmacenRepository(this._repo);
  final Repository _repo;

  Future<Database> get _db => _repo.database;

  Future<int> _siguienteNumero(DatabaseExecutor t, String tipo, int gestion) async {
    final r = await t.rawQuery('SELECT COALESCE(MAX(numero), 0) + 1 AS n FROM almacen_docs WHERE tipo = ? AND gestion = ?', [tipo, gestion]);
    return (r.first['n'] as num).toInt();
  }

  Future<int> _insertarDoc(DatabaseExecutor t, String tipo, DateTime fecha, Map<String, Object?> datos,
      {int? origen, required String usuario}) async {
    final gestion = fecha.year;
    return t.insert('almacen_docs', {
      'tipo': tipo,
      'numero': await _siguienteNumero(t, tipo, gestion),
      'gestion': gestion,
      'fecha': fecha.toIso8601String(),
      'id_doc_origen': origen,
      'datos': jsonEncode(datos),
      'estado': 'VIGENTE',
      'creado_por': usuario,
      'creado': DateTime.now().toIso8601String(),
    });
  }

  // ───────────────────────── Consultas ─────────────────────────
  Future<List<Fila>> documentos({String? tipo}) async {
    final d = await _db;
    return d.query('almacen_docs',
        where: tipo == null ? null : 'tipo = ?', whereArgs: tipo == null ? null : [tipo], orderBy: 'fecha DESC, id_doc DESC');
  }

  Future<Fila?> documento(int id) async {
    final r = await (await _db).query('almacen_docs', where: 'id_doc = ?', whereArgs: [id]);
    return r.isEmpty ? null : r.first;
  }

  static Map<String, dynamic> datosDe(Fila doc) {
    final j = doc['datos'] as String?;
    if (j == null || j.isEmpty) return {};
    return jsonDecode(j) as Map<String, dynamic>;
  }

  /// Ítems del documento con datos del auxiliar/cuenta para los PDF.
  Future<List<Fila>> items(int idDoc) async {
    final d = await _db;
    return d.rawQuery('''
SELECT i.*, x.des_auxiliar, x.cod_aux, c.cod_cta, c.descripcion_cuenta
FROM almacen_items i
LEFT JOIN aux_cta x ON x.id_aux_cta = i.id_aux_cta
LEFT JOIN cuentas c ON c.id_cta = x.id_cta
WHERE i.id_doc = ? ORDER BY i.id_item''', [idDoc]);
  }

  Future<Fila?> ingresoDeActa(int idActa) async {
    final r = await (await _db).query('almacen_docs',
        where: "tipo = 'INGRESO' AND id_doc_origen = ?", whereArgs: [idActa], limit: 1);
    return r.isEmpty ? null : r.first;
  }

  Future<List<Fila>> existencias() => _repo.activos(const ActivoFiltro(situacion: 'EN_ALMACEN'));

  /// Activos nuevos (adquisiciones) codificados que esperan su recepción: situación `POR_INGRESAR`.
  Future<List<Fila>> porRecepcionar() => _repo.activos(const ActivoFiltro(situacion: kSitPorIngresar));

  /// Un activo está listo para la conformidad cuando su ficha técnica está completa y tiene al menos una foto.
  static bool listoParaRecepcion(Fila a) =>
      (a['ficha_completa'] as num?) == 1 && (a['foto_1'] ?? '').toString().isNotEmpty;

  /// Motivo por el que un activo aún no puede recepcionarse (`null` si está listo).
  static String? faltante(Fila a) {
    final f = <String>[];
    if ((a['ficha_completa'] as num?) != 1) f.add('ficha técnica');
    if ((a['foto_1'] ?? '').toString().isEmpty) f.add('fotografías');
    return f.isEmpty ? null : 'Falta: ${f.join(' y ')}';
  }

  // ───────────── Recepción de activos ya codificados (acta de conformidad + ingreso en un solo paso) ─────────────
  /// Recepciona activos que ya completaron la inventariación, codificación y ficha con fotos:
  /// genera el Acta de Conformidad del proveedor y el Formulario de Ingreso a Almacén (con el código ya asignado)
  /// y pasa los activos a situación EN_ALMACEN. Alimenta el Kardex. No recodifica: se conserva el código del sticker.
  Future<({int idActa, int idIngreso, int n})> recepcionarActivos({
    required List<int> idsActivos,
    required DateTime fecha,
    required String proveedor,
    String nit = '',
    String docTipo = 'ORDEN DE COMPRA',
    String docNumero = '',
    String unidadSolicitante = '',
    String lugar = '',
    String entregaNombre = '',
    String entregaCi = '',
    List<({String nombre, String cargo})> comision = const [],
    String observaciones = '',
    String usuario = '',
  }) async {
    if (proveedor.trim().isEmpty) throw CodificacionException('Indique el nombre del proveedor.');
    if (idsActivos.isEmpty) throw CodificacionException('Seleccione al menos un activo para recepcionar.');
    final activos = await _repo.activosPorIds(idsActivos);
    for (final a in activos) {
      if ((a['situacion'] ?? 'EN_USO') != kSitPorIngresar) {
        throw CodificacionException('El activo ${a['codigo_fmt']} no está pendiente de recepción.');
      }
      final f = faltante(a);
      if (f != null) throw CodificacionException('El activo ${a['codigo_fmt']} no está listo. $f.');
    }
    final d = await _db;
    return d.transaction((t) async {
      final ubic = await t.rawQuery(
          'SELECT e.cod_edif, e.descripcion AS de, m.cod_amb, m.des_ambiente FROM ambientes m JOIN edificios e ON e.id_edificio = m.id_edificio WHERE m.id_ambiente = ?',
          [activos.first['id_ambiente']]);
      final idActa = await _insertarDoc(
          t,
          kDocActaProv,
          fecha,
          {
            'proveedor': proveedor.trim(),
            'nit': nit.trim(),
            'doc_tipo': docTipo,
            'doc_numero': docNumero.trim(),
            'unidad_solicitante': unidadSolicitante.trim(),
            'lugar': lugar.trim(),
            'entrega_nombre': entregaNombre.trim(),
            'entrega_ci': entregaCi.trim(),
            'comision': [for (final c in comision) {'nombre': c.nombre, 'cargo': c.cargo}],
            'observaciones': observaciones.trim(),
            'activos_codificados': true,
          },
          usuario: usuario);
      final idIng = await _insertarDoc(
          t,
          kDocIngreso,
          fecha,
          {
            'acta_numero': '',
            'proveedor': proveedor.trim(),
            'doc_respaldo': '$docTipo $docNumero'.trim(),
            'unidad_solicitante': unidadSolicitante.trim(),
            'ubicacion': ubic.isEmpty ? '' : '${ubic.first['cod_edif']}-${ubic.first['cod_amb']} · ${ubic.first['de']} / ${ubic.first['des_ambiente']}',
            'observaciones': observaciones.trim(),
          },
          origen: idActa,
          usuario: usuario);
      final acta = (await t.query('almacen_docs', where: 'id_doc = ?', whereArgs: [idActa])).first;
      final datosIng = jsonDecode((await t.query('almacen_docs', columns: ['datos'], where: 'id_doc = ?', whereArgs: [idIng])).first['datos'] as String) as Map<String, dynamic>;
      datosIng['acta_numero'] = numeroDoc(acta);
      await t.update('almacen_docs', {'datos': jsonEncode(datosIng)}, where: 'id_doc = ?', whereArgs: [idIng]);
      for (final a in activos) {
        final fila = {
          'id_aux_cta': a['id_aux_cta'],
          'id_activo': a['id_activo'],
          'descripcion': a['descripcion'],
          'marca': a['marca'],
          'modelo': null,
          'serie': a['serie'],
          'cantidad': 1,
          'costo_unit': a['costo_unit'] ?? 0,
          'cod_nuevo': a['codigo_fmt'],
        };
        await t.insert('almacen_items', {'id_doc': idActa, ...fila});
        await t.insert('almacen_items', {'id_doc': idIng, ...fila});
        await t.update(
            'activos_fijos', {'situacion': 'EN_ALMACEN', 'fecha_modificacion': DateTime.now().toIso8601String()},
            where: 'id_activo = ?', whereArgs: [a['id_activo']]);
      }
      await t.update('almacen_docs', {'estado': 'INGRESADO'}, where: 'id_doc = ?', whereArgs: [idActa]);
      return (idActa: idActa, idIngreso: idIng, n: activos.length);
    });
  }

  // ───────────── Kardex por auxiliar contable ─────────────
  /// Movimientos (ingresos y salidas) agrupados por documento y auxiliar contable, con saldos acumulados
  /// en cantidad y en valor. Un [idAuxCta] nulo devuelve todos los auxiliares.
  Future<List<KardexAux>> kardex({int? idAuxCta}) async {
    final d = await _db;
    final r = await d.rawQuery('''
SELECT d.id_doc, d.tipo, d.fecha, d.numero, d.gestion, d.datos, d.estado, i.id_aux_cta, i.cantidad, i.costo_unit, i.cod_nuevo,
       x.cod_aux, x.des_auxiliar, c.cod_cta, c.descripcion_cuenta
FROM almacen_items i
JOIN almacen_docs d ON d.id_doc = i.id_doc
LEFT JOIN aux_cta x ON x.id_aux_cta = i.id_aux_cta
LEFT JOIN cuentas c ON c.id_cta = x.id_cta
WHERE d.tipo IN ('INGRESO','SALIDA') ${idAuxCta == null ? '' : 'AND i.id_aux_cta = ?'}
ORDER BY d.fecha, d.id_doc, i.id_item''', idAuxCta == null ? [] : [idAuxCta]);
    return calcularKardex(r);
  }

  /// Función pura (probada): agrupa y acumula los saldos.
  static List<KardexAux> calcularKardex(List<Fila> filas) {
    final porAux = <Object?, KardexAux>{};
    final porDoc = <String, KardexMov>{};
    for (final f in filas) {
      final aux = porAux.putIfAbsent(
          f['id_aux_cta'],
          () => KardexAux(
              idAux: (f['id_aux_cta'] as num?)?.toInt() ?? 0,
              codCta: '${f['cod_cta'] ?? ''}',
              codAux: '${f['cod_aux'] ?? ''}',
              desAux: '${f['des_auxiliar'] ?? ''}',
              desCuenta: '${f['descripcion_cuenta'] ?? ''}'));
      final tipo = f['tipo'] as String;
      final clave = '${f['id_aux_cta']}|${f['id_doc']}';
      var m = porDoc[clave];
      if (m == null) {
        final dt = datosDe({'datos': f['datos']});
        m = KardexMov(
            fecha: DateTime.parse(f['fecha'] as String),
            documento: numeroDoc({'tipo': tipo, 'numero': f['numero'], 'gestion': f['gestion']}),
            detalle: tipo == kDocIngreso ? 'Ingreso · ${dt['proveedor'] ?? ''}' : 'Salida · ${dt['unidad_solicitante'] ?? ''}',
            esIngreso: tipo == kDocIngreso);
        porDoc[clave] = m;
        aux.movs.add(m);
      }
      final cant = (f['cantidad'] as num?)?.toInt() ?? 1;
      final costo = (f['costo_unit'] as num?)?.toDouble() ?? 0;
      m.cantidad += cant;
      m.valor += cant * costo;
      final cod = '${f['cod_nuevo'] ?? ''}';
      if (cod.isNotEmpty) m.codigos.add(cod);
    }
    for (final a in porAux.values) {
      var q = 0;
      var v = 0.0;
      for (final m in a.movs) {
        if (m.esIngreso) {
          q += m.cantidad;
          v += m.valor;
        } else {
          q -= m.cantidad;
          v -= m.valor;
        }
        m.saldoCant = q;
        m.saldoValor = v;
      }
    }
    final l = porAux.values.toList()..sort((a, b) => (a.codCta + a.codAux).compareTo(b.codCta + b.codAux));
    return l;
  }

  // ───────────────────────── 1. Acta de conformidad del proveedor ─────────────────────────
  Future<int> crearActaProveedor({
    required DateTime fecha,
    required String proveedor,
    String nit = '',
    String docTipo = 'ORDEN DE COMPRA',
    String docNumero = '',
    String unidadSolicitante = '',
    String lugar = '',
    String entregaNombre = '',
    String entregaCi = '',
    List<({String nombre, String cargo})> comision = const [],
    String observaciones = '',
    required List<ItemRecepcion> items,
    String usuario = '',
  }) async {
    if (proveedor.trim().isEmpty) throw CodificacionException('Indique el nombre del proveedor.');
    if (items.isEmpty) throw CodificacionException('Agregue al menos un activo recibido.');
    final d = await _db;
    return d.transaction((t) async {
      final id = await _insertarDoc(
          t,
          kDocActaProv,
          fecha,
          {
            'proveedor': proveedor.trim(),
            'nit': nit.trim(),
            'doc_tipo': docTipo,
            'doc_numero': docNumero.trim(),
            'unidad_solicitante': unidadSolicitante.trim(),
            'lugar': lugar.trim(),
            'entrega_nombre': entregaNombre.trim(),
            'entrega_ci': entregaCi.trim(),
            'comision': [for (final c in comision) {'nombre': c.nombre, 'cargo': c.cargo}],
            'observaciones': observaciones.trim(),
          },
          usuario: usuario);
      for (final it in items) {
        await t.insert('almacen_items', {
          'id_doc': id,
          'id_aux_cta': it.idAuxCta,
          'descripcion': it.descripcion.trim(),
          'marca': it.marca,
          'modelo': it.modelo,
          'cantidad': it.cantidad,
          'costo_unit': it.costoUnit,
        });
      }
      return id;
    });
  }

  Future<void> eliminarActaSinIngreso(int idActa) async {
    if (await ingresoDeActa(idActa) != null) {
      throw CodificacionException('El acta ya tiene un ingreso a almacén: no se puede eliminar.');
    }
    await (await _db).delete('almacen_docs', where: 'id_doc = ?', whereArgs: [idActa]);
  }

  // ───────────────────────── 2. Ingreso a almacén (codifica) ─────────────────────────
  /// Registra el ingreso: crea un activo por cada unidad recibida, codificado en la ubicación
  /// indicada (por defecto el almacén; también puede ser el destino previsto), con estado NUEVO.
  Future<({int idDoc, List<int> idsActivos})> registrarIngreso({
    required int idActa,
    required DateTime fecha,
    required int idEdificio,
    required int idAmbiente,
    String observaciones = '',
    String usuario = '',
  }) async {
    final acta = await documento(idActa);
    if (acta == null || acta['tipo'] != kDocActaProv) throw CodificacionException('El acta de conformidad no existe.');
    if (await ingresoDeActa(idActa) != null) throw CodificacionException('Esta acta ya fue ingresada a almacén.');
    final datosActa = datosDe(acta);
    final itemsActa = await items(idActa);
    final d = await _db;
    return d.transaction((t) async {
      final ids = <int>[];
      final filas = <Map<String, Object?>>[];
      for (final it in itemsActa) {
        final aux = await t.query('aux_cta', where: 'id_aux_cta = ?', whereArgs: [it['id_aux_cta']]);
        final creados = await _repo.crearEnTransaccion(
            t,
            {
              'id_edificio': idEdificio,
              'id_ambiente': idAmbiente,
              'id_cta': aux.first['id_cta'],
              'id_aux_cta': it['id_aux_cta'],
              'descripcion': it['descripcion'],
              'marca': [it['marca'], it['modelo']].where((x) => (x as String?)?.trim().isNotEmpty == true).join(' ').trim().isEmpty
                  ? null
                  : [it['marca'], it['modelo']].where((x) => (x as String?)?.trim().isNotEmpty == true).join(' '),
              'cantidad': 1,
              'estado': 'NUEVO',
              'costo_unit': it['costo_unit'],
              'ficha_completa': 0,
              'situacion': 'EN_ALMACEN',
              'observacion': 'Ingreso por acta ${numeroDoc(acta)} · proveedor ${datosActa['proveedor'] ?? ''}',
            },
            (it['cantidad'] as num).toInt());
        for (final c in creados) {
          ids.add(c.id);
          filas.add({
            'id_aux_cta': it['id_aux_cta'],
            'id_activo': c.id,
            'descripcion': it['descripcion'],
            'marca': it['marca'],
            'modelo': it['modelo'],
            'cantidad': 1,
            'costo_unit': it['costo_unit'],
          });
        }
      }
      final ubic = await t.rawQuery(
          'SELECT e.cod_edif, e.descripcion AS de, m.cod_amb, m.des_ambiente FROM ambientes m JOIN edificios e ON e.id_edificio = m.id_edificio WHERE m.id_ambiente = ?',
          [idAmbiente]);
      final idDoc = await _insertarDoc(
          t,
          kDocIngreso,
          fecha,
          {
            'acta_numero': numeroDoc(acta),
            'proveedor': datosActa['proveedor'],
            'doc_respaldo': '${datosActa['doc_tipo'] ?? ''} ${datosActa['doc_numero'] ?? ''}'.trim(),
            'unidad_solicitante': datosActa['unidad_solicitante'],
            'ubicacion': ubic.isEmpty ? '' : '${ubic.first['cod_edif']}-${ubic.first['cod_amb']} · ${ubic.first['de']} / ${ubic.first['des_ambiente']}',
            'observaciones': observaciones.trim(),
          },
          origen: idActa,
          usuario: usuario);
      for (final f in filas) {
        final a = await t.rawQuery(
            'SELECT a.codigo_af, e.cod_edif, m.cod_amb, c.cod_cta, x.cod_aux FROM activos_fijos a '
            'JOIN edificios e ON e.id_edificio = a.id_edificio JOIN ambientes m ON m.id_ambiente = a.id_ambiente '
            'JOIN cuentas c ON c.id_cta = a.id_cta JOIN aux_cta x ON x.id_aux_cta = a.id_aux_cta WHERE a.id_activo = ?',
            [f['id_activo']]);
        final r = a.first;
        await t.insert('almacen_items', {
          'id_doc': idDoc,
          ...f,
          'cod_nuevo': Codificador.formatear(
              codEdif: '${r['cod_edif']}', codAmb: '${r['cod_amb']}', codCta: '${r['cod_cta']}', codAux: '${r['cod_aux']}', codigoAf: '${r['codigo_af']}'),
        });
      }
      await t.update('almacen_docs', {'estado': 'INGRESADO'}, where: 'id_doc = ?', whereArgs: [idActa]);
      return (idDoc: idDoc, idsActivos: ids);
    });
  }

  // ───────────────────────── 3. Salida de almacén + acta a la unidad solicitante ─────────────────────────
  /// Entrega activos del almacén a una unidad solicitante. Si el destino difiere de la ubicación
  /// actual del activo, se recodifica en el destino (el sticker queda pendiente de reimpresión).
  Future<({int idSalida, int idActa})> registrarSalida({
    required DateTime fecha,
    required List<int> idsActivos,
    required int idEdificioDestino,
    required int idAmbienteDestino,
    required String unidadSolicitante,
    required String receptorNombre,
    String receptorCargo = '',
    String solicitud = '',
    String entregaNombre = '',
    String entregaCargo = '',
    String observaciones = '',
    String usuario = '',
  }) async {
    if (idsActivos.isEmpty) throw CodificacionException('Seleccione al menos un activo del almacén.');
    if (unidadSolicitante.trim().isEmpty || receptorNombre.trim().isEmpty) {
      throw CodificacionException('Indique la unidad solicitante y quién recibe.');
    }
    final d = await _db;
    return d.transaction((t) async {
      final movs = <Map<String, Object?>>[];
      for (final id in idsActivos) {
        final r = await t.rawQuery('SELECT a.*, COALESCE(a.situacion, \'EN_USO\') AS sit FROM activos_fijos a WHERE a.id_activo = ?', [id]);
        if (r.isEmpty || r.first['sit'] != 'EN_ALMACEN') {
          throw CodificacionException('El activo ${r.isEmpty ? id : r.first['codigo_af']} no está en el almacén.');
        }
        final a = r.first;
        late final String anterior;
        late final String nuevo;
        if (a['id_edificio'] == idEdificioDestino && a['id_ambiente'] == idAmbienteDestino) {
          final c = await t.rawQuery(
              'SELECT e.cod_edif, m.cod_amb, c.cod_cta, x.cod_aux FROM activos_fijos a JOIN edificios e ON e.id_edificio = a.id_edificio '
              'JOIN ambientes m ON m.id_ambiente = a.id_ambiente JOIN cuentas c ON c.id_cta = a.id_cta JOIN aux_cta x ON x.id_aux_cta = a.id_aux_cta WHERE a.id_activo = ?',
              [id]);
          anterior = nuevo = Codificador.formatear(
              codEdif: '${c.first['cod_edif']}', codAmb: '${c.first['cod_amb']}', codCta: '${c.first['cod_cta']}', codAux: '${c.first['cod_aux']}', codigoAf: '${a['codigo_af']}');
          await t.update(
              'activos_fijos',
              {
                'situacion': 'EN_USO',
                'des_responsable': receptorNombre.trim(),
                'cargo_responsable': receptorCargo.trim().isEmpty ? null : receptorCargo.trim(),
                'fecha_modificacion': DateTime.now().toIso8601String(),
              },
              where: 'id_activo = ?',
              whereArgs: [id]);
        } else {
          final m = await _repo.reasignarUbicacionTx(t, id, idEdificioDestino, idAmbienteDestino);
          anterior = m.anterior;
          nuevo = m.nuevo;
          await t.update(
              'activos_fijos',
              {
                'des_responsable': receptorNombre.trim(),
                'cargo_responsable': receptorCargo.trim().isEmpty ? null : receptorCargo.trim(),
              },
              where: 'id_activo = ?',
              whereArgs: [id]);
        }
        movs.add({
          'id_activo': id,
          'id_aux_cta': a['id_aux_cta'],
          'descripcion': a['descripcion'],
          'marca': a['marca'],
          'serie': a['serie'],
          'cantidad': 1,
          'costo_unit': a['costo_unit'],
          'cod_anterior': anterior,
          'cod_nuevo': nuevo,
        });
      }
      final dest = await t.rawQuery(
          'SELECT e.cod_edif, e.descripcion AS de, m.cod_amb, m.des_ambiente FROM ambientes m JOIN edificios e ON e.id_edificio = m.id_edificio WHERE m.id_ambiente = ?',
          [idAmbienteDestino]);
      final datos = {
        'unidad_solicitante': unidadSolicitante.trim(),
        'receptor': receptorNombre.trim(),
        'cargo_receptor': receptorCargo.trim(),
        'solicitud': solicitud.trim(),
        'destino_edificio': dest.isEmpty ? '' : '${dest.first['cod_edif']} · ${dest.first['de']}',
        'destino_ambiente': dest.isEmpty ? '' : '${dest.first['cod_amb']} · ${dest.first['des_ambiente']}',
        'entrega_nombre': entregaNombre.trim(),
        'entrega_cargo': entregaCargo.trim(),
        'observaciones': observaciones.trim(),
      };
      final idSalida = await _insertarDoc(t, kDocSalida, fecha, datos, usuario: usuario);
      final idActa = await _insertarDoc(t, kDocActaUnidad, fecha, datos, origen: idSalida, usuario: usuario);
      for (final m in movs) {
        await t.insert('almacen_items', {'id_doc': idSalida, ...m});
        await t.insert('almacen_items', {'id_doc': idActa, ...m});
      }
      return (idSalida: idSalida, idActa: idActa);
    });
  }
}
