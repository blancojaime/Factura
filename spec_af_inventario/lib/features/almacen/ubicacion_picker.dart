import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

/// Elige edificio y ambiente (en cascada). Devuelve ids por [onChanged].
class UbicacionPicker extends ConsumerStatefulWidget {
  const UbicacionPicker({super.key, required this.onChanged, this.codEdifInicial, this.codAmbInicial});
  final void Function(int? idEdificio, int? idAmbiente) onChanged;
  final String? codEdifInicial;
  final String? codAmbInicial;
  @override
  ConsumerState<UbicacionPicker> createState() => _UbicacionPickerState();
}

class _UbicacionPickerState extends ConsumerState<UbicacionPicker> {
  int? _e, _a;
  bool _init = false;

  @override
  Widget build(BuildContext context) {
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const <Fila>[];
    if (!_init && edificios.isNotEmpty) {
      _init = true;
      final ini = edificios.where((e) => e['cod_edif'] == widget.codEdifInicial);
      if (ini.isNotEmpty) {
        _e = ini.first['id_edificio'] as int;
        WidgetsBinding.instance.addPostFrameCallback((_) => widget.onChanged(_e, _a));
      }
    }
    final ambientes = _e == null ? const <Fila>[] : (ref.watch(ambientesProvider(_e!)).valueOrNull ?? const <Fila>[]);
    if (_e != null && _a == null && ambientes.isNotEmpty && widget.codAmbInicial != null) {
      final ini = ambientes.where((m) => m['cod_amb'] == widget.codAmbInicial);
      if (ini.isNotEmpty) {
        _a = ini.first['id_ambiente'] as int;
        WidgetsBinding.instance.addPostFrameCallback((_) => widget.onChanged(_e, _a));
      }
    }
    return Column(children: [
      DropdownButtonFormField<int>(
        value: _e,
        isExpanded: true,
        decoration: const InputDecoration(labelText: 'Edificio', prefixIcon: IcCampo(Icons.apartment)),
        items: [for (final e in edificios) DropdownMenuItem(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} · ${e['descripcion']}', overflow: TextOverflow.ellipsis))],
        onChanged: (v) {
          setState(() {
            _e = v;
            _a = null;
          });
          widget.onChanged(_e, null);
        },
      ),
      const SizedBox(height: 14),
      DropdownButtonFormField<int>(
        key: ValueKey('amb$_e'),
        value: ambientes.any((m) => m['id_ambiente'] == _a) ? _a : null,
        isExpanded: true,
        decoration: const InputDecoration(labelText: 'Ambiente', prefixIcon: IcCampo(Icons.meeting_room)),
        items: [for (final m in ambientes) DropdownMenuItem(value: m['id_ambiente'] as int, child: Text('${m['cod_amb']} · ${m['des_ambiente']}', overflow: TextOverflow.ellipsis))],
        onChanged: (v) {
          setState(() => _a = v);
          widget.onChanged(_e, _a);
        },
      ),
    ]);
  }
}
