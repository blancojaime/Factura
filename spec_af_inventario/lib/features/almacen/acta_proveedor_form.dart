import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/almacen_repository.dart';
import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

class _Item {
  int idAux;
  String etiqueta;
  String descripcion;
  String marca, modelo;
  int cantidad;
  double costo;
  _Item(this.idAux, this.etiqueta, this.descripcion, {this.marca = '', this.modelo = '', this.cantidad = 1, this.costo = 0});
}

/// Acta de Conformidad de Entrega de Activos Fijos (proveedor → entidad).
class ActaProveedorForm extends ConsumerStatefulWidget {
  const ActaProveedorForm({super.key});
  @override
  ConsumerState<ActaProveedorForm> createState() => _ActaProveedorFormState();
}

class _ActaProveedorFormState extends ConsumerState<ActaProveedorForm> {
  final _prov = TextEditingController(), _nit = TextEditingController(), _docNum = TextEditingController();
  final _unidad = TextEditingController(), _lugar = TextEditingController(), _entN = TextEditingController(), _entCi = TextEditingController();
  final _obs = TextEditingController();
  final _com = [for (var i = 0; i < 3; i++) (n: TextEditingController(), c: TextEditingController())];
  String _docTipo = 'ORDEN DE COMPRA';
  DateTime _fecha = DateTime.now();
  final _items = <_Item>[];
  bool _guardando = false;

  Future<void> _agregar([_Item? editar]) async {
    Fila? aux;
    if (editar == null) {
      aux = await elegirAuxiliar(context);
      if (aux == null) return;
    }
    final desc = TextEditingController(text: editar?.descripcion ?? '${aux!['des_auxiliar']}');
    final marca = TextEditingController(text: editar?.marca ?? ''), modelo = TextEditingController(text: editar?.modelo ?? '');
    final cant = TextEditingController(text: '${editar?.cantidad ?? 1}'), costo = TextEditingController(text: editar == null || editar.costo == 0 ? '' : '${editar.costo}');
    if (!mounted) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(editar?.etiqueta ?? '${aux!['cod_aux']} · ${aux['des_auxiliar']}'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: desc, decoration: const InputDecoration(labelText: 'Descripción / característica')),
            TextField(controller: marca, decoration: const InputDecoration(labelText: 'Marca')),
            TextField(controller: modelo, decoration: const InputDecoration(labelText: 'Modelo')),
            TextField(controller: cant, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Cantidad')),
            TextField(controller: costo, keyboardType: const TextInputType.numberWithOptions(decimal: true), decoration: const InputDecoration(labelText: 'Costo unitario (Bs)')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Aceptar')),
        ],
      ),
    );
    if (ok != true) return;
    final n = int.tryParse(cant.text.trim()) ?? 1;
    final cu = double.tryParse(costo.text.trim().replaceAll(',', '.')) ?? 0;
    setState(() {
      if (editar != null) {
        editar..descripcion = desc.text..marca = marca.text..modelo = modelo.text..cantidad = n < 1 ? 1 : n..costo = cu;
      } else {
        _items.add(_Item(aux!['id_aux_cta'] as int, '${aux['cod_aux']} · ${aux['des_auxiliar']}', desc.text, marca: marca.text, modelo: modelo.text, cantidad: n < 1 ? 1 : n, costo: cu));
      }
    });
  }

  Future<void> _guardar() async {
    setState(() => _guardando = true);
    try {
      final user = ref.read(sesionProvider);
      final id = await ref.read(almacenRepoProvider).crearActaProveedor(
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
            items: [for (final i in _items) ItemRecepcion(idAuxCta: i.idAux, descripcion: i.descripcion, marca: i.marca, modelo: i.modelo, cantidad: i.cantidad, costoUnit: i.costo)],
            usuario: user?.usuario ?? '',
          );
      ref.refrescar();
      if (!mounted) return;
      final doc = await ref.read(almacenRepoProvider).documento(id);
      final f = await ref.read(reportesServiceProvider).almacenPdf(doc!, await ref.read(almacenRepoProvider).items(id));
      await compartirArchivo(f, texto: 'Acta de conformidad');
      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final total = _items.fold<double>(0, (a, i) => a + i.costo * i.cantidad);
    return Scaffold(
      appBar: AppBar(title: const Text('Acta de conformidad (proveedor)')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        TextField(controller: _prov, decoration: const InputDecoration(labelText: 'Proveedor *', prefixIcon: Icon(Icons.local_shipping))),
        TextField(controller: _nit, decoration: const InputDecoration(labelText: 'NIT del proveedor')),
        Row(children: [
          Expanded(
            child: DropdownButtonFormField<String>(
              value: _docTipo,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Documento de respaldo'),
              items: const ['ORDEN DE COMPRA', 'CONTRATO', 'FACTURA', 'NOTA DE REMISIÓN', 'DONACIÓN'].map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
              onChanged: (v) => setState(() => _docTipo = v!),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(child: TextField(controller: _docNum, decoration: const InputDecoration(labelText: 'N°'))),
        ]),
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.event),
          title: Text('Fecha: ${_fecha.day.toString().padLeft(2, '0')}/${_fecha.month.toString().padLeft(2, '0')}/${_fecha.year}'),
          trailing: const Icon(Icons.edit_calendar),
          onTap: () async {
            final d = await showDatePicker(context: context, initialDate: _fecha, firstDate: DateTime(2000), lastDate: DateTime(2100));
            if (d != null) setState(() => _fecha = d);
          },
        ),
        TextField(controller: _unidad, decoration: const InputDecoration(labelText: 'Unidad solicitante (destino previsto)')),
        TextField(controller: _lugar, decoration: const InputDecoration(labelText: 'Lugar de entrega')),
        Row(children: [
          Expanded(flex: 2, child: TextField(controller: _entN, decoration: const InputDecoration(labelText: 'Entrega (nombre del proveedor)'))),
          const SizedBox(width: 8),
          Expanded(child: TextField(controller: _entCi, decoration: const InputDecoration(labelText: 'C.I.'))),
        ]),
        const SizedBox(height: 12),
        Text('Comisión de recepción', style: Theme.of(context).textTheme.titleSmall),
        for (final c in _com)
          Row(children: [
            Expanded(flex: 2, child: TextField(controller: c.n, decoration: const InputDecoration(labelText: 'Nombre'))),
            const SizedBox(width: 8),
            Expanded(child: TextField(controller: c.c, decoration: const InputDecoration(labelText: 'Cargo'))),
          ]),
        const Divider(height: 28),
        Row(children: [
          Expanded(child: Text('Activos recibidos (${_items.length})', style: Theme.of(context).textTheme.titleMedium)),
          FilledButton.icon(onPressed: _agregar, icon: const Icon(Icons.add), label: const Text('Agregar')),
        ]),
        for (final i in _items)
          Card(
            child: ListTile(
              title: Text('${i.cantidad} × ${i.descripcion}'),
              subtitle: Text('${i.etiqueta}\n${[i.marca, i.modelo].where((x) => x.isNotEmpty).join(' ')} · Bs ${i.costo.toStringAsFixed(2)} c/u'),
              isThreeLine: true,
              onTap: () => _agregar(i),
              trailing: IconButton(icon: const Icon(Icons.delete_outline), onPressed: () => setState(() => _items.remove(i))),
            ),
          ),
        if (_items.isNotEmpty) Padding(padding: const EdgeInsets.all(8), child: Text('Total: Bs ${total.toStringAsFixed(2)}', textAlign: TextAlign.right, style: const TextStyle(fontWeight: FontWeight.bold))),
        TextField(controller: _obs, maxLines: 2, decoration: const InputDecoration(labelText: 'Observaciones (conformidad, garantía, etc.)')),
        const SizedBox(height: 16),
        FilledButton.icon(onPressed: _guardando ? null : _guardar, icon: const Icon(Icons.check_circle), label: const Text('Guardar acta y generar PDF')),
      ]),
    );
  }
}
