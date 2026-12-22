import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/almacen_repository.dart' show kSitPorIngresar;
import '../../core/db/repository.dart';
import '../../core/models/ficha_tecnica.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

/// Alta o edición de un activo. En edición la ubicación contable y el código no cambian.
class ActivoForm extends ConsumerStatefulWidget {
  const ActivoForm({super.key, this.activo, this.idEdificio, this.idAmbiente});
  final Fila? activo;
  final int? idEdificio;
  final int? idAmbiente;
  @override
  ConsumerState<ActivoForm> createState() => _ActivoFormState();
}

class _ActivoFormState extends ConsumerState<ActivoForm> {
  final _form = GlobalKey<FormState>();
  static const _txt = ['codigo_ant', 'descripcion', 'color', 'marca', 'serie', 'des_responsable', 'cargo_responsable', 'observacion'];
  static const _num = ['cantidad', 'alto', 'ancho', 'largo', 'costo_unit'];
  late final Map<String, TextEditingController> _c;
  int? _idEdif, _idAmb;
  Fila? _aux; // auxiliar elegido (trae su cuenta)
  String? _estado;
  String? _material;
  bool _donacion = false;
  bool _nueva = false; // nueva adquisición: pasará por recepción e ingreso a almacén
  final _fotos = <String, String?>{'foto_1': null, 'foto_2': null, 'foto_3': null, 'foto_4': null, 'foto_serie': null};
  final _tec = <String, TextEditingController>{};
  Map<String, String> _tecInicial = {};
  String? _previo; // código formateado
  int _copias = 1;
  bool _guardando = false;

  bool get _edicion => widget.activo != null;

  /// Tipo de ficha efectivo: el del activo (edición) o el del auxiliar/cuenta elegido.
  String get _tipoFicha => _edicion ? ((widget.activo!['tipo_ficha'] as String?) ?? kFichaGeneral) : ((_aux?['tipo_efectivo'] as String?) ?? kFichaGeneral);
  bool get _fichaTecnica => _tipoFicha != kFichaGeneral;

  TextEditingController _tc(String k) => _tec.putIfAbsent(k, () => TextEditingController(text: _tecInicial[k] ?? ''));

  @override
  void initState() {
    super.initState();
    final a = widget.activo;
    String t(String k) => a?[k]?.toString() ?? '';
    _c = {
      for (final k in [..._txt, ..._num]) k: TextEditingController(text: t(k)),
    };
    if (a == null) {
      _c['cantidad']!.text = '1';
      _c['costo_unit']!.text = '0';
    } else {
      String limpio(String k) => (a[k] == null) ? '' : _fmt(a[k] as num);
      for (final k in ['alto', 'ancho', 'largo', 'costo_unit']) {
        _c[k]!.text = limpio(k);
      }
    }
    _idEdif = a?['id_edificio'] as int? ?? widget.idEdificio;
    _idAmb = a?['id_ambiente'] as int? ?? widget.idAmbiente;
    if (a != null) {
      _aux = {
        'id_cta': a['id_cta'], 'id_aux_cta': a['id_aux_cta'], 'cod_aux': a['cod_aux'],
        'des_auxiliar': a['des_auxiliar'], 'cod_cta': a['cod_cta'], 'descripcion_cuenta': a['descripcion_cuenta'],
        'tipo_efectivo': a['tipo_ficha'],
      };
    }
    final est = a?['estado'] as String?;
    _estado = (est == null || est == kEstadoPendiente) ? null : est;
    _material = a?['material'] as String?;
    _donacion = a?['donacion'] == 1;
    _nueva = a?['situacion'] == kSitPorIngresar;
    for (final k in _fotos.keys) {
      _fotos[k] = a?[k] as String?;
    }
    _tecInicial = decodificarDatosTec(a?['datos_tec'] as String?);
    _actualizarPrevio();
  }

  static String _fmt(num n) => n == n.truncate() ? n.toInt().toString() : n.toString();

  @override
  void dispose() {
    for (final c in [..._c.values, ..._tec.values]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _actualizarPrevio() async {
    if (_edicion) {
      _previo = widget.activo!['codigo_fmt'] as String;
      return;
    }
    if (_idEdif == null || _idAmb == null || _aux == null) {
      setState(() => _previo = null);
      return;
    }
    final c = await ref.read(repositoryProvider).previsualizarCodigo(_idEdif!, _idAmb!, _aux!['id_cta'] as int, _aux!['id_aux_cta'] as int);
    if (mounted) {
      setState(() {
        _previo = c?.formateado;
      });
    }
  }

  double? _d(String k) => double.tryParse(_c[k]!.text.trim().replaceAll(',', '.'));

  Future<void> _guardar() async {
    if (!_form.currentState!.validate()) return;
    if (_idEdif == null || _idAmb == null || _aux == null) {
      aviso(context, 'Seleccione edificio, ambiente y auxiliar contable.', error: true);
      return;
    }
    setState(() => _guardando = true);
    final datos = <String, Object?>{
      'id_edificio': _idEdif,
      'id_ambiente': _idAmb,
      'id_cta': _aux!['id_cta'],
      'id_aux_cta': _aux!['id_aux_cta'],
      'codigo_ant': nullSiVacio(_c['codigo_ant']!.text),
      'descripcion': _c['descripcion']!.text.trim(),
      'cantidad': int.tryParse(_c['cantidad']!.text.trim()) ?? 1,
      'estado': _estado,
      'ficha_completa': 1,
      'color': nullSiVacio(_c['color']!.text),
      'material': _material,
      'marca': nullSiVacio(_c['marca']!.text),
      'serie': nullSiVacio(_c['serie']!.text),
      'alto': _d('alto'),
      'ancho': _d('ancho'),
      'largo': _d('largo'),
      'costo_unit': _d('costo_unit') ?? 0,
      'donacion': _donacion ? 1 : 0,
      'des_responsable': nullSiVacio(_c['des_responsable']!.text),
      'cargo_responsable': nullSiVacio(_c['cargo_responsable']!.text),
      ..._fotos,
      if (_fichaTecnica) 'datos_tec': codificarDatosTec({for (final c in camposDe(_tipoFicha)) c.clave: _tc(c.clave).text}),
      'observacion': nullSiVacio(_c['observacion']!.text),
      if (_nueva) 'situacion': kSitPorIngresar else if (_edicion && widget.activo!['situacion'] == kSitPorIngresar) 'situacion': 'EN_USO',
    };
    final repo = ref.read(repositoryProvider);
    try {
      if (_edicion) {
        await repo.actualizarActivo(widget.activo!['id_activo'] as int, datos);
        ref.refrescar();
        if (mounted) Navigator.pop(context);
      } else {
        final codigos = await repo.crearActivos(datos, copias: _copias);
        ref.refrescar();
        if (!mounted) return;
        aviso(context, codigos.length == 1 ? 'Guardado: ${codigos.first}' : 'Guardados ${codigos.length}: ${codigos.first} … ${codigos.last}');
        Navigator.pop(context);
      }
    } catch (e) {
      if (mounted) {
        aviso(context, mensajeError(e), error: true);
        setState(() => _guardando = false);
      }
    }
  }

  List<Widget> _seccionesTecnicas(BuildContext context) {
    final out = <Widget>[];
    String? sec;
    out.add(const Divider(height: 32));
    out.add(Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(color: Theme.of(context).colorScheme.secondaryContainer, borderRadius: BorderRadius.circular(10)),
      child: Row(children: [
        const Ic(Icons.fact_check),
        const SizedBox(width: 8),
        Expanded(child: Text(_tipoFicha == kFichaVehiculo ? 'Ficha técnica para REVALÚO TÉCNICO del vehículo' : 'Ficha técnica para AVALÚO TÉCNICO del inmueble', style: const TextStyle(fontWeight: FontWeight.bold))),
      ]),
    ));
    for (final c in camposDe(_tipoFicha)) {
      if (c.seccion != sec) {
        sec = c.seccion;
        out.add(Padding(padding: const EdgeInsets.only(top: 14, bottom: 4), child: Text(c.seccion, style: Theme.of(context).textTheme.titleSmall?.copyWith(color: Theme.of(context).colorScheme.primary))));
      }
      final ctl = _tc(c.clave);
      final et = c.unidad == null ? c.etiqueta : '${c.etiqueta} (${c.unidad})';
      if (c.tipo == TipoCampo.opcion) {
        final v = c.opciones.contains(ctl.text) ? ctl.text : null;
        out.add(Padding(
          padding: const EdgeInsets.only(top: 8),
          child: DropdownButtonFormField<String>(
            value: v,
            isExpanded: true,
            decoration: InputDecoration(labelText: et),
            items: [for (final o in c.opciones) DropdownMenuItem(value: o, child: Text(o))],
            onChanged: (x) => ctl.text = x ?? '',
          ),
        ));
      } else {
        out.add(Padding(
          padding: const EdgeInsets.only(top: 8),
          child: TextFormField(
            controller: ctl,
            decoration: InputDecoration(labelText: et),
            keyboardType: c.tipo == TipoCampo.numero ? const TextInputType.numberWithOptions(decimal: true) : TextInputType.text,
            maxLines: c.tipo == TipoCampo.largo ? 3 : 1,
          ),
        ));
      }
    }
    out.add(const SizedBox(height: 12));
    return out;
  }

  @override
  Widget build(BuildContext context) {
    const sep = SizedBox(height: 12);
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const <Fila>[];
    final ambientes = _idEdif == null ? const <Fila>[] : (ref.watch(ambientesProvider(_idEdif!)).valueOrNull ?? const <Fila>[]);

    DropdownButtonFormField<int> combo(String et, int? valor, List<Fila> items, String idKey, String Function(Fila) texto, void Function(int?) alCambiar) {
      return DropdownButtonFormField<int>(
        key: ValueKey('$et$valor${items.length}'),
        initialValue: items.any((e) => e[idKey] == valor) ? valor : null,
        isExpanded: true,
        decoration: InputDecoration(labelText: '$et *'),
        items: items.map((e) => DropdownMenuItem<int>(value: e[idKey] as int, child: Text(texto(e), overflow: TextOverflow.ellipsis))).toList(),
        onChanged: _edicion ? null : alCambiar,
        validator: (v) => v == null ? 'Seleccione' : null,
      );
    }

    return Scaffold(
      appBar: AppBar(title: Text(_edicion ? 'Editar activo' : 'Nuevo activo')),
      body: Form(
        key: _form,
        child: ListView(padding: const EdgeInsets.all(16), children: espaciar([
          Card(
            color: Theme.of(context).colorScheme.primaryContainer,
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(children: [
                const Ic(Icons.qr_code_2),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    _previo == null ? 'Código: complete la ubicación' : 'Código: $_previo  (${_previo!.length}/15 caracteres)',
                    style: const TextStyle(fontFamily: 'monospace', fontSize: 16, fontWeight: FontWeight.bold),
                  ),
                ),
              ]),
            ),
          ),
          sep,
          combo('Edificio', _idEdif, edificios, 'id_edificio', (e) => '${e['cod_edif']} · ${e['descripcion']}', (v) {
            setState(() {
              _idEdif = v;
              _idAmb = null;
              final e = edificios.firstWhere((x) => x['id_edificio'] == v);
              if (_c['des_responsable']!.text.isEmpty) _c['des_responsable']!.text = e['responsable']?.toString() ?? '';
              if (_c['cargo_responsable']!.text.isEmpty) _c['cargo_responsable']!.text = e['cargo']?.toString() ?? '';
            });
            _actualizarPrevio();
          }),
          sep,
          combo('Ambiente', _idAmb, ambientes, 'id_ambiente', (m) => '${m['cod_amb']} · ${m['des_ambiente']}', (v) {
            setState(() => _idAmb = v);
            _actualizarPrevio();
          }),
          sep,
          InputDecorator(
            decoration: const InputDecoration(labelText: 'Auxiliar contable *'),
            child: ListTile(
              contentPadding: EdgeInsets.zero,
              dense: true,
              title: Text(_aux == null ? 'Toque para buscar (silla, mesa, camilla…)' : '${_aux!['cod_aux']} · ${_aux!['des_auxiliar']}'),
              subtitle: _aux == null ? null : Text('Cuenta contable: ${_aux!['cod_cta']} · ${_aux!['descripcion_cuenta']}'),
              trailing: _edicion ? const Ic(Icons.lock_outline) : const Ic(Icons.search),
              onTap: _edicion
                  ? null
                  : () async {
                      final r = await elegirAuxiliar(context);
                      if (r == null) return;
                      setState(() {
                        _aux = r;
                        if (_c['descripcion']!.text.trim().isEmpty) _c['descripcion']!.text = r['des_auxiliar'].toString();
                      });
                      _actualizarPrevio();
                    },
            ),
          ),
          const Divider(height: 32),
          TextFormField(controller: _c['descripcion'], decoration: const InputDecoration(labelText: 'Descripción *'), textCapitalization: TextCapitalization.characters, validator: requerido),
          sep,
          Row(children: [
            Expanded(child: TextFormField(controller: _c['cantidad'], decoration: const InputDecoration(labelText: 'Cantidad'), keyboardType: TextInputType.number, validator: soloDigitos)),
            const SizedBox(width: 12),
            Expanded(
              child: DropdownButtonFormField<String>(
                initialValue: _estado,
                decoration: const InputDecoration(labelText: 'Estado *'),
                items: kEstados.map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
                validator: (v) => v == null ? 'Seleccione' : null,
                onChanged: (v) => setState(() => _estado = v),
              ),
            ),
          ]),
          sep,
          Row(children: [
            Expanded(
              child: DropdownButtonFormField<String>(
                initialValue: _material,
                decoration: const InputDecoration(labelText: 'Material'),
                items: kMateriales.map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
                onChanged: (v) => setState(() => _material = v),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(child: TextFormField(controller: _c['marca'], decoration: const InputDecoration(labelText: 'Marca'))),
          ]),
          sep,
          TextFormField(controller: _c['color'], decoration: const InputDecoration(labelText: 'Color')),
          sep,
          Row(children: [
            Expanded(child: TextFormField(controller: _c['serie'], decoration: const InputDecoration(labelText: 'Serie'))),
            const SizedBox(width: 12),
            Expanded(child: TextFormField(controller: _c['codigo_ant'], decoration: const InputDecoration(labelText: 'Código anterior'))),
          ]),
          sep,
          Row(children: [
            for (final k in ['alto', 'ancho', 'largo']) ...[
              Expanded(child: TextFormField(controller: _c[k], decoration: InputDecoration(labelText: '${k[0].toUpperCase()}${k.substring(1)} (m)'), keyboardType: const TextInputType.numberWithOptions(decimal: true))),
              if (k != 'largo') const SizedBox(width: 8),
            ],
          ]),
          sep,
          TextFormField(controller: _c['costo_unit'], decoration: const InputDecoration(labelText: 'Costo unitario'), keyboardType: const TextInputType.numberWithOptions(decimal: true)),
          SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Proviene de donación'), value: _donacion, onChanged: (v) => setState(() => _donacion = v)),
          if (!_edicion || widget.activo!['situacion'] != 'EN_ALMACEN')
            SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Nueva adquisición (por ingresar a almacén)'), subtitle: const Text('Aparecerá en Unidad de Activos Fijos > Recepción cuando su ficha y fotos estén completas'), value: _nueva, onChanged: (v) => setState(() => _nueva = v)),
          TextFormField(controller: _c['des_responsable'], decoration: const InputDecoration(labelText: 'Responsable')),
          sep,
          TextFormField(controller: _c['cargo_responsable'], decoration: const InputDecoration(labelText: 'Cargo del responsable')),
          sep,
          TextFormField(controller: _c['observacion'], decoration: const InputDecoration(labelText: 'Observación'), maxLines: 2),
          const SizedBox(height: 16),
          if (_fichaTecnica) ..._seccionesTecnicas(context),
          Text(_fichaTecnica ? 'Fotografías: 4 vistas obligatorias del ${_tipoFicha == kFichaVehiculo ? 'vehículo' : 'inmueble'}' : 'Fotografías (se sugieren 3: general, detalle y placa/serie)', style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 8),
          Wrap(spacing: 12, runSpacing: 12, children: [
            for (var i = 0; i < (_fichaTecnica ? 4 : 3); i++)
              FotoPicker(etiqueta: etiquetasFotos(_tipoFicha)[i], ruta: _fotos['foto_${i + 1}'], prefijo: 'af', onChanged: (v) => setState(() => _fotos['foto_${i + 1}'] = v)),
            FotoPicker(etiqueta: 'Serie / placa', ruta: _fotos['foto_serie'], prefijo: 'af', onChanged: (v) => setState(() => _fotos['foto_serie'] = v)),
          ]),
          if (!_edicion) ...[
            const Divider(height: 32),
            Row(children: [
              const Expanded(child: Text('Crear en lote (copias idénticas con correlativos consecutivos)')),
              IconButton(onPressed: _copias > 1 ? () => setState(() => _copias--) : null, icon: const Ic(Icons.remove_circle_outline)),
              Text('$_copias'),
              IconButton(onPressed: _copias < 200 ? () => setState(() => _copias++) : null, icon: const Ic(Icons.add_circle_outline)),
            ]),
          ],
          const SizedBox(height: 16),
          FilledButton.icon(onPressed: _guardando ? null : _guardar, icon: const Ic(Icons.save), label: Text(_edicion ? 'Guardar cambios' : (_copias > 1 ? 'Guardar $_copias activos' : 'Guardar'))),
        ])),
      ),
    );
  }
}
