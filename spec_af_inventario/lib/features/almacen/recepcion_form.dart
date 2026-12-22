import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app_theme.dart';
import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

Widget _seccion(String t) => Padding(
      padding: const EdgeInsets.only(top: 6),
      child: Text(t, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15, color: kAzulOscuro)),
    );

/// Recepción de activos que ya completaron inventariación, codificación y ficha con fotos:
/// genera en un solo paso el Acta de Conformidad del proveedor y el Formulario de Ingreso a Almacén.
class RecepcionForm extends ConsumerStatefulWidget {
  const RecepcionForm({super.key, required this.activos});
  final List<Fila> activos;
  @override
  ConsumerState<RecepcionForm> createState() => _RecepcionFormState();
}

class _RecepcionFormState extends ConsumerState<RecepcionForm> {
  final _prov = TextEditingController(), _nit = TextEditingController(), _docNum = TextEditingController();
  final _unidad = TextEditingController(), _lugar = TextEditingController(), _entN = TextEditingController(), _entCi = TextEditingController();
  final _obs = TextEditingController();
  final _com = [for (var i = 0; i < 3; i++) (n: TextEditingController(), c: TextEditingController())];
  String _docTipo = 'ORDEN DE COMPRA';
  DateTime _fecha = DateTime.now();
  bool _guardando = false;

  Future<void> _guardar() async {
    setState(() => _guardando = true);
    try {
      final user = ref.read(sesionProvider);
      final repo = ref.read(almacenRepoProvider);
      final r = await repo.recepcionarActivos(
        idsActivos: [for (final a in widget.activos) a['id_activo'] as int],
        fecha: _fecha,
        proveedor: _prov.text,
        nit: _nit.text,
        docTipo: _docTipo,
        docNumero: _docNum.text,
        unidadSolicitante: _unidad.text,
        lugar: _lugar.text,
        entregaNombre: _entN.text,
        entregaCi: _entCi.text,
        comision: [for (final c in _com) if (c.n.text.trim().isNotEmpty) (nombre: c.n.text.trim(), cargo: c.c.text.trim())],
        observaciones: _obs.text,
        usuario: user?.usuario ?? '',
      );
      ref.refrescar();
      if (!mounted) return;
      final rs = ref.read(reportesServiceProvider);
      for (final id in [r.idActa, r.idIngreso]) {
        final doc = await repo.documento(id);
        final f = await rs.almacenPdf(doc!, await repo.items(id));
        await compartirArchivo(f, texto: id == r.idActa ? 'Acta de conformidad' : 'Formulario de ingreso a almacén');
      }
      if (mounted) {
        aviso(context, '${r.n} activo(s) ingresaron al almacén y ya figuran en el Kardex.');
        Navigator.pop(context, true);
      }
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final total = widget.activos.fold<double>(0, (a, x) => a + ((x['costo_unit'] as num?) ?? 0).toDouble());
    return Scaffold(
      appBar: AppBar(title: const Text('Recepción de activos')),
      body: ListView(padding: const EdgeInsets.all(16), children: espaciar([
        Card(
          color: const Color(0xFFE8F5E9),
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Text('Se generará el Acta de Conformidad y el Formulario de Ingreso a Almacén de ${widget.activos.length} activo(s) '
                'con el código ya asignado. Quedarán EN ALMACÉN y se registrarán en el Kardex.'),
          ),
        ),
        _seccion('Proveedor y documento de respaldo'),
        TextField(controller: _prov, decoration: const InputDecoration(labelText: 'Proveedor *', prefixIcon: IcCampo(Icons.local_shipping))),
        TextField(controller: _nit, decoration: const InputDecoration(labelText: 'NIT del proveedor')),
        DropdownButtonFormField<String>(
          value: _docTipo,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Documento de respaldo'),
          items: const ['ORDEN DE COMPRA', 'CONTRATO', 'FACTURA', 'NOTA DE REMISIÓN', 'DONACIÓN'].map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
          onChanged: (v) => setState(() => _docTipo = v!),
        ),
        TextField(controller: _docNum, decoration: const InputDecoration(labelText: 'N° del documento de respaldo')),
        Card(
          margin: EdgeInsets.zero,
          child: ListTile(
            leading: const Ic(Icons.event),
            title: Text('Fecha: ${_fecha.day.toString().padLeft(2, '0')}/${_fecha.month.toString().padLeft(2, '0')}/${_fecha.year}'),
            trailing: const Ic(Icons.edit_calendar),
            onTap: () async {
              final d = await showDatePicker(context: context, initialDate: _fecha, firstDate: DateTime(2000), lastDate: DateTime(2100));
              if (d != null) setState(() => _fecha = d);
            },
          ),
        ),
        _seccion('Entrega'),
        TextField(controller: _unidad, decoration: const InputDecoration(labelText: 'Unidad solicitante (destino previsto)')),
        TextField(controller: _lugar, decoration: const InputDecoration(labelText: 'Lugar de entrega')),
        TextField(controller: _entN, decoration: const InputDecoration(labelText: 'Entrega: nombre del proveedor')),
        TextField(controller: _entCi, decoration: const InputDecoration(labelText: 'Entrega: C.I.')),
        _seccion('Comisión de recepción'),
        for (var i = 0; i < _com.length; i++)
          Card(
            margin: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Column(children: [
                TextField(controller: _com[i].n, decoration: InputDecoration(labelText: 'Miembro ${i + 1}: nombre')),
                const SizedBox(height: 10),
                TextField(controller: _com[i].c, decoration: InputDecoration(labelText: 'Miembro ${i + 1}: cargo')),
              ]),
            ),
          ),
        _seccion('Activos a recepcionar (${widget.activos.length})'),
        for (final a in widget.activos)
          Card(
            margin: EdgeInsets.zero,
            child: ListTile(
              dense: true,
              title: Text('${a['codigo_fmt']}', style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${a['descripcion'] ?? a['des_auxiliar']} · Bs ${((a['costo_unit'] as num?) ?? 0).toStringAsFixed(2)}'),
            ),
          ),
        Align(alignment: Alignment.centerRight, child: Text('Total: Bs ${total.toStringAsFixed(2)}', style: const TextStyle(fontWeight: FontWeight.bold))),
        TextField(controller: _obs, maxLines: 2, decoration: const InputDecoration(labelText: 'Observaciones (conformidad, garantía, etc.)')),
        FilledButton.icon(onPressed: _guardando ? null : _guardar, icon: const Ic(Icons.check_circle), label: const Text('Generar acta de conformidad e ingreso')),
      ])),
    );
  }
}
