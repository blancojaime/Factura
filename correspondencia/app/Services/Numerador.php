<?php
declare(strict_types=1);
namespace App\Services;

use App\Core\Config;
use App\Core\DB;
use App\Services\Ajustes;

final class Numerador
{
    /** Siguiente correlativo atómico (el bloqueo de fila dura hasta el commit de la transacción). */
    public static function siguiente(string $clave): int
    {
        return (int)DB::tx(function () use ($clave) {
            DB::q('INSERT INTO correlativos (clave, ultimo) VALUES (?, 1) ON DUPLICATE KEY UPDATE ultimo = ultimo + 1', [$clave]);
            return DB::val('SELECT ultimo FROM correlativos WHERE clave=?', [$clave]);
        });
    }

    public static function nur(int $gestion): string
    {
        $n = self::siguiente('NUR:' . $gestion);
        return sprintf('%s/%d-%05d', Config::get('entidad_sigla', 'ENT'), $gestion, $n);
    }

    public const CITE_FORMATO = '{OFICINA}-{TIPO}-{N}/{AÑO}';

    /** Siglas que van en el CITE: las propias de la Secretaría/Dirección (sigla_cite) o, si no hay, la sigla de la oficina. */
    public static function siglaCite(array $oficina): string
    {
        $s = trim((string)($oficina['sigla_cite'] ?? ''));
        return $s !== '' ? $s : (string)$oficina['sigla'];
    }

    /** Arma el CITE según el formato configurado. Fichas: {OFICINA} {TIPO} {N} {AÑO} {ENTIDAD}. Ej.: SMAF-INF-01/2026 */
    public static function armarCite(string $formato, string $oficina, string $tipo, int $n, int $gestion, int $digitos = 2): string
    {
        $digitos = max(1, min(6, $digitos));
        return strtr($formato, ['{OFICINA}' => $oficina, '{TIPO}' => $tipo, '{N}' => str_pad((string)$n, $digitos, '0', STR_PAD_LEFT),
            '{AÑO}' => (string)$gestion, '{ANIO}' => (string)$gestion, '{ENTIDAD}' => (string)Config::get('entidad_sigla', 'ENT')]);
    }

    public static function formatoValido(string $f): bool
    {
        return str_contains($f, '{N}') && str_contains($f, '{AÑO}') && mb_strlen($f) <= 80 && !preg_match('/[<>"\']/', $f);
    }

    public static function cite(array $tipo, array $oficina, int $gestion): string
    {
        $sg = self::siglaCite($oficina);
        $n = self::siguiente("CITE:{$tipo['prefijo']}:{$sg}:$gestion");
        $f = Ajustes::get('cite_formato', self::CITE_FORMATO);
        return self::armarCite($f, $sg, (string)$tipo['prefijo'], $n, $gestion, (int)Ajustes::get('cite_digitos', '2'));
    }
}
