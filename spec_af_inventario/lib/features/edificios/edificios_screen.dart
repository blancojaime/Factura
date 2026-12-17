import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';
import 'edificio_form.dart';
import 'ambientes_screen.dart';

class EdificiosScreen extends ConsumerWidget {
  const EdificiosScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(edificiosProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Edificios')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => const EdificioForm())),
        icon: const Icon(Icons.add),
        label: const Text('Edificio'),
      ),
      body: async.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (lista) => lista.isEmpty
            ? const Center(child: Text('Sin edificios. Toque "Edificio" para crear el primero.'))
            : ListView.separated(
                padding: const EdgeInsets.only(bottom: 88),
                itemCount: lista.length,
                separatorBuilder: (_, __) => const Divider(height: 1),
                itemBuilder: (_, i) {
                  final e = lista[i];
                  return ListTile(
                    leading: CircleAvatar(child: Text(e['cod_edif'].toString())),
                    title: Text(e['descripcion'].toString()),
                    subtitle: Text('${e['sector'] ?? '—'} · ${e['n_ambientes']} ambientes · ${e['n_activos']} activos'),
                    trailing: PopupMenuButton<String>(
                      onSelected: (v) => _accion(context, ref, v, e),
                      itemBuilder: (_) => const [
                        PopupMenuItem(value: 'amb', child: Text('Ambientes')),
                        PopupMenuItem(value: 'edit', child: Text('Editar')),
                        PopupMenuItem(value: 'del', child: Text('Eliminar')),
                      ],
                    ),
                    onTap: () => _accion(context, ref, 'amb', e),
                  );
                },
              ),
      ),
    );
  }

  Future<void> _accion(BuildContext context, WidgetRef ref, String a, Fila e) async {
    switch (a) {
      case 'amb':
        Navigator.push(context, MaterialPageRoute<void>(builder: (_) => AmbientesScreen(edificio: e)));
      case 'edit':
        Navigator.push(context, MaterialPageRoute<void>(builder: (_) => EdificioForm(edificio: e)));
      case 'del':
        if ((e['n_activos'] as int) > 0) {
          aviso(context, 'Este edificio tiene activos registrados; no puede eliminarse.', error: true);
          return;
        }
        if (!await confirmar(context, 'Eliminar edificio', 'Se eliminarán también sus ambientes. ¿Continuar?')) return;
        try {
          await ref.read(repositoryProvider).eliminarEdificio(e['id_edificio'] as int);
          ref.refrescar();
        } catch (err) {
          if (context.mounted) aviso(context, mensajeError(err), error: true);
        }
    }
  }
}
