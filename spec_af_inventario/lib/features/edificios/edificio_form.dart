import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/utils/gps_service.dart';
import '../../core/widgets/comunes.dart';

class EdificioForm extends ConsumerStatefulWidget {
  const EdificioForm({super.key, this.edificio});
  final Fila? edificio;
  @override
  ConsumerState<EdificioForm> createState() => _EdificioFormState();
}

class _EdificioFormState extends ConsumerState<EdificioForm> {
  final _form = GlobalKey<FormState>();
  late final Map<String, TextEditingController> _c;
  String? _sector;
  String? _foto1;
  String? _fotoActa;
  bool _gpsCargando = false;
  bool _guardando = false;

  static const _campos = ['cod_edif', 'descripcion', 'ubicacion_gps', 'direccion', 'responsable', 'cargo', 'observacion'];

  @override
  void initState() {
    super.initState();
    final e = widget.edificio;
    _c = {for (final k in _campos) k: TextEditingController(text: e?[k]?.toString() ?? '')};
    _sector = e?['sector'] as String?;
    _foto1 = e?['foto_1'] as String?;
    _fotoActa = e?['foto_acta'] as String?;
    if (e == null) {
      ref.read(repositoryProvider).siguienteCodEdif().then((v) {
        if (mounted && _c['cod_edif']!.text.isEmpty) _c['cod_edif']!.text = v;
      });
    }
  }

  @override
  void dispose() {
    for (final c in _c.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _gps() async {
    setState(() => _gpsCargando = true);
    try {
      _c['ubicacion_gps']!.text = await GpsService.obtener();
    } catch (e) {
      if (mounted) aviso(context, e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _gpsCargando = false);
    }
  }

  Future<void> _guardar() async {
    if (!_form.currentState!.validate()) return;
    setState(() => _guardando = true);
    try {
      await ref.read(repositoryProvider).guardarEdificio({
        'id_edificio': widget.edificio?['id_edificio'],
        'cod_edif': _c['cod_edif']!.text.trim(),
        'descripcion': _c['descripcion']!.text.trim(),
        'sector': _sector,
        'ubicacion_gps': nullSiVacio(_c['ubicacion_gps']!.text),
        'direccion': nullSiVacio(_c['direccion']!.text),
        'responsable': nullSiVacio(_c['responsable']!.text),
        'cargo': nullSiVacio(_c['cargo']!.text),
        'foto_1': _foto1,
        'foto_acta': _fotoActa,
        'observacion': nullSiVacio(_c['observacion']!.text),
      });
      ref.refrescar();
      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
      setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    const sep = SizedBox(height: 12);
    return Scaffold(
      appBar: AppBar(title: Text(widget.edificio == null ? 'Nuevo edificio' : 'Editar edificio')),
      body: Form(
        key: _form,
        child: ListView(padding: const EdgeInsets.all(16), children: espaciar([
          TextFormField(
            controller: _c['cod_edif'],
            decoration: const InputDecoration(labelText: 'Código de edificio (ej. 001)'),
            keyboardType: TextInputType.number,
            validator: soloDigitos,
          ),
          sep,
          TextFormField(
            controller: _c['descripcion'],
            decoration: const InputDecoration(labelText: 'Descripción *'),
            textCapitalization: TextCapitalization.characters,
            validator: requerido,
          ),
          sep,
          DropdownButtonFormField<String>(
            initialValue: _sector,
            decoration: const InputDecoration(labelText: 'Sector'),
            items: kSectores.map((s) => DropdownMenuItem(value: s, child: Text(s))).toList(),
            onChanged: (v) => setState(() => _sector = v),
          ),
          sep,
          TextFormField(
            controller: _c['ubicacion_gps'],
            decoration: InputDecoration(
              labelText: 'Ubicación GPS (lat,lng)',
              suffixIcon: _gpsCargando
                  ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)))
                  : IconButton(icon: const Ic(Icons.my_location), tooltip: 'Capturar GPS', onPressed: _gps),
            ),
          ),
          sep,
          TextFormField(controller: _c['direccion'], decoration: const InputDecoration(labelText: 'Dirección')),
          sep,
          TextFormField(controller: _c['responsable'], decoration: const InputDecoration(labelText: 'Responsable')),
          sep,
          TextFormField(controller: _c['cargo'], decoration: const InputDecoration(labelText: 'Cargo')),
          sep,
          TextFormField(controller: _c['observacion'], decoration: const InputDecoration(labelText: 'Observación'), maxLines: 2),
          sep,
          Row(mainAxisAlignment: MainAxisAlignment.spaceEvenly, children: [
            FotoPicker(etiqueta: 'Foto edificio', ruta: _foto1, prefijo: 'edif', onChanged: (v) => setState(() => _foto1 = v)),
            FotoPicker(etiqueta: 'Foto acta', ruta: _fotoActa, prefijo: 'acta', onChanged: (v) => setState(() => _fotoActa = v)),
          ]),
          const SizedBox(height: 24),
          FilledButton.icon(
            onPressed: _guardando ? null : _guardar,
            icon: const Ic(Icons.save),
            label: const Text('Guardar'),
          ),
        ])),
      ),
    );
  }
}
