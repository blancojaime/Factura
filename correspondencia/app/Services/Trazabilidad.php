<?php
declare(strict_types=1);
namespace App\Services;

use App\Core\DB;

/** Recorrido de un trámite: derivaciones, días en cada puesto, dónde se encuentra ahora y conclusión. */
final class Trazabilidad
{
    /**
     * @param bool $interna true = seguimiento para funcionarios (con nombres y proveído); false = consulta pública (solo oficina y cargo).
     */
    public static function de(array $h, bool $interna = false): array
    {
        $origen = DB::one('SELECT o.nombre AS oficina, u.cargo, u.nombre FROM usuarios u JOIN oficinas o ON o.id=u.oficina_id WHERE u.id=?', [$h['creada_por']]);
        $ders = DB::all("SELECT d.id, d.padre_id, d.tipo, d.estado, d.accion, d.urgente, d.proveido, d.adjunto_txt, d.fecha_envio, d.fecha_recepcion,
                ro.nombre AS de_oficina, ru.cargo AS de_cargo, ru.nombre AS de_nombre, ao.nombre AS a_oficina, au.cargo AS a_cargo, au.nombre AS a_nombre, ar.fecha AS fecha_archivo
            FROM derivaciones d JOIN usuarios ru ON ru.id=d.de_usuario_id JOIN oficinas ro ON ro.id=ru.oficina_id
            JOIN usuarios au ON au.id=d.a_usuario_id JOIN oficinas ao ON ao.id=au.oficina_id
            LEFT JOIN archivados ar ON ar.derivacion_id=d.id
            WHERE d.hoja_id=? AND d.estado<>'cancelado' ORDER BY d.id", [$h['id']]);
        if (!$interna && $origen) unset($origen['nombre']);
        $hijos = [];
        foreach ($ders as $d) if ($d['padre_id']) $hijos[$d['padre_id']][] = $d['fecha_envio'];
        $actual = []; $archivado = null;
        foreach ($ders as &$d) {
            $inicio = $d['fecha_recepcion'] ?: $d['fecha_envio'];
            $fin = null;
            if ($d['estado'] === 'derivado' && !empty($hijos[$d['id']])) $fin = min($hijos[$d['id']]);
            elseif ($d['estado'] === 'archivado') { $fin = $d['fecha_archivo']; if ($d['tipo'] === 'oficial') $archivado = $d; }
            $d['dias'] = max(0, (int)floor((($fin ? strtotime($fin) : time()) - strtotime($inicio)) / 86400));
            $d['vigente'] = in_array($d['estado'], ['no_recibido', 'pendiente'], true);
            if (!$interna) { unset($d['proveido'], $d['de_nombre'], $d['a_nombre'], $d['adjunto_txt']); }
            if ($d['vigente']) $actual[] = $d;
        }
        unset($d);
        $oficiales = array_values(array_filter($actual, fn($d) => $d['tipo'] === 'oficial'));
        $estado = $actual ? 'En trámite' : ($archivado ? 'Concluido / archivado' : ($ders ? 'En trámite' : 'Registrado, pendiente de derivación'));
        $totalDias = (int)floor((time() - strtotime($h['creado_en'])) / 86400);

        // Conclusión: ¿en qué unidad o cargo se encuentra el trámite?
        $donde = fn(array $x, string $p) => $x[$p . '_oficina'] . ' — ' . $x[$p . '_cargo'] . ($interna && !empty($x[$p . '_nombre']) ? ' (' . $x[$p . '_nombre'] . ')' : '');
        if ($actual) {
            $x = $oficiales[0] ?? $actual[0];
            $desde = $x['estado'] === 'pendiente' ? 'desde que lo recibió el ' . fecha_corta($x['fecha_recepcion']) : 'enviado el ' . fecha_corta($x['fecha_envio']) . ', aún sin recibir';
            $copias = array_values(array_filter($actual, fn($d) => $d['tipo'] === 'copia' && $d['id'] !== $x['id']));
            $texto = 'El trámite ' . $h['nur'] . ' se encuentra en: ' . $donde($x, 'a') . ' — ' . $desde . ' (' . $x['dias'] . ' día(s) en este puesto).';
            if ($x['tipo'] === 'copia') $texto = 'El trámite ' . $h['nur'] . ' tiene una copia informativa en: ' . $donde($x, 'a') . ' (' . $x['dias'] . ' día(s)).';
            if ($copias) $texto .= ' Con copia informativa a: ' . implode('; ', array_map(fn($c) => $donde($c, 'a'), $copias)) . '.';
            $ubic = ['oficina' => $x['a_oficina'], 'cargo' => $x['a_cargo'], 'nombre' => $x['a_nombre'] ?? '', 'dias' => $x['dias']];
        } elseif ($archivado) {
            $texto = 'El trámite ' . $h['nur'] . ' está CONCLUIDO y ARCHIVADO en: ' . $donde($archivado, 'a') . '.';
            $ubic = ['oficina' => $archivado['a_oficina'], 'cargo' => $archivado['a_cargo'], 'nombre' => $archivado['a_nombre'] ?? '', 'dias' => $archivado['dias']];
        } else {
            $texto = 'El trámite ' . $h['nur'] . ' fue registrado en ' . ($origen['oficina'] ?? '') . ' — ' . ($origen['cargo'] ?? '') . ($interna && !empty($origen['nombre']) ? ' (' . $origen['nombre'] . ')' : '') . ' y todavía no fue derivado.';
            $ubic = ['oficina' => $origen['oficina'] ?? '', 'cargo' => $origen['cargo'] ?? '', 'nombre' => $interna ? ($origen['nombre'] ?? '') : '', 'dias' => $totalDias];
        }
        return ['h' => $h, 'origen' => $origen, 'ders' => $ders, 'actual' => $actual, 'estado' => $estado, 'total_dias' => $totalDias, 'conclusion' => $texto, 'ubicacion' => $ubic, 'interna' => $interna];
    }
}
