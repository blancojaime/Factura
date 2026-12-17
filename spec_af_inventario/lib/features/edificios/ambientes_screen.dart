import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

class AmbientesScreen extends ConsumerWidget {
  const AmbientesScreen({super.key, required this.edificio});
  final Fila edificio;

  int get _idEdif => edificio['id_edificio'] as int;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(ambientesProvider(_idEdif));
    return Scaffold(
      appBar: AppBar(title: Text('Ambientes · ${edificio['cod_edif']}')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _dialogo(context, ref),
        icon: const Icon(Icons.add),
        label: const Text('Ambiente'),
      ),
      body: async.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (lista) => lista.isEmpty
            ? const Center(child: Text('Sin ambientes. Agregue oficinas, aulas, depósitos…'))
            : ListView.separated(
                padding: const EdgeInsets.only(bottom: 88),
                itemCount: lista.length,
                separatorBuilder: (_, __) => const Divider(height: 1),
                itemBuilder: (_, i) {
                  final m = lista[i];
                  return ListTile(
                    leading: CircleAvatar(child: Text(m['cod_amb'].toString())),
                    title: Text(m['des_ambiente'].toString()),
                    subtitle: Text('${m['n_activos']} activos${m['observacion'] != null ? ' · ${m['observacion']}' : ''}'),
                    onTap: () => _dialogo(context, ref, m),
                    trailing: IconButton(
                      icon: const Icon(Icons.delete_outline),
                      onPressed: () async {
                        if ((m['n_activos'] as int) > 0) {
                          aviso(context, 'Este ambiente tiene activos; no puede eliminarse.', error: true);
                          return;
                        }
                        if (!await confirmar(context, 'Eliminar ambiente', '¿Eliminar "${m['des_ambiente']}"?')) return;
                        try {
                          await ref.read(repositoryProvider).eliminarAmbiente(m['id_ambiente'] as int);
                          ref.refrescar();
                        } catch (e) {
                          if (context.mounted) aviso(context, mensajeError(e), error: true);
                        }
                      },
                    ),
                  );
                },
              ),
      ),
    );
  }

  Future<void> _dialogo(BuildContext context, WidgetRef ref, [Fila? m]) async {
    final repo = ref.read(repositoryProvider);
    final cod = TextEditingController(text: m?['cod_amb']?.toString() ?? await repo.siguienteCodAmb(_idEdif));
    final des = TextEditingController(text: m?['des_ambiente']?.toString() ?? '');
    final obs = TextEditingController(text: m?['observacion']?.toString() ?? '');
    final resp = TextEditingController(text: m?['responsable']?.toString() ?? '');
    final form = GlobalKey<FormState>();
    if (!context.mounted) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text(m == null ? 'Nuevo ambiente' : 'Editar ambiente'),
        content: Form(
          key: form,
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextFormField(controller: cod, decoration: const InputDecoration(labelText: 'Código (ej. 01)'), keyboardType: TextInputType.number, validator: soloDigitos),
            const SizedBox(height: 12),
            TextFormField(controller: des, decoration: const InputDecoration(labelText: 'Descripción *'), textCapitalization: TextCapitalization.characters, validator: requerido),
            const SizedBox(height: 12),
            TextFormField(controller: resp, decoration: const InputDecoration(labelText: 'Responsable del ambiente')),
            const SizedBox(height: 12),
            TextFormField(controller: obs, decoration: const InputDecoration(labelText: 'Observación')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () { if (form.currentState!.validate()) Navigator.pop(d, true); }, child: const Text('Guardar')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await repo.guardarAmbiente({
        'id_ambiente': m?['id_ambiente'],
        'id_edificio': _idEdif,
        'cod_amb': cod.text.trim(),
        'des_ambiente': des.text.trim(),
        'responsable': nullSiVacio(resp.text),
        'observacion': nullSiVacio(obs.text),
      });
      ref.refrescar();
    } catch (e) {
      if (context.mounted) aviso(context, mensajeError(e), error: true);
    }
  }
}
