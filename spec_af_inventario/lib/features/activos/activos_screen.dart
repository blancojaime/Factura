import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';
import 'activo_detalle_screen.dart';
import 'activo_form.dart';

class ActivosScreen extends ConsumerStatefulWidget {
  const ActivosScreen({super.key});
  @override
  ConsumerState<ActivosScreen> createState() => _ActivosScreenState();
}

class _ActivosScreenState extends ConsumerState<ActivosScreen> {
  String _texto = '';
  int? _idEdif;
  int? _idAmb;
  bool _soloPendientes = false;

  @override
  Widget build(BuildContext context) {
    final filtro = ActivoFiltro(texto: _texto, idEdificio: _idEdif, idAmbiente: _idAmb, soloPendientes: _soloPendientes);
    final activos = ref.watch(activosProvider(filtro));
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const [];
    final ambientes = _idEdif == null ? const <Fila>[] : (ref.watch(ambientesProvider(_idEdif!)).valueOrNull ?? const []);

    return Scaffold(
      appBar: AppBar(title: const Text('Activos fijos')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivoForm(idEdificio: _idEdif, idAmbiente: _idAmb))),
        icon: const Icon(Icons.add),
        label: const Text('Activo'),
      ),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
          child: TextField(
            decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Buscar código, descripción, serie, marca…'),
            onChanged: (v) => setState(() => _texto = v),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
          child: Row(children: [
            Expanded(
              child: DropdownButtonFormField<int?>(
                key: ValueKey('e$_idEdif'),
                initialValue: _idEdif,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Edificio'),
                items: [
                  const DropdownMenuItem<int?>(value: null, child: Text('Todos')),
                  ...edificios.map((e) => DropdownMenuItem<int?>(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} ${e['descripcion']}', overflow: TextOverflow.ellipsis))),
                ],
                onChanged: (v) => setState(() {
                  _idEdif = v;
                  _idAmb = null;
                }),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: DropdownButtonFormField<int?>(
                key: ValueKey('a$_idEdif$_idAmb'),
                initialValue: _idAmb,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Ambiente'),
                items: [
                  const DropdownMenuItem<int?>(value: null, child: Text('Todos')),
                  ...ambientes.map((m) => DropdownMenuItem<int?>(value: m['id_ambiente'] as int, child: Text('${m['cod_amb']} ${m['des_ambiente']}', overflow: TextOverflow.ellipsis))),
                ],
                onChanged: _idEdif == null ? null : (v) => setState(() => _idAmb = v),
              ),
            ),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Align(
            alignment: Alignment.centerLeft,
            child: FilterChip(
              label: const Text('Solo fichas pendientes de completar'),
              selected: _soloPendientes,
              onSelected: (v) => setState(() => _soloPendientes = v),
            ),
          ),
        ),
        Expanded(
          child: activos.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (e, _) => Center(child: Text('$e')),
            data: (lista) => lista.isEmpty
                ? const Center(child: Text('Sin activos. Toque "Activo" para registrar el primero.'))
                : ListView.separated(
                    padding: const EdgeInsets.only(bottom: 88),
                    itemCount: lista.length,
                    separatorBuilder: (_, __) => const Divider(height: 1),
                    itemBuilder: (_, i) {
                      final a = lista[i];
                      final foto = a['foto_1'] as String?;
                      return ListTile(
                        leading: SizedBox(
                          width: 52,
                          height: 52,
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(6),
                            child: foto == null ? const Icon(Icons.inventory_2_outlined) : MiniaturaFoto(ruta: foto),
                          ),
                        ),
                        title: Text(a['descripcion'].toString(), maxLines: 1, overflow: TextOverflow.ellipsis),
                        trailing: a['ficha_completa'] == 1 ? const Icon(Icons.check_circle, color: Colors.green) : const Icon(Icons.pending_actions, color: Colors.orange),
                        subtitle: Text('${a['codigo_fmt']} · ${a['estado']}\n${a['des_edificio']} / ${a['des_ambiente']}', maxLines: 2, overflow: TextOverflow.ellipsis),
                        isThreeLine: true,
                        onTap: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivoDetalleScreen(idActivo: a['id_activo'] as int))),
                      );
                    },
                  ),
          ),
        ),
      ]),
    );
  }
}
