import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app_theme.dart';
import '../../core/providers/providers.dart';
import '../../core/seguridad/auth_service.dart';
import '../../core/seguridad/licencia_service.dart';
import '../../core/widgets/comunes.dart';
import 'activacion_screen.dart';

/// Fondo común de las pantallas de acceso.
class FondoAcceso extends StatelessWidget {
  const FondoAcceso({super.key, required this.hijo});
  final Widget hijo;
  @override
  Widget build(BuildContext context) => Scaffold(
        body: Container(
          width: double.infinity,
          height: double.infinity,
          decoration: const BoxDecoration(gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [kAzulOscuro, kAzul, Color(0xFFEAF2FB)], stops: [0, 0.45, 1])),
          child: SafeArea(child: Center(child: SingleChildScrollView(padding: const EdgeInsets.all(20), child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 440), child: hijo)))),
        ),
      );
}

class _TarjetaAcceso extends StatelessWidget {
  const _TarjetaAcceso({required this.titulo, required this.hijos, this.subtitulo});
  final String titulo;
  final String? subtitulo;
  final List<Widget> hijos;
  @override
  Widget build(BuildContext context) => Column(children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 12),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), boxShadow: const [BoxShadow(color: Colors.black26, blurRadius: 16, offset: Offset(0, 6))]),
          child: Image.asset('assets/img/logo_jb.png', width: 170),
        ),
        const SizedBox(height: 18),
        Card(
          elevation: 6,
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(titulo, style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold, color: kAzulOscuro)),
              if (subtitulo != null) Padding(padding: const EdgeInsets.only(top: 4), child: Text(subtitulo!)),
              const SizedBox(height: 16),
              ...hijos,
            ]),
          ),
        ),
      ]);
}

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});
  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _u = TextEditingController();
  final _c = TextEditingController();
  bool _ver = false;
  bool _ocupado = false;
  String? _error;

  Future<void> _ingresar() async {
    setState(() {
      _ocupado = true;
      _error = null;
    });
    try {
      final u = await ref.read(authServiceProvider).ingresar(_u.text, _c.text);
      ref.read(sesionProvider.notifier).state = u;
    } on AuthException catch (e) {
      setState(() => _error = e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _recuperar() async {
    final cod = TextEditingController();
    final nueva = TextEditingController();
    final svc = ref.read(licenciaServiceProvider);
    final id = await svc.idEquipo();
    if (!mounted) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: const Text('Recuperar acceso de administrador'),
        content: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Envíe este ID de equipo al autor del sistema (JB) y solicite un código de recuperación:'),
            const SizedBox(height: 6),
            SelectableText(id, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
            const SizedBox(height: 12),
            TextField(controller: cod, minLines: 2, maxLines: 4, decoration: const InputDecoration(labelText: 'Código de recuperación')),
            const SizedBox(height: 10),
            TextField(controller: nueva, obscureText: true, decoration: const InputDecoration(labelText: 'Nueva contraseña del administrador (mín. 6)')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(d, true), child: const Text('Restablecer')),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    final err = await svc.validarRecuperacion(cod.text);
    if (err != null) {
      if (mounted) aviso(context, err, error: true);
      return;
    }
    try {
      await ref.read(authServiceProvider).restablecerAdmin(nueva.text);
      final admin = await ref.read(authServiceProvider).usuarioAdmin();
      if (mounted) aviso(context, 'Contraseña restablecida. Ingrese con el usuario "$admin".');
    } on AuthException catch (e) {
      if (mounted) aviso(context, e.mensaje, error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final lic = ref.watch(licenciaProvider).valueOrNull;
    return FondoAcceso(
      hijo: Column(children: [
        _TarjetaAcceso(titulo: 'Iniciar sesión', subtitulo: 'Ingrese con su usuario y contraseña', hijos: [
          TextField(
            controller: _u,
            autofocus: true,
            textInputAction: TextInputAction.next,
            decoration: const InputDecoration(labelText: 'Usuario', prefixIcon: IcCampo(Icons.person_outline)),
            autocorrect: false,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _c,
            obscureText: !_ver,
            onSubmitted: (_) => _ingresar(),
            decoration: InputDecoration(
              labelText: 'Contraseña',
              prefixIcon: const IcCampo(Icons.lock_outline),
              suffixIcon: IconButton(icon: Icon(_ver ? Icons.visibility_off : Icons.visibility), onPressed: () => setState(() => _ver = !_ver)),
            ),
          ),
          if (_error != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error))),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: _ocupado ? null : _ingresar,
            icon: _ocupado ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Ic(Icons.login),
            label: const Text('Ingresar'),
          ),
          TextButton(onPressed: _recuperar, child: const Text('¿Olvidó la contraseña del administrador?')),
        ]),
        const SizedBox(height: 12),
        if (lic != null)
          InkWell(
            onTap: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivacionScreen(info: lic))),
            borderRadius: BorderRadius.circular(20),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20)),
              child: Row(mainAxisSize: MainAxisSize.min, children: [
                Icon(lic.estado == EstadoLicencia.activa ? Icons.verified : Icons.timer_outlined, size: 18, color: kAzulOscuro),
                const SizedBox(width: 8),
                Flexible(child: Text('${lic.resumen} · Activar licencia', style: const TextStyle(fontSize: 13), overflow: TextOverflow.ellipsis)),
              ]),
            ),
          ),
        const SizedBox(height: 8),
        Text('JB-Activos · Jaime Blanco, Consultor Administrativo Financiero', style: Theme.of(context).textTheme.labelSmall),
      ]),
    );
  }
}

class CrearAdminScreen extends ConsumerStatefulWidget {
  const CrearAdminScreen({super.key});
  @override
  ConsumerState<CrearAdminScreen> createState() => _CrearAdminScreenState();
}

class _CrearAdminScreenState extends ConsumerState<CrearAdminScreen> {
  final _nombre = TextEditingController();
  final _usuario = TextEditingController(text: 'admin');
  final _c1 = TextEditingController();
  final _c2 = TextEditingController();
  String? _error;

  Future<void> _crear() async {
    if (_c1.text != _c2.text) {
      setState(() => _error = 'Las contraseñas no coinciden.');
      return;
    }
    try {
      final auth = ref.read(authServiceProvider);
      await auth.crear(usuario: _usuario.text, nombre: _nombre.text, rol: kRolAdmin, clave: _c1.text, cargo: 'Administrador');
      final u = await auth.ingresar(_usuario.text, _c1.text);
      ref.refrescar();
      ref.read(sesionProvider.notifier).state = u;
    } on AuthException catch (e) {
      setState(() => _error = e.mensaje);
    }
  }

  @override
  Widget build(BuildContext context) {
    return FondoAcceso(
      hijo: _TarjetaAcceso(titulo: 'Bienvenido a JB-Activos', subtitulo: 'Cree el usuario administrador. Con él podrá crear los demás usuarios (inventariadores y Unidad de Activos Fijos).', hijos: [
        TextField(controller: _nombre, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Nombre completo *', prefixIcon: IcCampo(Icons.badge_outlined))),
        const SizedBox(height: 12),
        TextField(controller: _usuario, autocorrect: false, decoration: const InputDecoration(labelText: 'Usuario *', prefixIcon: IcCampo(Icons.person_outline))),
        const SizedBox(height: 12),
        TextField(controller: _c1, obscureText: true, decoration: const InputDecoration(labelText: 'Contraseña * (mín. 6)', prefixIcon: IcCampo(Icons.lock_outline))),
        const SizedBox(height: 12),
        TextField(controller: _c2, obscureText: true, decoration: const InputDecoration(labelText: 'Repetir contraseña *', prefixIcon: IcCampo(Icons.lock_reset))),
        if (_error != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error))),
        const SizedBox(height: 16),
        FilledButton.icon(onPressed: _crear, icon: const Ic(Icons.check), label: const Text('Crear administrador y entrar')),
        const SizedBox(height: 8),
        const Text('Guarde su contraseña en un lugar seguro. Si la olvida, solo el autor del sistema puede generar un código de recuperación.', style: TextStyle(fontSize: 12)),
      ]),
    );
  }
}
