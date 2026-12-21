import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';
import 'ubicacion_picker.dart';

/// Salida de almacén + Acta de conformidad de entrega a la unidad solicitante.
class SalidaForm extends ConsumerStatefulWidget {
  const SalidaForm({super.key, required this.ids});
  final List<int> ids;
  @override
  ConsumerState<SalidaForm> createState() => _SalidaFormState();
}

class _SalidaFormState extends ConsumerState<SalidaForm> {
  final _unidad = TextEditingController(), _rec = TextEditingController(), _cargo = TextEditingController();
  final _sol = TextEditingController(), _obs = TextEditingController();
  int? _e, _a;
  bool _ocupado = false;

  Future<void> _guardar() async {
    if (_e == null || _a == null) {
      aviso(context, 'Elija el edificio y ambiente de destino.', error: true);
      return;
    }
    setState(() => _ocupado = true);
    try {
      final ent = await ref.read(repositoryProvider).getEntidad();
      final user = ref.read(sesionProvider);
      final repo = ref.read(almacenRepoProvider);
      final r = await repo.registrarSalida(
        fecha: DateTime.now(),
        idsActivos: widget.ids,
        idEdificioDestino: _e!,
        idAmbienteDestino: _a!,
        unidadSolicitante: _unidad.text,
        receptorNombre: _rec.text,
        receptorCargo: _cargo.text,
        solicitud: _sol.text,
        entregaNombre: ent.jefeUnidadAf,
        entregaCargo: ent.cargoJefeUnidadAf,
        observaciones: _obs.text,
        usuario: user?.usuario ?? '',
      );
      ref.refrescar();
      final rs = ref.read(reportesServiceProvider);
      final salida = (await repo.documento(r.idSalida))!;
      final acta = (await repo.documento(r.idActa))!;
      final f1 = await rs.almacenPdf(salida, await repo.items(r.idSalida));
      final f2 = await rs.almacenPdf(acta, await repo.items(r.idActa));
      await compartirArchivo(f1, texto: 'Formulario de salida de almacén');
      await compartirArchivo(f2, texto: 'Acta de conformidad de entrega');
      if (mounted) {
        aviso(context, 'Salida registrada. Reimprima los stickers (el código puede haber cambiado de ubicación).');
        Navigator.pop(context, true);
      }
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Entrega de ${widget.ids.length} activo(s)')),
      body: ListView(padding: const EdgeInsets.all(16), children: espaciar([
        const Text('Se generan el Formulario de Salida de Almacén y el Acta de Conformidad de Entrega a la unidad solicitante. '
            'Si el destino es otro ambiente, el código se actualiza y el sticker queda pendiente de reimpresión.'),
        const SizedBox(height: 12),
        TextField(controller: _unidad, decoration: const InputDecoration(labelText: 'Unidad solicitante *', prefixIcon: IcCampo(Icons.business))),
        TextField(controller: _sol, decoration: const InputDecoration(labelText: 'N° / referencia de la solicitud')),
        TextField(controller: _rec, decoration: const InputDecoration(labelText: 'Recibe (nombre) *', prefixIcon: IcCampo(Icons.person))),
        TextField(controller: _cargo, decoration: const InputDecoration(labelText: 'Cargo de quien recibe')),
        const SizedBox(height: 12),
        Text('Destino (edificio / ambiente)', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: 6),
        UbicacionPicker(onChanged: (e, a) {
          _e = e;
          _a = a;
        }),
        TextField(controller: _obs, maxLines: 2, decoration: const InputDecoration(labelText: 'Observaciones')),
        const SizedBox(height: 16),
        FilledButton.icon(onPressed: _ocupado ? null : _guardar, icon: const Ic(Icons.outbox), label: const Text('Registrar salida y generar documentos')),
      ])),
    );
  }
}
