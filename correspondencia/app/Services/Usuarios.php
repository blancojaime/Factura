<?php
declare(strict_types=1);
namespace App\Services;

use App\Core\{Audit, Auth, DB};

/** Eliminación y desactivación (una o varias) de usuarios/cargos desde Administración → Usuarios. */
final class Usuarios
{
    /** ¿El usuario ya tiene trámites o actividad? (si la tiene no se borra, para no perder el historial) */
    public static function conActividad(int $uid): bool
    {
        foreach ([['hojas_ruta', 'creada_por'], ['derivaciones', 'de_usuario_id'], ['derivaciones', 'a_usuario_id'], ['documentos', 'creado_por'], ['adjuntos', 'subido_por'], ['carpetas', 'usuario_id'], ['agrupaciones', 'usuario_id']] as [$t, $c]) {
            if (DB::val("SELECT 1 FROM $t WHERE $c=? LIMIT 1", [$uid])) return true;
        }
        return false;
    }

    /**
     * Elimina los usuarios indicados que no tengan actividad. Nunca elimina al usuario que lo pide ni al último administrador activo.
     * @param list<int> $ids
     * @return array{borrados:int,conservados:list<string>,omitidos:list<string>}
     */
    public static function eliminar(array $ids): array
    {
        $ids = array_values(array_unique(array_filter(array_map('intval', $ids))));
        if (!$ids) throw new \RuntimeException('Marque al menos un usuario.');
        return DB::tx(function () use ($ids) {
            $r = ['borrados' => 0, 'conservados' => [], 'omitidos' => []];
            $yo = Auth::id();
            $admins = array_map('intval', array_column(DB::all("SELECT id FROM usuarios WHERE rol='admin' AND activo=1"), 'id'));
            foreach ($ids as $id) {
                $u = DB::one('SELECT id, login, cargo, nombre, rol FROM usuarios WHERE id=? FOR UPDATE', [$id]);
                if (!$u) continue;
                $et = '«' . ($u['cargo'] ?: $u['login']) . '» (' . $u['login'] . ')';
                if ($id === $yo) { $r['omitidos'][] = $et . ': es su propio usuario.'; continue; }
                if ($u['rol'] === 'admin' && count(array_diff($admins, [$id])) < 1) { $r['omitidos'][] = $et . ': es el último administrador.'; continue; }
                if (self::conActividad($id)) { $r['conservados'][] = $et; continue; }
                DB::exec('UPDATE usuarios SET jefe_id=NULL WHERE jefe_id=?', [$id]);
                DB::exec('DELETE FROM intentos_login WHERE login=?', [$u['login']]);
                DB::exec('DELETE FROM usuarios WHERE id=?', [$id]);
                $admins = array_diff($admins, [$id]);
                $r['borrados']++;
            }
            Audit::log('eliminar_usuarios', 'usuario', null, $r['borrados'] . ' eliminados, ' . count($r['conservados']) . ' conservados');
            return $r;
        });
    }

    /** Desactiva (no borra) a los usuarios indicados; sirve para quienes ya tienen trámites. */
    public static function desactivar(array $ids): int
    {
        $ids = array_values(array_diff(array_unique(array_filter(array_map('intval', $ids))), [Auth::id()]));
        if (!$ids) throw new \RuntimeException('Marque al menos un usuario (no puede desactivarse a sí mismo).');
        $n = 0;
        foreach ($ids as $id) {
            $u = DB::one('SELECT rol FROM usuarios WHERE id=?', [$id]);
            if ($u && $u['rol'] === 'admin' && (int)DB::val("SELECT COUNT(*) FROM usuarios WHERE rol='admin' AND activo=1 AND id<>?", [$id]) < 1) continue;
            $n += DB::exec('UPDATE usuarios SET activo=0 WHERE id=?', [$id]);
        }
        Audit::log('desactivar_usuarios', 'usuario', null, $n . ' desactivados');
        return $n;
    }
}
