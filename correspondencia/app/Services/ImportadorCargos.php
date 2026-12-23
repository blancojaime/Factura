<?php
declare(strict_types=1);
namespace App\Services;

use App\Core\{Audit, DB};

/** Importa oficinas (unidades organizacionales) y un usuario por cargo desde un Excel (.xlsx) o CSV. */
final class ImportadorCargos
{
    private const STOP = ['DE', 'DEL', 'LA', 'LAS', 'LOS', 'EL', 'Y', 'E'];
    private const ALFABETO = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';

    // ---------- Lectura ----------

    /** @return list<list<string>> filas crudas */
    public static function leer(string $ruta, string $nombre): array
    {
        $ext = strtolower(pathinfo($nombre, PATHINFO_EXTENSION));
        if ($ext === 'xlsx') return self::leerXlsx($ruta);
        if (in_array($ext, ['csv', 'txt'], true)) return self::leerCsv($ruta);
        throw new \RuntimeException('Formato no admitido. Suba un archivo Excel (.xlsx) o CSV.');
    }

    private static function leerXlsx(string $ruta): array
    {
        if (!class_exists(\ZipArchive::class)) throw new \RuntimeException('Este servidor no tiene la extensión ZIP de PHP. Guarde el Excel como CSV y súbalo.');
        $zip = new \ZipArchive();
        if ($zip->open($ruta) !== true) throw new \RuntimeException('No se pudo abrir el Excel; ¿está dañado?');
        $textos = [];
        if (($x = $zip->getFromName('xl/sharedStrings.xml')) !== false) {
            $d = new \DOMDocument(); $d->loadXML($x);
            foreach ($d->getElementsByTagName('si') as $si) {
                $t = '';
                foreach ($si->getElementsByTagName('t') as $n) $t .= $n->textContent;
                $textos[] = $t;
            }
        }
        $hoja = $zip->getFromName('xl/worksheets/sheet1.xml');
        $zip->close();
        if ($hoja === false) throw new \RuntimeException('No se encontró la primera hoja del Excel.');
        $d = new \DOMDocument(); $d->loadXML($hoja);
        $filas = [];
        foreach ($d->getElementsByTagName('row') as $row) {
            $fila = [];
            foreach ($row->getElementsByTagName('c') as $c) {
                $col = self::columna($c->getAttribute('r'));
                $t = $c->getAttribute('t');
                $v = $c->getElementsByTagName('v')->item(0);
                if ($t === 'inlineStr') { $val = $c->textContent; }
                elseif ($v === null) { $val = ''; }
                else { $val = $t === 's' ? ($textos[(int)$v->textContent] ?? '') : $v->textContent; }
                $fila[$col] = trim($val);
            }
            if ($fila) { $max = max(array_keys($fila)); $f = []; for ($i = 0; $i <= $max; $i++) $f[] = $fila[$i] ?? ''; $filas[] = $f; }
        }
        return $filas;
    }

    private static function columna(string $ref): int
    {
        preg_match('/^[A-Z]+/', $ref, $m);
        $n = 0;
        foreach (str_split($m[0] ?? 'A') as $ch) $n = $n * 26 + (ord($ch) - 64);
        return $n - 1;
    }

    private static function leerCsv(string $ruta): array
    {
        $txt = (string)file_get_contents($ruta);
        if (str_starts_with($txt, "\xEF\xBB\xBF")) $txt = substr($txt, 3);
        if (!mb_check_encoding($txt, 'UTF-8')) $txt = mb_convert_encoding($txt, 'UTF-8', 'Windows-1252');
        $sep = substr_count($txt, ';') > substr_count($txt, ',') ? ';' : ',';
        $filas = [];
        $h = fopen('php://memory', 'r+'); fwrite($h, $txt); rewind($h);
        while (($r = fgetcsv($h, 0, $sep)) !== false) $filas[] = array_map('trim', $r);
        fclose($h);
        return $filas;
    }

    // ---------- Normalización ----------

    public static function limpiar(string $s): string
    {
        return mb_strtoupper(trim(preg_replace('/\s+/u', ' ', $s)), 'UTF-8');
    }

    public static function norm(string $s): string
    {
        $s = strtr(self::limpiar($s), ['Á' => 'A', 'É' => 'E', 'Í' => 'I', 'Ó' => 'O', 'Ú' => 'U', 'Ü' => 'U', 'Ñ' => 'N']);
        return trim(preg_replace('/[^A-Z0-9 ]+/', ' ', $s));
    }

    private static function palabras(string $s): array { return array_values(array_filter(explode(' ', preg_replace('/\s+/', ' ', self::norm($s))))); }

    private static function truncada(string $u): bool
    {
        $p = self::palabras($u);
        return $p && in_array(end($p), self::STOP, true);
    }

    private static function prefijoComun(array $a, array $b): int
    {
        $n = 0;
        while ($n < min(count($a), count($b)) && $a[$n] === $b[$n]) $n++;
        return $n;
    }

    // ---------- Planificación (vista previa, sin escribir) ----------

    /** @return array{filas:list<array>,oficinas:list<array>,usuarios:list<array>,avisos:list<string>} */
    public static function planificar(array $crudas): array
    {
        $avisos = [];
        // Cabecera
        $iItem = $iUni = $iCar = $iNom = null; $inicio = 0;
        foreach ($crudas as $n => $f) {
            $iItem = $iUni = $iCar = $iNom = null;
            foreach ($f as $i => $c) {
                $c = self::norm((string)$c);
                if ($c === 'ITEM') $iItem = $i;
                if (str_starts_with($c, 'UNIDAD')) $iUni = $i;
                if (str_starts_with($c, 'PUESTO') || $c === 'CARGO') $iCar = $i;
                if (str_starts_with($c, 'NOMBRE')) $iNom = $i;   // «NOMBRE», «NOMBRE COMPLETO» (también si está mal escrito)
            }
            if ($iCar !== null && ($iUni !== null || $iNom !== null)) { $inicio = $n + 1; break; }
        }
        if ($iCar === null || ($iUni === null && $iNom === null)) throw new \RuntimeException('No se reconocieron las columnas. El Excel debe tener: Ítem, UNIDAD ORGANIZACIONAL, CARGO (o Puesto Organizacional) y, si desea, NOMBRE COMPLETO; o solo CARGO y NOMBRE COMPLETO para asignar nombres. Vea la estructura en esta pantalla.');
        if ($iUni === null) return self::planificarNombres($crudas, $inicio, $iCar, $iNom);
        $filas = [];
        foreach (array_slice($crudas, $inicio) as $f) {
            $u = self::limpiar((string)($f[$iUni] ?? '')); $c = self::limpiar((string)($f[$iCar] ?? ''));
            if ($u === '' || $c === '') continue;
            $item = $iItem !== null ? preg_replace('/\D/', '', (string)($f[$iItem] ?? '')) : '';
            $filas[] = ['item' => $item, 'unidad' => $u, 'cargo' => $c, 'nombre' => $iNom !== null ? self::nombrePropio((string)($f[$iNom] ?? '')) : ''];
        }
        if (!$filas) throw new \RuntimeException('El archivo no tiene filas con unidad y cargo.');

        // Unidades: unir nombres truncados
        $unidades = array_values(array_unique(array_column($filas, 'unidad')));
        $mapa = [];
        foreach ($unidades as $u) {
            $mapa[$u] = $u;
            if (!self::truncada($u)) continue;
            foreach ($unidades as $v) {
                if ($v !== $u && !self::truncada($v) && self::prefijoComun(self::palabras($u), self::palabras($v)) >= 4) {
                    $mapa[$u] = $v; $avisos[] = "La unidad «{$u}» parece estar cortada; se unió a «{$v}».";
                    continue 2;
                }
            }
            foreach ($filas as $f) {   // completar usando el cargo del Secretario
                if ($f['unidad'] === $u && preg_match('/^SECRETARIO MUNICIPAL (.+)$/u', $f['cargo'], $m)) {
                    $cand = 'SECRETARÍA MUNICIPAL ' . $m[1];
                    if (str_starts_with(self::norm($cand), self::norm($u))) { $mapa[$u] = $cand; $avisos[] = "El nombre «{$u}» estaba cortado; se completó como «{$cand}» (puede editarlo luego)."; }
                    break;
                }
            }
        }
        foreach ($filas as &$f) $f['unidad'] = $mapa[$f['unidad']];
        unset($f);

        // Oficinas
        $existentes = [];
        foreach (DB::all('SELECT id, nombre, sigla FROM oficinas') as $o) $existentes[self::norm($o['nombre'])] = $o;
        $siglas = array_column(DB::all('SELECT sigla FROM oficinas'), 'sigla');
        $oficinas = [];
        foreach (array_values(array_unique(array_column($filas, 'unidad'))) as $u) {
            if (isset($existentes[self::norm($u)])) { $oficinas[] = ['nombre' => $u, 'sigla' => $existentes[self::norm($u)]['sigla'], 'existe' => true]; continue; }
            $s = self::sigla($u); $base = $s; $k = 2;
            while (in_array($s, $siglas, true)) $s = $base . $k++;
            $siglas[] = $s;
            $oficinas[] = ['nombre' => $u, 'sigla' => $s, 'existe' => false];
        }

        // Usuarios
        $jefes = []; $alcalde = null;
        foreach ($filas as $f) {
            $login = $f['item'] !== '' ? 'u' . $f['item'] : null;
            if (!$login) throw new \RuntimeException('Hay filas sin número de Ítem; se necesita para crear el usuario.');
            if (preg_match('/^ALCALDE\b/u', $f['cargo'])) $alcalde = $login;
            if (preg_match('/^SECRETARIO MUNICIPAL\b/u', $f['cargo'])) $jefes[$f['unidad']] = $login;
            if (preg_match('/^ALCALDE\b/u', $f['cargo'])) $jefes[$f['unidad']] = $login;
        }
        $usuarios = []; $vistos = [];
        foreach ($filas as $f) {
            $login = 'u' . $f['item'];
            if (isset($vistos[$login])) { $avisos[] = "El Ítem {$f['item']} está repetido; se omitió «{$f['cargo']}»."; continue; }
            $vistos[$login] = true;
            $esAlc = (bool)preg_match('/^ALCALDE\b/u', $f['cargo']);
            $esSec = (bool)preg_match('/^SECRETARIO MUNICIPAL\b/u', $f['cargo']);
            $rol = ($esAlc || $esSec) ? 'jefe' : (preg_match('/^RESPONSABLE DE ARCHIVO\b/u', $f['cargo']) ? 'ventanilla' : 'usuario');
            $jefe = $esAlc ? null : ($esSec ? $alcalde : ($jefes[$f['unidad']] ?? $alcalde));
            if ($jefe === $login) $jefe = null;
            $usuarios[] = ['item' => $f['item'], 'login' => $login, 'unidad' => $f['unidad'], 'cargo' => $f['cargo'], 'nombre' => $f['nombre'] ?? '', 'rol' => $rol, 'jefe' => $jefe,
                'existe' => (bool)DB::val('SELECT 1 FROM usuarios WHERE login=?', [$login])];
        }
        if (!$alcalde) $avisos[] = 'No se encontró un cargo "ALCALDE…": los usuarios no tendrán jefe superior asignado.';
        return ['oficinas' => $oficinas, 'usuarios' => $usuarios, 'avisos' => $avisos];
    }

    /** «PEREZ LOPEZ JUAN» → «Perez Lopez Juan» (se respeta el orden del Excel). */
    public static function nombrePropio(string $s): string
    {
        $s = trim(preg_replace('/\s+/u', ' ', $s));
        return $s === '' ? '' : mb_convert_case(mb_strtolower($s, 'UTF-8'), MB_CASE_TITLE, 'UTF-8');
    }

    public static function mosca(string $nombre): string
    {
        return mb_strtoupper(implode('', array_map(fn($w) => mb_substr($w, 0, 1), array_slice(preg_split('/\s+/u', trim($nombre)), 0, 3))), 'UTF-8');
    }

    /** Excel de solo CARGO + NOMBRE: asigna nombres a los cargos que ya existen en el sistema. */
    private static function planificarNombres(array $crudas, int $inicio, int $iCar, int $iNom): array
    {
        $porCargo = [];
        foreach (DB::all('SELECT id, login, cargo, nombre FROM usuarios') as $u) $porCargo[self::norm($u['cargo'])][] = $u;
        $filas = []; $avisos = []; $vistos = [];
        foreach (array_slice($crudas, $inicio) as $f) {
            $c = self::limpiar((string)($f[$iCar] ?? '')); $n = self::nombrePropio((string)($f[$iNom] ?? ''));
            if ($c === '' && $n === '') continue;
            if ($c === '' || $n === '') { $avisos[] = 'Fila incompleta (falta cargo o nombre): «' . $c . '» «' . $n . '»; se omitió.'; continue; }
            if (isset($vistos[self::norm($c)])) { $avisos[] = "El cargo «{$c}» está repetido en el Excel; se usó la primera fila."; continue; }
            $vistos[self::norm($c)] = true;
            $cand = $porCargo[self::norm($c)] ?? [];
            $estado = !$cand ? 'sin_usuario' : (count($cand) > 1 ? 'ambiguo' : ($cand[0]['nombre'] === $n ? 'igual' : 'asignar'));
            $filas[] = ['cargo' => $c, 'nombre' => $n, 'usuario_id' => count($cand) === 1 ? (int)$cand[0]['id'] : 0, 'login' => count($cand) === 1 ? $cand[0]['login'] : '', 'actual' => count($cand) === 1 ? $cand[0]['nombre'] : '', 'estado' => $estado];
        }
        if (!$filas) throw new \RuntimeException('El archivo no tiene filas con cargo y nombre.');
        return ['modo' => 'nombres', 'asignaciones' => $filas, 'oficinas' => [], 'usuarios' => [], 'avisos' => $avisos];
    }

    /** @return int cantidad de nombres asignados */
    public static function aplicarNombres(array $plan): int
    {
        return (int)DB::tx(function () use ($plan) {
            $n = 0;
            foreach ($plan['asignaciones'] as $a) {
                if ($a['estado'] !== 'asignar') continue;
                $n += DB::exec('UPDATE usuarios SET nombre=?, mosca=? WHERE id=?', [mb_substr($a['nombre'], 0, 120), self::mosca($a['nombre']), $a['usuario_id']]);
            }
            Audit::log('asignar_nombres_excel', 'usuario', null, "$n nombres desde Excel");
            return $n;
        });
    }

    /** Plantilla .xlsx con la estructura que debe tener el Excel a importar. */
    public static function plantillaXlsx(): string
    {
        $filas = [['Ítem', 'UNIDAD ORGANIZACIONAL', 'CARGO', 'NOMBRE COMPLETO'],
            ['101', 'DESPACHO ALCALDE MUNICIPAL', 'ALCALDE (SA) MUNICIPAL', 'APELLIDO PATERNO APELLIDO MATERNO NOMBRES'],
            ['102', 'SECRETARÍA MUNICIPAL ADMINISTRATIVA FINANCIERA', 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO', 'APELLIDO PATERNO APELLIDO MATERNO NOMBRES'],
            ['103', 'SECRETARÍA MUNICIPAL ADMINISTRATIVA FINANCIERA', 'RESPONSABLE DE ARCHIVO', 'APELLIDO PATERNO APELLIDO MATERNO NOMBRES']];
        $col = ['A', 'B', 'C', 'D']; $strings = []; $x = '';
        foreach ($filas as $r => $fila) {
            $x .= '<row r="' . ($r + 1) . '">';
            foreach ($fila as $i => $v) { $strings[] = $v; $x .= '<c r="' . $col[$i] . ($r + 1) . '" t="s"><v>' . (count($strings) - 1) . '</v></c>'; }
            $x .= '</row>';
        }
        $ss = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="' . count($strings) . '" uniqueCount="' . count($strings) . '">' . implode('', array_map(fn($s) => '<si><t>' . htmlspecialchars($s, ENT_XML1) . '</t></si>', $strings)) . '</sst>';
        $tmp = tempnam(sys_get_temp_dir(), 'plt'); $z = new \ZipArchive(); $z->open($tmp, \ZipArchive::OVERWRITE);
        $z->addFromString('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>');
        $z->addFromString('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>');
        $z->addFromString('xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Hoja1" sheetId="1" r:id="rId1"/></sheets></workbook>');
        $z->addFromString('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/></Relationships>');
        $z->addFromString('xl/worksheets/sheet1.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cols><col min="1" max="1" width="8" customWidth="1"/><col min="2" max="3" width="48" customWidth="1"/><col min="4" max="4" width="44" customWidth="1"/></cols><sheetData>' . $x . '</sheetData></worksheet>');
        $z->addFromString('xl/sharedStrings.xml', $ss);
        $z->close(); $b = (string)file_get_contents($tmp); @unlink($tmp);
        return $b;
    }

    public static function sigla(string $unidad): string
    {
        $p = array_values(array_filter(self::palabras($unidad), fn($w) => !in_array($w, self::STOP, true)));
        $s = '';
        foreach ($p as $w) $s .= $w[0];
        return substr($s ?: 'OF', 0, 12);
    }

    // ---------- Aplicación ----------

    /** Crea oficinas y usuarios nuevos. Devuelve las credenciales temporales de los usuarios creados. */
    public static function aplicar(array $plan, string $archivo = ''): array
    {
        return DB::tx(function () use ($plan, $archivo) {
            $lote = DB::insert('importaciones', ['fecha' => ahora(), 'usuario_id' => \App\Core\Auth::id() ?: null, 'archivo' => mb_substr($archivo, 0, 200), 'estado' => 'aplicada']);
            $ids = [];
            foreach ($plan['oficinas'] as $o) {
                $ids[$o['nombre']] = $o['existe']
                    ? (int)DB::val('SELECT id FROM oficinas WHERE sigla=?', [$o['sigla']])
                    : DB::insert('oficinas', ['nombre' => mb_substr($o['nombre'], 0, 150), 'sigla' => $o['sigla'], 'activa' => 1, 'importacion_id' => $lote]);
            }
            $cred = [];
            foreach ($plan['usuarios'] as $u) {
                if (DB::val('SELECT 1 FROM usuarios WHERE login=?', [$u['login']])) {
                    // Ya existe: si el Excel trae el nombre y el usuario sigue «Por asignar», se le asigna.
                    if (($u['nombre'] ?? '') !== '') DB::exec("UPDATE usuarios SET nombre=?, mosca=? WHERE login=? AND nombre='Por asignar'", [mb_substr($u['nombre'], 0, 120), self::mosca($u['nombre']), $u['login']]);
                    continue;
                }
                $clave = self::claveTemporal();
                DB::insert('usuarios', [
                    'login' => $u['login'], 'nombre' => ($u['nombre'] ?? '') !== '' ? mb_substr($u['nombre'], 0, 120) : 'Por asignar', 'cargo' => mb_substr($u['cargo'], 0, 150), 'mosca' => ($u['nombre'] ?? '') !== '' ? self::mosca($u['nombre']) : '', 'oficina_id' => $ids[$u['unidad']],
                    'rol' => $u['rol'], 'password_hash' => password_hash($clave, PASSWORD_DEFAULT), 'cambiar_clave' => 1, 'importacion_id' => $lote,
                ]);
                $cred[] = ['oficina' => $u['unidad'], 'cargo' => $u['cargo'], 'login' => $u['login'], 'clave' => $clave];
            }
            foreach ($plan['usuarios'] as $u) {
                if ($u['jefe']) DB::exec('UPDATE usuarios SET jefe_id=(SELECT x.id FROM (SELECT id FROM usuarios WHERE login=?) x) WHERE login=? AND jefe_id IS NULL', [$u['jefe'], $u['login']]);
            }
            DB::exec('UPDATE importaciones SET n_oficinas=?, n_usuarios=? WHERE id=?', [(int)DB::val('SELECT COUNT(*) FROM oficinas WHERE importacion_id=?', [$lote]), count($cred), $lote]);
            Audit::log('importar_cargos', 'importacion', (int)$lote, count($cred) . ' usuarios creados');
            return $cred;
        });
    }

    /**
     * Deshace una importación: borra los usuarios y oficinas que creó, salvo los que ya tienen trámites o actividad (esos se conservan).
     * @return array{usuarios_borrados:int,usuarios_conservados:int,oficinas_borradas:int,oficinas_conservadas:int,detalle:list<string>}
     */
    public static function eliminar(int $loteId): array
    {
        return DB::tx(function () use ($loteId) {
            $lote = DB::one('SELECT * FROM importaciones WHERE id=? FOR UPDATE', [$loteId]);
            if (!$lote) throw new \RuntimeException('No se encontró esa importación.');
            if ($lote['estado'] === 'eliminada') throw new \RuntimeException('Esa importación ya fue eliminada.');
            $r = ['usuarios_borrados' => 0, 'usuarios_conservados' => 0, 'oficinas_borradas' => 0, 'oficinas_conservadas' => 0, 'detalle' => []];
            $adminId = \App\Core\Auth::id();
            foreach (DB::all('SELECT id, login, cargo FROM usuarios WHERE importacion_id=?', [$loteId]) as $u) {
                if ((int)$u['id'] === $adminId || Usuarios::conActividad((int)$u['id'])) {
                    DB::exec('UPDATE usuarios SET importacion_id=NULL WHERE id=?', [$u['id']]);
                    $r['usuarios_conservados']++; $r['detalle'][] = 'Se conserva «' . $u['cargo'] . '» (' . $u['login'] . '): ya tiene trámites o actividad.';
                    continue;
                }
                DB::exec('UPDATE usuarios SET jefe_id=NULL WHERE jefe_id=?', [$u['id']]);
                DB::exec('DELETE FROM intentos_login WHERE login=?', [$u['login']]);
                DB::exec('DELETE FROM usuarios WHERE id=?', [$u['id']]);
                $r['usuarios_borrados']++;
            }
            foreach (DB::all('SELECT id, nombre FROM oficinas WHERE importacion_id=?', [$loteId]) as $o) {
                $ocupada = DB::val('SELECT 1 FROM usuarios WHERE oficina_id=? LIMIT 1', [$o['id']]) || DB::val('SELECT 1 FROM documentos WHERE oficina_id=? LIMIT 1', [$o['id']])
                    || DB::val('SELECT 1 FROM oficinas WHERE padre_id=? LIMIT 1', [$o['id']]);
                if ($ocupada) {
                    DB::exec('UPDATE oficinas SET importacion_id=NULL WHERE id=?', [$o['id']]);
                    $r['oficinas_conservadas']++; $r['detalle'][] = 'Se conserva la oficina «' . $o['nombre'] . '»: todavía tiene usuarios o documentos.';
                    continue;
                }
                DB::exec('DELETE FROM tipos_documento_oficina WHERE oficina_id=?', [$o['id']]);
                DB::exec('DELETE FROM oficinas WHERE id=?', [$o['id']]);
                $r['oficinas_borradas']++;
            }
            DB::exec("UPDATE importaciones SET estado='eliminada', eliminada_en=? WHERE id=?", [ahora(), $loteId]);
            Audit::log('importar_eliminar', 'importacion', $loteId, $r['usuarios_borrados'] . ' usuarios y ' . $r['oficinas_borradas'] . ' oficinas eliminados');
            return $r;
        });
    }

    public static function claveTemporal(): string
    {
        $c = '';
        for ($i = 0; $i < 8; $i++) $c .= self::ALFABETO[random_int(0, strlen(self::ALFABETO) - 1)];
        return $c;
    }
}
