import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';
import '../etiquetas/etiquetas_screen.dart';

/// Paso 1 de la metodología: por ambiente se indican los tipos de activo (auxiliar contable)
/// y cuántos hay; la app asigna cuenta y correlativo y genera el código de cada activo.
class CodificarScreen extends ConsumerStatefulWidget {
  const CodificarScreen({super.key});
  @override
  ConsumerState<CodificarScreen> createState() => _CodificarScreenState();
}

class _CodificarScreenState extends ConsumerState<CodificarScreen> {
  int? _idEdif;
  int? _idAmb;
  final List<({Fila aux, int cantidad})> _lineas = [];
  bool _ocupado = false;

  int get _total => _lineas.fold(0, (s, l) => s + l.cantidad);

  Future<void> _agregar({bool nuevo = false}) async {
    final aux = nuevo ? await crearAuxiliarRapido(context, ref) : await elegirAuxiliar(context);
    if (aux == null || !mounted) return;
    final ctrl = TextEditingController(text: '1');
    final n = await showDialog<int>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text(aux['des_auxiliar'].toString()),
        content: TextField(
          controller: ctrl,
          autofocus: true,
          keyboardType: TextInputType.number,
          decoration: const InputDecoration(labelText: '¿Cuántos hay en este ambiente?'),
          onSubmitted: (v) => Navigator.pop(d, int.tryParse(v)),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(d, int.tryParse(ctrl.text)), child: const Text('Agregar')),
        ],
      ),
    );
    if (n == null || n < 1) return;
    setState(() {
      final i = _lineas.indexWhere((l) => l.aux['id_aux_cta'] == aux['id_aux_cta']);
      if (i >= 0) {
        _lineas[i] = (aux: aux, cantidad: _lineas[i].cantidad + n);
      } else {
        _lineas.add((aux: aux, cantidad: n));
      }
    });
  }

  bool _nueva = false;

  Future<void> _generar() async {
    setState(() => _ocupado = true);
    try {
      final grupos = [
        for (final l in _lineas)
          (
            datos: <String, Object?>{
              'id_edificio': _idEdif,
              'id_ambiente': _idAmb,
              'id_cta': l.aux['id_cta'],
              'id_aux_cta': l.aux['id_aux_cta'],
              'descripcion': l.aux['des_auxiliar'],
              'cantidad': 1,
              'estado': kEstadoPendiente,
              'costo_unit': 0,
              'donacion': 0,
              'ficha_completa': 0,
              'sticker_impreso': 0,
              if (_nueva) 'situacion': 'POR_INGRESAR',
            },
            copias: l.cantidad,
          ),
      ];
      final creados = await ref.read(repositoryProvider).crearLote(grupos);
      ref.refrescar();
      if (!mounted) return;
      final ids = creados.map((e) => e.id).toList();
      final ir = await showDialog<bool>(
        context: context,
        builder: (d) => AlertDialog(
          title: Text('${creados.length} códigos generados'),
          content: Text('Primer código: ${creados.first.codigo}\nÚltimo código: ${creados.last.codigo}\n\n'
              'Imprima los stickers, péguelos en cada activo y luego complete la ficha de cada uno.'),
          actions: [
            TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Seguir codificando')),
            FilledButton.icon(onPressed: () => Navigator.pop(d, true), icon: const Ic(Icons.print), label: const Text('Imprimir stickers')),
          ],
        ),
      );
      setState(_lineas.clear);
      if (ir == true && mounted) {
        Navigator.push(context, MaterialPageRoute<void>(builder: (_) => EtiquetasScreen(idEdificio: _idEdif, idAmbiente: _idAmb, idsPreseleccionados: ids)));
      }
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const <Fila>[];
    final ambientes = _idEdif == null ? const <Fila>[] : (ref.watch(ambientesProvider(_idEdif!)).valueOrNull ?? const <Fila>[]);
    final listo = _idEdif != null && _idAmb != null && _lineas.isNotEmpty;
    return Scaffold(
      appBar: AppBar(title: const Text('Codificar ambiente')),
      body: Stack(children: [
        ListView(padding: const EdgeInsets.all(16), children: [
          DropdownButtonFormField<int>(
            key: ValueKey('e$_idEdif'),
            initialValue: _idEdif,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Edificio *'),
            items: [for (final e in edificios) DropdownMenuItem(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} · ${e['descripcion']}', overflow: TextOverflow.ellipsis))],
            onChanged: (v) => setState(() {
              _idEdif = v;
              _idAmb = null;
            }),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            key: ValueKey('a$_idEdif$_idAmb'),
            initialValue: _idAmb,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Ambiente *'),
            items: [for (final m in ambientes) DropdownMenuItem(value: m['id_ambiente'] as int, child: Text('${m['cod_amb']} · ${m['des_ambiente']}', overflow: TextOverflow.ellipsis))],
            onChanged: _idEdif == null ? null : (v) => setState(() => _idAmb = v),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Nueva adquisición (por ingresar a almacén)'),
            subtitle: const Text('Los activos pasarán luego a Unidad de Activos Fijos > Recepción'),
            value: _nueva,
            onChanged: (v) => setState(() => _nueva = v),
          ),
          const SizedBox(height: 16),
          Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Activos del ambiente (${_lineas.length} tipos · $_total unidades)', style: Theme.of(context).textTheme.titleSmall),
            Wrap(spacing: 6, children: [
              OutlinedButton.icon(onPressed: _idAmb == null ? null : () => _agregar(nuevo: true), icon: const Ic(Icons.playlist_add), label: const Text('Nuevo auxiliar')),
              FilledButton.tonalIcon(onPressed: _idAmb == null ? null : _agregar, icon: const Ic(Icons.add), label: const Text('Agregar')),
            ]),
          ]),
          const SizedBox(height: 8),
          if (_lineas.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 24),
              child: Text('Elija el ambiente y agregue cada tipo de activo (silla, mesa, camilla…) con su cantidad. '
                  'La cuenta contable y el correlativo se asignan solos.', textAlign: TextAlign.center),
            ),
          for (var i = 0; i < _lineas.length; i++)
            Card(
              child: ListTile(
                title: Text(_lineas[i].aux['des_auxiliar'].toString()),
                subtitle: Text('Auxiliar ${_lineas[i].aux['cod_aux']} · Cuenta ${_lineas[i].aux['cod_cta']} ${_lineas[i].aux['descripcion_cuenta']}'),
                leading: CircleAvatar(child: Text('${_lineas[i].cantidad}')),
                trailing: IconButton(icon: const Ic(Icons.delete_outline), onPressed: () => setState(() => _lineas.removeAt(i))),
              ),
            ),
          const SizedBox(height: 80),
        ]),
        if (_ocupado) const ColoredBox(color: Color(0x66000000), child: Center(child: CircularProgressIndicator())),
      ]),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: listo && !_ocupado ? _generar : null,
        backgroundColor: listo ? null : Theme.of(context).disabledColor,
        icon: const Ic(Icons.qr_code_2),
        label: Text('Generar $_total códigos'),
      ),
    );
  }
}
