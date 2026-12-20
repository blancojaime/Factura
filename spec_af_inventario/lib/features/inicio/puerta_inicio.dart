import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app_theme.dart';
import '../../core/providers/providers.dart';
import '../home/home_screen.dart';
import 'activacion_screen.dart';
import 'login_screen.dart';

final hayUsuariosProvider = FutureProvider.autoDispose<bool>((ref) {
  ref.watch(refreshProvider);
  return ref.read(authServiceProvider).hayUsuarios();
});

/// Decide qué pantalla mostrar: presentación → licencia → crear administrador → ingreso → inicio.
class PuertaInicio extends ConsumerStatefulWidget {
  const PuertaInicio({super.key, this.presentacion = const Duration(milliseconds: 1600)});
  final Duration presentacion;
  @override
  ConsumerState<PuertaInicio> createState() => _PuertaInicioState();
}

class _PuertaInicioState extends ConsumerState<PuertaInicio> {
  bool _listo = false;

  @override
  void initState() {
    super.initState();
    Future<void>.delayed(widget.presentacion, () {
      if (mounted) setState(() => _listo = true);
    });
  }

  @override
  Widget build(BuildContext context) {
    final lic = ref.watch(licenciaProvider);
    final hay = ref.watch(hayUsuariosProvider);
    final sesion = ref.watch(sesionProvider);
    Widget contenido;
    if (!_listo || lic.isLoading || hay.isLoading) {
      contenido = const PantallaPresentacion(key: ValueKey('splash'));
    } else if (lic.hasError) {
      contenido = Scaffold(body: Center(child: Text('Error de licencia: ${lic.error}')));
    } else if (!lic.requireValue.permiteUsar) {
      contenido = ActivacionScreen(info: lic.requireValue, bloqueada: true, key: const ValueKey('bloqueada'));
    } else if (hay.valueOrNull != true) {
      contenido = const CrearAdminScreen(key: ValueKey('admin'));
    } else if (sesion == null) {
      contenido = const LoginScreen(key: ValueKey('login'));
    } else {
      contenido = const HomeScreen(key: ValueKey('home'));
    }
    return AnimatedSwitcher(duration: const Duration(milliseconds: 450), child: contenido);
  }
}

/// Presentación con el logo JB y un degradado azul.
class PantallaPresentacion extends StatelessWidget {
  const PantallaPresentacion({super.key});
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(gradient: LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [kAzulOscuro, kAzul, kAzulClaro])),
        child: Center(
          child: TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: 1),
            duration: const Duration(milliseconds: 900),
            curve: Curves.easeOutBack,
            builder: (_, v, child) => Opacity(opacity: v.clamp(0, 1), child: Transform.scale(scale: 0.6 + 0.4 * v, child: child)),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              Container(
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(28), boxShadow: const [BoxShadow(color: Colors.black26, blurRadius: 24, offset: Offset(0, 10))]),
                child: Image.asset('assets/img/logo_jb.png', width: 220),
              ),
              const SizedBox(height: 24),
              const Text('JB-Activos', style: TextStyle(color: Colors.white, fontSize: 30, fontWeight: FontWeight.bold, letterSpacing: 1)),
              const SizedBox(height: 4),
              const Text('Inventario, codificación y control de activos fijos', style: TextStyle(color: Colors.white70)),
              const SizedBox(height: 28),
              const SizedBox(width: 28, height: 28, child: CircularProgressIndicator(strokeWidth: 3, color: Colors.white)),
            ]),
          ),
        ),
      ),
    );
  }
}
