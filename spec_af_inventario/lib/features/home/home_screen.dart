import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../app_theme.dart';
import '../../core/providers/providers.dart';
import '../../core/seguridad/licencia_service.dart';
import '../activos/activos_screen.dart';
import '../activos/codificar_screen.dart';
import '../almacen/almacen_hub_screen.dart';
import '../catalogo/catalogo_screen.dart';
import '../config/config_screen.dart';
import '../edificios/edificios_screen.dart';
import '../etiquetas/etiquetas_screen.dart';
import '../exportar/exportar_screen.dart';
import '../inicio/activacion_screen.dart';
import '../paquetes/paquetes_screen.dart';
import '../reportes/reportes_screen.dart';

class _Opcion {
  final IconData icono;
  final String titulo;
  final List<Color> colores;
  final Widget Function() destino;
  const _Opcion(this.icono, this.titulo, this.colores, this.destino);
}

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final stats = ref.watch(statsProvider);
    final user = ref.watch(sesionProvider);
    final lic = ref.watch(licenciaProvider).valueOrNull;
    final entidad = ref.watch(entidadProvider).valueOrNull;
    final moneda = NumberFormat('#,##0.00', 'es');
    final verInv = user?.veInventario ?? false;
    final verAlm = (user?.veAlmacen ?? false) && (entidad?.moduloAlmacen ?? false);

    final opciones = <_Opcion>[
      if (verInv) ...[
        _Opcion(Icons.apartment, '1 · Edificios y ambientes', const [Color(0xFF2F6DB5), Color(0xFF5BA3E0)], () => const EdificiosScreen()),
        _Opcion(Icons.account_tree, '2 · Catálogo contable', const [Color(0xFF00897B), Color(0xFF4DB6AC)], () => const CatalogoScreen()),
        _Opcion(Icons.qr_code_2, '3 · Codificar ambiente', const [Color(0xFF6A1B9A), Color(0xFFAB47BC)], () => const CodificarScreen()),
        _Opcion(Icons.print, '4 · Etiquetas (stickers)', const [Color(0xFFEF6C00), Color(0xFFFFB74D)], () => const EtiquetasScreen()),
        _Opcion(Icons.inventory_2, '5 · Fichas de activos', const [Color(0xFF1565C0), Color(0xFF64B5F6)], () => const ActivosScreen()),
        _Opcion(Icons.assessment, '6 · Reportes y actas', const [Color(0xFFC62828), Color(0xFFEF9A9A)], () => const ReportesScreen()),
        _Opcion(Icons.merge_type, '7 · Paquetes y consolidación', const [Color(0xFF283593), Color(0xFF7986CB)], () => const PaquetesScreen()),
        _Opcion(Icons.backup, 'Exportar y respaldo', const [Color(0xFF2E7D32), Color(0xFF81C784)], () => const ExportarScreen()),
      ],
      if (verAlm)
        _Opcion(Icons.warehouse, 'Unidad de Activos Fijos (Almacén)', const [Color(0xFFAD1457), Color(0xFFF06292)], () => const AlmacenHubScreen()),
      if (user?.esAdmin ?? false)
        _Opcion(Icons.settings, 'Configuración', const [Color(0xFF455A64), Color(0xFF90A4AE)], () => const ConfigScreen()),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Row(children: [
          ClipRRect(borderRadius: BorderRadius.circular(6), child: Image.asset('assets/img/logo_jb_monograma.png', height: 28, fit: BoxFit.contain)),
          const SizedBox(width: 10),
          const Text('JB-Activos'),
        ]),
        actions: [
          if (user != null)
            PopupMenuButton<String>(
              tooltip: 'Mi cuenta',
              icon: const Icon(Icons.account_circle),
              onSelected: (v) {
                if (v == 'salir') ref.read(sesionProvider.notifier).state = null;
                if (v == 'lic') Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivacionScreen(info: lic!)));
                if (v == 'clave') cambiarClavePropia(context, ref);
              },
              itemBuilder: (_) => [
                PopupMenuItem(enabled: false, child: Text('${user.nombre}\n${user.usuario} · ${nombreRolUsuario(user.rol)}')),
                const PopupMenuItem(value: 'clave', child: ListTile(leading: Icon(Icons.password), title: Text('Cambiar mi contraseña'), dense: true)),
                if (lic != null) const PopupMenuItem(value: 'lic', child: ListTile(leading: Icon(Icons.verified_user), title: Text('Licencia'), dense: true)),
                const PopupMenuItem(value: 'salir', child: ListTile(leading: Icon(Icons.logout), title: Text('Cerrar sesión'), dense: true)),
              ],
            ),
        ],
      ),
      body: Container(
        decoration: const BoxDecoration(gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [Color(0xFFDCEBFA), Color(0xFFF4F8FD)])),
        child: ListView(padding: const EdgeInsets.all(14), children: [
          if (lic != null && lic.estado != EstadoLicencia.activa) _BannerLicencia(info: lic),
          _Saludo(nombre: user?.nombre ?? '', rol: user == null ? '' : nombreRolUsuario(user.rol)),
          const SizedBox(height: 10),
          stats.when(
            loading: () => const LinearProgressIndicator(),
            error: (e, _) => Text('Error: $e'),
            data: (s) => Row(children: [
              Expanded(child: _Dato(Icons.inventory_2, '${s['activos']}', 'Activos', const Color(0xFF1565C0))),
              const SizedBox(width: 8),
              Expanded(child: _Dato(Icons.apartment, '${s['edificios']}', 'Edificios', const Color(0xFF00897B))),
              const SizedBox(width: 8),
              Expanded(child: _Dato(Icons.meeting_room, '${s['ambientes']}', 'Ambientes', const Color(0xFF6A1B9A))),
              const SizedBox(width: 8),
              Expanded(child: _Dato(Icons.payments, moneda.format((s['valor'] as num).toDouble()), 'Valor', const Color(0xFFEF6C00))),
            ]),
          ),
          const SizedBox(height: 14),
          if (opciones.isEmpty)
            const Card(child: Padding(padding: EdgeInsets.all(20), child: Text('Su usuario no tiene módulos habilitados. Consulte al administrador.')))
          else
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              childAspectRatio: 1.3,
              children: [
                for (var i = 0; i < opciones.length; i++)
                  _Entrada(
                    indice: i,
                    child: _TileAnimado(
                      opcion: opciones[i],
                      onTap: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => opciones[i].destino())),
                    ),
                  ),
              ],
            ),
          const SizedBox(height: 16),
          Text('Funciona 100% sin conexión. Los datos se guardan en este dispositivo.\nJaime Blanco · Consultor Administrativo Financiero',
              textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
        ]),
      ),
    );
  }
}

String nombreRolUsuario(String rol) => switch (rol) {
      'ADMIN' => 'Administrador',
      'INVENTARIADOR' => 'Inventariador',
      'ALMACEN' => 'Unidad de Activos Fijos',
      _ => rol,
    };

/// Diálogo para que cualquier usuario cambie su propia contraseña.
Future<void> cambiarClavePropia(BuildContext context, WidgetRef ref) async {
  final user = ref.read(sesionProvider);
  if (user == null) return;
  final a = TextEditingController(), n = TextEditingController(), r = TextEditingController();
  final ok = await showDialog<bool>(
    context: context,
    builder: (c) => AlertDialog(
      title: const Text('Cambiar mi contraseña'),
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: a, obscureText: true, decoration: const InputDecoration(labelText: 'Contraseña actual')),
        TextField(controller: n, obscureText: true, decoration: const InputDecoration(labelText: 'Contraseña nueva (mín. 6)')),
        TextField(controller: r, obscureText: true, decoration: const InputDecoration(labelText: 'Repetir contraseña nueva')),
      ]),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Cambiar')),
      ],
    ),
  );
  if (ok != true || !context.mounted) return;
  try {
    if (n.text != r.text) throw 'Las contraseñas nuevas no coinciden';
    await ref.read(authServiceProvider).cambiarClavePropia(user.id, a.text, n.text);
    if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Contraseña actualizada')));
  } catch (e) {
    if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
  }
}

class _Saludo extends StatelessWidget {
  const _Saludo({required this.nombre, required this.rol});
  final String nombre, rol;
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          gradient: const LinearGradient(colors: [kAzulOscuro, kAzul, kAzulClaro]),
          borderRadius: BorderRadius.circular(18),
          boxShadow: const [BoxShadow(color: Colors.black26, blurRadius: 8, offset: Offset(0, 3))],
        ),
        child: Row(children: [
          const CircleAvatar(backgroundColor: Colors.white, child: Icon(Icons.person, color: kAzulOscuro)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('Bienvenido(a), $nombre', style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16)),
              Text(rol, style: const TextStyle(color: Colors.white70)),
            ]),
          ),
        ]),
      );
}

class _BannerLicencia extends StatelessWidget {
  const _BannerLicencia({required this.info});
  final InfoLicencia info;
  @override
  Widget build(BuildContext context) => Card(
        color: const Color(0xFFFFF3E0),
        child: ListTile(
          leading: const Icon(Icons.hourglass_bottom, color: Color(0xFFEF6C00)),
          title: Text(info.resumen, style: const TextStyle(fontWeight: FontWeight.w600)),
          subtitle: const Text('Toque para activar con el código del autor'),
          onTap: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivacionScreen(info: info))),
        ),
      );
}

class _Dato extends StatelessWidget {
  const _Dato(this.icono, this.valor, this.etiqueta, this.color);
  final IconData icono;
  final String valor, etiqueta;
  final Color color;
  @override
  Widget build(BuildContext context) => Card(
        margin: EdgeInsets.zero,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 6),
          child: Column(children: [
            Icon(icono, color: color, size: 22),
            const SizedBox(height: 2),
            FittedBox(child: Text(valor, style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: color))),
            Text(etiqueta, style: Theme.of(context).textTheme.labelSmall),
          ]),
        ),
      );
}

/// Entrada escalonada (aparece deslizando y con fundido).
class _Entrada extends StatelessWidget {
  const _Entrada({required this.indice, required this.child});
  final int indice;
  final Widget child;
  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: 1),
        duration: Duration(milliseconds: 350 + indice * 90),
        curve: Curves.easeOutCubic,
        builder: (_, v, c) => Opacity(opacity: v, child: Transform.translate(offset: Offset(0, 24 * (1 - v)), child: c)),
        child: child,
      );
}

/// Tarjeta con degradado y un icono con movimiento suave y continuo.
class _TileAnimado extends StatefulWidget {
  const _TileAnimado({required this.opcion, required this.onTap});
  final _Opcion opcion;
  final VoidCallback onTap;
  @override
  State<_TileAnimado> createState() => _TileAnimadoState();
}

class _TileAnimadoState extends State<_TileAnimado> with SingleTickerProviderStateMixin {
  AnimationController? _c;

  @override
  void initState() {
    super.initState();
    if (kAnimacionesContinuas) _c = AnimationController(vsync: this, duration: const Duration(milliseconds: 2600))..repeat(reverse: true);
  }

  @override
  void dispose() {
    _c?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final o = widget.opcion;
    final icono = Icon(o.icono, size: 40, color: Colors.white);
    return Material(
      borderRadius: BorderRadius.circular(18),
      elevation: 4,
      shadowColor: o.colores.first.withValues(alpha: .5),
      child: Ink(
        decoration: BoxDecoration(borderRadius: BorderRadius.circular(18), gradient: LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: o.colores)),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: widget.onTap,
          child: Padding(
            padding: const EdgeInsets.all(8),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
              _c == null
                  ? icono
                  : AnimatedBuilder(
                      animation: _c!,
                      builder: (_, child) {
                        final t = Curves.easeInOut.transform(_c!.value);
                        return Transform.translate(offset: Offset(0, -4 * t), child: Transform.rotate(angle: math.sin(t * math.pi) * 0.08, child: child));
                      },
                      child: icono,
                    ),
              const SizedBox(height: 8),
              Text(o.titulo, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600)),
            ]),
          ),
        ),
      ),
    );
  }
}
