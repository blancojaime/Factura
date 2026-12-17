import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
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
  final _fotos = <String, String?>{'foto_1': null, 'foto_2': null, 'foto_3': null, 'foto_serie': null};
  String? _previo; // código formateado
  String? _previoDigitos;
  int _copias = 1;
  bool _guardando = false;

  bool get _edicion => widget.activo != null;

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
      };
    }
    final est = a?['estado'] as String?;
    _estado = (est == null || est == kEstadoPendiente) ? null : est;
    _material = a?['material'] as String?;
    _donacion = a?['donacion'] == 1;
    for (final k in _fotos.keys) {
      _fotos[k] = a?[k] as String?;
    }
    _actualizarPrevio();
  }

  static String _fmt(num n) => n == n.truncate() ? n.toInt().toString() : n.toString();

  @override
  void dispose() {
    for (final c in _c.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _actualizarPrevio() async {
    if (_edicion) {
      _previo = widget.activo!['codigo_fmt'] as String;
      _previoDigitos = widget.activo!['codigo_af'] as String;
      return;
    }
    if (_idEdif == null || _idAmb == null || _aux == null) {
      setState(() => _previo = _previoDigitos = null);
      return;
    }
    final c = await ref.read(repositoryProvider).previsualizarCodigo(_idEdif!, _idAmb!, _aux!['id_cta'] as int, _aux!['id_aux_cta'] as int);
    if (mounted) {
      setState(() {
        _previo = c?.formateado;
        _previoDigitos = c?.codigo;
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
      'observacion': nullSiVacio(_c['observacion']!.text),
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
        child: ListView(padding: const EdgeInsets.all(16), children: [
          Card(
            color: Theme.of(context).colorScheme.primaryContainer,
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(children: [
                const Icon(Icons.qr_code_2),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    _previo == null ? 'Código: complete la ubicación' : 'Código: $_previo  (${_previoDigitos?.length ?? 0}/15 dígitos)',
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
              trailing: _edicion ? const Icon(Icons.lock_outline) : const Icon(Icons.search),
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
          TextFormField(controller: _c['des_responsable'], decoration: const InputDecoration(labelText: 'Responsable')),
          sep,
          TextFormField(controller: _c['cargo_responsable'], decoration: const InputDecoration(labelText: 'Cargo del responsable')),
          sep,
          TextFormField(controller: _c['observacion'], decoration: const InputDecoration(labelText: 'Observación'), maxLines: 2),
          const SizedBox(height: 16),
          Text('Fotografías (se sugieren 3: general, detalle y placa/serie)', style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 8),
          Wrap(spacing: 12, runSpacing: 12, children: [
            for (final e in const {'foto_1': 'Foto 1', 'foto_2': 'Foto 2', 'foto_3': 'Foto 3', 'foto_serie': 'Serie / placa'}.entries)
              FotoPicker(etiqueta: e.value, ruta: _fotos[e.key], prefijo: 'af', onChanged: (v) => setState(() => _fotos[e.key] = v)),
          ]),
          if (!_edicion) ...[
            const Divider(height: 32),
            Row(children: [
              const Expanded(child: Text('Crear en lote (copias idénticas con correlativos consecutivos)')),
              IconButton(onPressed: _copias > 1 ? () => setState(() => _copias--) : null, icon: const Icon(Icons.remove_circle_outline)),
              Text('$_copias'),
              IconButton(onPressed: _copias < 200 ? () => setState(() => _copias++) : null, icon: const Icon(Icons.add_circle_outline)),
            ]),
          ],
          const SizedBox(height: 16),
          FilledButton.icon(onPressed: _guardando ? null : _guardar, icon: const Icon(Icons.save), label: Text(_edicion ? 'Guardar cambios' : (_copias > 1 ? 'Guardar $_copias activos' : 'Guardar'))),
        ]),
      ),
    );
  }
}
