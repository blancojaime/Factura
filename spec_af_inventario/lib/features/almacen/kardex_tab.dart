import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../core/db/almacen_repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

final kardexProvider = FutureProvider.autoDispose<List<KardexAux>>((ref) {
  ref.watch(refreshProvider);
  return ref.read(almacenRepoProvider).kardex();
});

/// Kardex de activos fijos por auxiliar contable (control de cantidades y valores del almacén).
class TabKardex extends ConsumerWidget {
  const TabKardex({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final k = ref.watch(kardexProvider);
    final f = DateFormat('dd/MM/yyyy');
    final dinero = NumberFormat('#,##0.00', 'es');
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () async {
          try {
            final datos = await ref.read(almacenRepoProvider).kardex();
            final file = await ref.read(reportesServiceProvider).kardexPdf(datos);
            await compartirArchivo(file, texto: 'Kardex de activos fijos por auxiliar contable');
          } catch (e) {
            if (context.mounted) aviso(context, mensajeError(e), error: true);
          }
        },
        icon: const Ic(Icons.picture_as_pdf),
        label: const Text('Kardex PDF'),
      ),
      body: k.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (lista) => lista.isEmpty
            ? const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('Sin movimientos. El Kardex se llena al recepcionar activos (ingreso) y al entregarlos (salida).', textAlign: TextAlign.center)))
            : ListView(padding: const EdgeInsets.fromLTRB(10, 8, 10, 90), children: [
                for (final a in lista)
                  Card(
                    child: ExpansionTile(
                      initiallyExpanded: lista.length == 1,
                      title: Text('${a.codigoContable} · ${a.desAux}', style: const TextStyle(fontWeight: FontWeight.bold)),
                      subtitle: Text('Entradas ${a.entradas} · Salidas ${a.salidas} · SALDO ${a.saldo} · Bs ${dinero.format(a.saldoValor)}'),
                      children: [
                        for (final m in a.movs)
                          ListTile(
                            dense: true,
                            leading: Ic(m.esIngreso ? Icons.south_west : Icons.north_east, color: m.esIngreso ? Colors.green : Colors.deepOrange),
                            title: Text('${m.documento} · ${m.detalle}'),
                            subtitle: Text('${f.format(m.fecha)} · ${m.codigos.join(', ')}'),
                            trailing: Text('${m.esIngreso ? '+' : '−'}${m.cantidad}\nsaldo ${m.saldoCant}', textAlign: TextAlign.right, style: const TextStyle(fontSize: 12)),
                          ),
                      ],
                    ),
                  ),
              ]),
      ),
    );
  }
}
