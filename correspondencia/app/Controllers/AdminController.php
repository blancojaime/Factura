<?php
declare(strict_types=1);
namespace App\Controllers;

use App\Core\{Audit, Auth, Controller, DB};
use App\Services\{Ajustes, ImportadorCargos, Numerador, Usuarios};

final class AdminController extends Controller
{
    protected array $roles = ['entidad' => ['admin'], 'importar' => ['admin'], 'importar_confirmar' => ['admin'], 'importar_eliminar' => ['admin'], 'usuarios_eliminar' => ['admin'], 'plantilla' => ['admin'], 'diagnostico' => ['admin'], 'credenciales' => ['admin'], 'credenciales_cerrar' => ['admin'], 'nombres' => ['admin'], 'oficinas' => ['admin'], 'oficina' => ['admin'], 'usuarios' => ['admin'], 'usuario' => ['admin'], 'tipos' => ['admin'], 'tipo' => ['admin'], 'auditoria' => ['admin']];

    private function pag(string $tpl, string $titulo, array $d = []): void
    {
        $this->view($tpl, $d + ['menu' => 'admin', 'titulo' => $titulo]);
    }


    /** Nombre oficial de la entidad y logo (se imprimen en hojas de ruta, etiquetas y cargos). */
    public function entidad(): void
    {
        if ($this->esPost()) {
            Ajustes::set('entidad_nombre', mb_substr($this->in('nombre'), 0, 150));
            Ajustes::set('entidad_superior', mb_substr($this->in('superior'), 0, 150));
            $up = rtrim(trim($this->in('url_publica')), '/');
            if ($up !== '' && !preg_match('#^https?://[A-Za-z0-9.-]+(:\d+)?(/[\w./-]*)?$#', $up)) throw new \RuntimeException('La dirección pública debe comenzar con http:// o https:// (ejemplo: https://gamlaja.com).');
            Ajustes::set('url_publica', $up);
            $fmt = trim($this->in('cite_formato')) ?: Numerador::CITE_FORMATO;
            if (!Numerador::formatoValido($fmt)) throw new \RuntimeException('El formato del CITE debe incluir {N} (número) y {AÑO}. Ejemplo: {OFICINA}-{TIPO}-{N}/{AÑO}');
            Ajustes::set('cite_formato', $fmt);
            Ajustes::set('cite_digitos', (string)max(1, min(6, (int)$this->in('cite_digitos'))));
            Ajustes::set('papel', isset(papeles()[$this->in('papel')]) ? $this->in('papel') : 'carta');
            $dir = ROOT . '/storage/uploads/entidad';
            if ($this->in('quitar_logo') === '1' && ($p = Ajustes::logoPath())) { @unlink($p); Ajustes::set('logo', ''); }
            $f = $_FILES['logo'] ?? null;
            if ($f && $f['error'] !== UPLOAD_ERR_NO_FILE) {
                if ($f['error'] !== UPLOAD_ERR_OK) throw new \RuntimeException('No se pudo subir el logo.');
                if ($f['size'] > 1048576) throw new \RuntimeException('El logo no debe superar 1 MB.');
                $info = @getimagesize($f['tmp_name']);
                $ext = [IMAGETYPE_PNG => 'png', IMAGETYPE_JPEG => 'jpg'][$info[2] ?? 0] ?? null;
                if (!$ext) throw new \RuntimeException('El logo debe ser una imagen PNG o JPG.');
                if (!is_dir($dir)) mkdir($dir, 0750, true);
                if ($old = Ajustes::logoPath()) @unlink($old);
                $nombre = 'logo_' . bin2hex(random_bytes(4)) . '.' . $ext;
                if (!move_uploaded_file($f['tmp_name'], "$dir/$nombre")) throw new \RuntimeException('No se pudo guardar el logo.');
                Ajustes::set('logo', $nombre);
            }
            Audit::log('datos_entidad', 'ajustes', null);
            flash('Datos de la entidad guardados.');
            redirect('admin/entidad');
        }
        $this->pag('admin/entidad', 'Datos de la entidad', ['nombre' => Ajustes::entidad(), 'superior' => Ajustes::superior(), 'logo' => Ajustes::logoUrl(), 'url_publica' => Ajustes::get('url_publica'), 'cite_formato' => Ajustes::get('cite_formato', Numerador::CITE_FORMATO), 'cite_digitos' => (int)Ajustes::get('cite_digitos', '2'), 'papel' => Ajustes::get('papel', 'carta')]);
    }

    public function importar(): void
    {
        if ($this->esPost()) {
            $f = $_FILES['archivo'] ?? null;
            if (!$f || $f['error'] !== UPLOAD_ERR_OK) throw new \RuntimeException('Seleccione el archivo Excel (.xlsx) con los cargos y oficinas.');
            if ($f['size'] > 2 * 1048576) throw new \RuntimeException('El archivo es demasiado grande (máximo 2 MB).');
            $_SESSION['plan_import'] = ImportadorCargos::planificar(ImportadorCargos::leer($f['tmp_name'], $f['name']));
            $_SESSION['plan_archivo'] = $f['name'];
            redirect('admin/importar');
        }
        $lotes = DB::all('SELECT i.*, u.login FROM importaciones i LEFT JOIN usuarios u ON u.id=i.usuario_id ORDER BY i.id DESC LIMIT 30');
        $this->pag('admin/importar', 'Importar cargos y oficinas desde Excel', ['plan' => $_SESSION['plan_import'] ?? null, 'lotes' => $lotes]);
    }

    public function importar_confirmar(): void
    {
        $plan = $_SESSION['plan_import'] ?? null;
        if (!$plan) throw new \RuntimeException('No hay una importación pendiente. Suba el archivo nuevamente.');
        if ($this->in('cancelar') === '1') { unset($_SESSION['plan_import']); flash('Importación cancelada.'); redirect('admin/importar'); }
        if (($plan['modo'] ?? '') === 'nombres') {
            $n = ImportadorCargos::aplicarNombres($plan); unset($_SESSION['plan_import']);
            flash($n . ' nombre(s) asignado(s) a sus cargos.');
            redirect('admin/importar');
        }
        $_SESSION['credenciales'] = ImportadorCargos::aplicar($plan, (string)($_SESSION['plan_archivo'] ?? ''));
        unset($_SESSION['plan_import']);
        flash(count($_SESSION['credenciales']) . ' usuario(s) creado(s). Guarde o imprima la lista de claves temporales.');
        redirect('admin/credenciales');
    }

    /** Descarga la plantilla de Excel con la estructura que debe tener el archivo a importar. */
    public function plantilla(): void
    {
        $b = ImportadorCargos::plantillaXlsx();
        header('Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
        header('Content-Disposition: attachment; filename="Plantilla_Importar_Cargos.xlsx"');
        header('Content-Length: ' . strlen($b));
        echo $b; exit;
    }

    /** Deshace una importación (Eliminar registros): borra lo que creó, salvo lo que ya tiene trámites. */
    public function importar_eliminar(): void
    {
        $r = ImportadorCargos::eliminar($this->inInt('id'));
        flash($r['usuarios_borrados'] . ' usuario(s) y ' . $r['oficinas_borradas'] . ' oficina(s) eliminados.' . ($r['usuarios_conservados'] + $r['oficinas_conservadas'] ? ' ' . ($r['usuarios_conservados'] + $r['oficinas_conservadas']) . ' registro(s) se conservaron porque ya tienen trámites o actividad.' : ''));
        foreach (array_slice($r['detalle'], 0, 8) as $d) flash($d, 'warn');
        unset($_SESSION['credenciales']);
        redirect('admin/importar');
    }

    /** Estado del servidor: ayuda a encontrar la causa de problemas de hosting (límites, sesiones, permisos, errores recientes). */
    public function diagnostico(): void
    {
        $dir = fn(string $p) => is_dir($p) ? (is_writable($p) ? 'Existe y se puede escribir' : 'Existe, pero NO se puede escribir') : 'No existe';
        $https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https';
        $log = ROOT . '/storage/logs/error.log';
        $ultimas = is_file($log) ? implode("\n", array_slice(file($log, FILE_IGNORE_NEW_LINES) ?: [], -25)) : '';
        $this->pag('admin/diagnostico', 'Diagnóstico del servidor', ['filas' => [
            'Versión del sistema' => version_sistema() ?: '—',
            'Versión de PHP' => PHP_VERSION . ' (' . PHP_SAPI . ')',
            'Extensiones necesarias' => implode(', ', array_map(fn($x) => $x . (extension_loaded($x) ? ' ✔' : ' ✘ FALTA'), ['pdo_mysql', 'mbstring', 'fileinfo', 'dom', 'zip'])),
            'Base de datos' => (string)DB::val('SELECT VERSION()') . ' — hora del servidor de BD: ' . (string)DB::val('SELECT NOW()'),
            'Hora de PHP / zona horaria' => date('d/m/Y H:i:s') . ' — ' . date_default_timezone_get(),
            'Conexión segura (HTTPS) detectada' => $https ? 'Sí' : 'No (si el sitio usa https y aquí dice No, avise al administrador del hosting)',
            'Dirección con la que ingresó' => ($https ? 'https' : 'http') . '://' . ($_SERVER['HTTP_HOST'] ?? '?'),
            'Dirección pública para los QR' => url_publica(),
            'upload_max_filesize / post_max_size' => ini_get('upload_max_filesize') . ' / ' . ini_get('post_max_size') . ' (el sistema acepta hasta ' . (int)\App\Core\Config::get('max_upload_mb', 10) . ' MB por archivo)',
            'memory_limit / max_execution_time' => ini_get('memory_limit') . ' / ' . ini_get('max_execution_time') . ' s',
            'Carpeta de sesiones' => session_save_path() . ' — ' . $dir((string)session_save_path()),
            'Vida de la sesión en el servidor (gc_maxlifetime)' => ini_get('session.gc_maxlifetime') . ' s (el sistema pide ' . 14400 . ' s)',
            'Carpeta storage/uploads' => $dir(ROOT . '/storage/uploads'),
            'Carpeta storage/backups' => $dir(ROOT . '/storage/backups'),
            'Carpeta storage/logs' => $dir(ROOT . '/storage/logs'),
            'Carpeta config' => $dir(ROOT . '/config'),
            'Función exec() (respaldo automático)' => function_exists('exec') && !in_array('exec', array_map('trim', explode(',', (string)ini_get('disable_functions'))), true) ? 'Disponible' : 'Deshabilitada (use el respaldo del proveedor)',
            'Tamaño de papel por defecto' => papeles()[papel_actual()][0],
        ], 'ultimas' => $ultimas]);
    }

    public function credenciales(): void
    {
        $cred = $_SESSION['credenciales'] ?? [];
        if ($this->in('csv') === '1' && $cred) {
            header('Content-Type: text/csv; charset=utf-8');
            header('Content-Disposition: attachment; filename="claves_temporales.csv"');
            $o = fopen('php://output', 'w'); fwrite($o, "\xEF\xBB\xBF");
            fputcsv($o, ['Oficina', 'Cargo', 'Usuario', 'Clave temporal'], ';');
            foreach ($cred as $c) fputcsv($o, [$c['oficina'], $c['cargo'], $c['login'], $c['clave']], ';');
            fclose($o);
            return;
        }
        $this->pag('admin/credenciales', 'Claves temporales', ['cred' => $cred]);
    }

    public function credenciales_cerrar(): void
    {
        unset($_SESSION['credenciales']);
        flash('Lista de claves eliminada del servidor.');
        redirect('admin/nombres');
    }

    /** Asignación rápida de nombres reales a los usuarios "Por asignar". */
    public function nombres(): void
    {
        if ($this->esPost()) {
            $n = 0;
            foreach ((array)($_POST['nombre'] ?? []) as $id => $nombre) {
                $nombre = mb_substr(trim((string)$nombre), 0, 120);
                if ($nombre === '') continue;
                $n += DB::exec('UPDATE usuarios SET nombre=?, mosca=? WHERE id=?', [$nombre, mb_strtoupper(implode('', array_map(fn($w) => mb_substr($w, 0, 1), array_slice(preg_split('/\s+/u', $nombre), 0, 2)))), (int)$id]);
            }
            Audit::log('asignar_nombres', 'usuario', null, "$n nombres");
            flash("$n nombre(s) guardado(s).");
            redirect('admin/nombres');
        }
        $this->pag('admin/nombres', 'Asignar nombres', ['rows' => DB::all("SELECT u.id, u.login, u.cargo, o.nombre AS oficina FROM usuarios u JOIN oficinas o ON o.id=u.oficina_id WHERE u.nombre='Por asignar' ORDER BY o.nombre, u.cargo")]);
    }

    public function oficinas(): void
    {
        $this->pag('admin/oficinas', 'Oficinas', ['rows' => DB::all('SELECT o.*, p.nombre AS padre, (SELECT COUNT(*) FROM usuarios u WHERE u.oficina_id=o.id AND u.activo=1) AS n FROM oficinas o LEFT JOIN oficinas p ON p.id=o.padre_id ORDER BY o.nombre')]);
    }

    public function oficina(): void
    {
        $id = $this->inInt('id');
        $o = $id ? DB::one('SELECT * FROM oficinas WHERE id=?', [$id]) : ['id' => 0, 'nombre' => '', 'sigla' => '', 'padre_id' => null, 'activa' => 1];
        if (!$o) throw new \RuntimeException('Oficina no encontrada.');
        if ($this->esPost()) {
            $d = ['nombre' => mb_substr($this->in('nombre'), 0, 150), 'sigla' => strtoupper(mb_substr($this->in('sigla'), 0, 20)), 'sigla_cite' => strtoupper(mb_substr($this->in('sigla_cite'), 0, 20)) ?: null, 'padre_id' => $this->inInt('padre_id') ?: null, 'activa' => $this->in('activa') === '1' ? 1 : 0];
            if ($d['nombre'] === '' || !preg_match('/^[A-Z0-9._-]{1,20}$/', $d['sigla'])) throw new \RuntimeException('Nombre y sigla (letras/números, sin espacios) son obligatorios.');
            if ($d['sigla_cite'] !== null && !preg_match('/^[A-Z0-9._-]{1,20}$/', $d['sigla_cite'])) throw new \RuntimeException('Las siglas del CITE solo pueden tener letras y números, sin espacios (ejemplo: SMAF).');
            if (DB::val('SELECT 1 FROM oficinas WHERE sigla=? AND id<>?', [$d['sigla'], $id])) throw new \RuntimeException('Ya existe una oficina con esa sigla.');
            if ($id) { DB::update('oficinas', $id, $d); } else { $id = DB::insert('oficinas', $d); }
            Audit::log('guardar_oficina', 'oficina', $id);
            flash('Oficina guardada.');
            redirect('admin/oficinas');
        }
        $this->pag('admin/oficina', $id ? 'Editar oficina' : 'Nueva oficina', ['o' => $o, 'padres' => DB::all('SELECT id, nombre FROM oficinas WHERE id<>? ORDER BY nombre', [$id])]);
    }

    public function usuarios(): void
    {
        $this->pag('admin/usuarios', 'Usuarios', ['rows' => DB::all('SELECT u.*, o.nombre AS oficina, j.nombre AS jefe FROM usuarios u JOIN oficinas o ON o.id=u.oficina_id LEFT JOIN usuarios j ON j.id=u.jefe_id ORDER BY o.nombre, u.nombre')]);
    }

    /** Elimina o desactiva uno o varios usuarios marcados (los que ya tienen trámites no se borran). */
    public function usuarios_eliminar(): void
    {
        $ids = $this->inInt('solo') ? [$this->inInt('solo')] : $this->ids();
        if ($this->in('accion') === 'desactivar') {
            flash(Usuarios::desactivar($ids) . ' usuario(s) desactivado(s). Ya no pueden ingresar; su historial se conserva.');
            redirect('admin/usuarios');
        }
        $r = Usuarios::eliminar($ids);
        flash($r['borrados'] . ' usuario(s) eliminado(s).' . ($r['conservados'] ? ' ' . count($r['conservados']) . ' no se eliminaron porque ya tienen trámites: ' . implode('; ', array_slice($r['conservados'], 0, 6)) . (count($r['conservados']) > 6 ? '…' : '') . '. Puede desactivarlos con «Desactivar seleccionados».' : ''), $r['borrados'] ? 'ok' : 'warn');
        foreach (array_slice($r['omitidos'], 0, 5) as $o) flash($o, 'warn');
        redirect('admin/usuarios');
    }

    public function usuario(): void
    {
        $id = $this->inInt('id');
        $u = $id ? DB::one('SELECT * FROM usuarios WHERE id=?', [$id]) : ['id' => 0, 'login' => '', 'nombre' => '', 'cargo' => '', 'mosca' => '', 'email' => '', 'genero' => 'M', 'oficina_id' => 0, 'jefe_id' => null, 'rol' => 'usuario', 'activo' => 1];
        if (!$u) throw new \RuntimeException('Usuario no encontrado.');
        if ($this->esPost()) {
            $d = [
                'nombre' => mb_substr($this->in('nombre'), 0, 120), 'cargo' => mb_substr($this->in('cargo'), 0, 150), 'mosca' => mb_substr($this->in('mosca'), 0, 10),
                'email' => $this->in('email'), 'genero' => $this->in('genero') === 'F' ? 'F' : 'M', 'oficina_id' => $this->inInt('oficina_id'),
                'jefe_id' => $this->inInt('jefe_id') ?: null,
                'rol' => in_array($this->in('rol'), ['admin', 'jefe', 'usuario', 'ventanilla'], true) ? $this->in('rol') : 'usuario',
                'activo' => $this->in('activo') === '1' ? 1 : 0,
            ];
            if ($d['nombre'] === '' || !DB::val('SELECT 1 FROM oficinas WHERE id=?', [$d['oficina_id']])) throw new \RuntimeException('Nombre y oficina son obligatorios.');
            if ($d['email'] !== '' && !filter_var($d['email'], FILTER_VALIDATE_EMAIL)) throw new \RuntimeException('Correo inválido.');
            if ($id && $d['jefe_id'] === $id) throw new \RuntimeException('Un usuario no puede ser su propio jefe.');
            if ($id === Auth::id() && (!$d['activo'] || $d['rol'] !== 'admin')) throw new \RuntimeException('No puede desactivarse ni quitarse el rol de administrador a sí mismo.');
            $pass = (string)($_POST['password'] ?? '');
            if ($id) {
                if ($pass !== '') { if (mb_strlen($pass) < 8) throw new \RuntimeException('La contraseña debe tener al menos 8 caracteres.'); $d['password_hash'] = password_hash($pass, PASSWORD_DEFAULT); if ($id !== Auth::id()) $d['cambiar_clave'] = 1; }
                DB::update('usuarios', $id, $d);
            } else {
                $login = $this->in('login');
                if (!preg_match('/^[A-Za-z0-9_.-]{3,60}$/', $login)) throw new \RuntimeException('Usuario inválido (3-60 caracteres: letras, números, . _ -).');
                if (DB::val('SELECT 1 FROM usuarios WHERE login=?', [$login])) throw new \RuntimeException('Ese nombre de usuario ya existe.');
                if (mb_strlen($pass) < 8) throw new \RuntimeException('La contraseña debe tener al menos 8 caracteres.');
                $id = DB::insert('usuarios', $d + ['login' => $login, 'password_hash' => password_hash($pass, PASSWORD_DEFAULT), 'cambiar_clave' => 1]);
            }
            Audit::log('guardar_usuario', 'usuario', $id);
            flash('Usuario guardado.');
            redirect('admin/usuarios');
        }
        $this->pag('admin/usuario', $id ? 'Editar usuario' : 'Nuevo usuario', ['u' => $u, 'oficinas' => DB::all('SELECT id, nombre FROM oficinas WHERE activa=1 ORDER BY nombre'), 'jefes' => DB::all('SELECT id, nombre, cargo FROM usuarios WHERE activo=1 AND id<>? ORDER BY nombre', [$id])]);
    }

    public function tipos(): void
    {
        $this->pag('admin/tipos', 'Tipos de documento', ['rows' => DB::all('SELECT t.*, (SELECT COUNT(*) FROM tipos_documento_oficina x WHERE x.tipo_id=t.id) AS restringido FROM tipos_documento t ORDER BY t.nombre')]);
    }

    public function tipo(): void
    {
        $id = $this->inInt('id');
        $t = $id ? DB::one('SELECT * FROM tipos_documento WHERE id=?', [$id]) : ['id' => 0, 'nombre' => '', 'prefijo' => '', 'activo' => 1];
        if (!$t) throw new \RuntimeException('Tipo no encontrado.');
        if ($this->esPost()) {
            $d = ['nombre' => mb_substr($this->in('nombre'), 0, 80), 'prefijo' => strtoupper(mb_substr($this->in('prefijo'), 0, 10)), 'activo' => $this->in('activo') === '1' ? 1 : 0];
            if ($d['nombre'] === '' || !preg_match('/^[A-Z0-9]{1,10}$/', $d['prefijo'])) throw new \RuntimeException('Nombre y prefijo (letras/números) son obligatorios.');
            if (DB::val('SELECT 1 FROM tipos_documento WHERE prefijo=? AND id<>?', [$d['prefijo'], $id])) throw new \RuntimeException('Ya existe un tipo con ese prefijo.');
            DB::tx(function () use (&$id, $d) {
                if ($id) { DB::update('tipos_documento', $id, $d); } else { $id = DB::insert('tipos_documento', $d); }
                DB::exec('DELETE FROM tipos_documento_oficina WHERE tipo_id=?', [$id]);
                foreach ($this->ids('oficinas') as $of) DB::insert('tipos_documento_oficina', ['tipo_id' => $id, 'oficina_id' => $of]);
            });
            flash('Tipo de documento guardado.');
            redirect('admin/tipos');
        }
        $sel = $id ? array_column(DB::all('SELECT oficina_id FROM tipos_documento_oficina WHERE tipo_id=?', [$id]), 'oficina_id') : [];
        $this->pag('admin/tipo', $id ? 'Editar tipo' : 'Nuevo tipo', ['t' => $t, 'oficinas' => DB::all('SELECT id, nombre FROM oficinas WHERE activa=1 ORDER BY nombre'), 'sel' => array_map('intval', $sel)]);
    }

    public function auditoria(): void
    {
        $uid = $this->inInt('usuario');
        $rows = DB::all('SELECT a.*, u.login FROM auditoria a LEFT JOIN usuarios u ON u.id=a.usuario_id' . ($uid ? ' WHERE a.usuario_id=' . $uid : '') . ' ORDER BY a.id DESC LIMIT 300');
        $this->pag('admin/auditoria', 'Auditoría', ['rows' => $rows, 'usuarios' => DB::all('SELECT id, login FROM usuarios ORDER BY login'), 'uid' => $uid]);
    }
}
