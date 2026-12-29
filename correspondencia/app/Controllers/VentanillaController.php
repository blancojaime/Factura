<?php
declare(strict_types=1);
namespace App\Controllers;

use App\Core\{Audit, Auth, Controller, DB, Uploader};
use App\Services\Correspondencia as C;

/** Ventanilla única: registro de correspondencia externa (ciudadanos, comunidades, instituciones). */
final class VentanillaController extends Controller
{
    protected array $roles = ['index' => ['admin', 'ventanilla'], 'nueva' => ['admin', 'ventanilla'], 'cargo' => ['admin', 'ventanilla'], 'sello' => ['admin', 'ventanilla']];

    public function index(): void
    {
        $rows = DB::all("SELECT h.*, (SELECT COUNT(*) FROM derivaciones d WHERE d.hoja_id=h.id AND d.estado<>'cancelado') AS derivaciones FROM hojas_ruta h WHERE h.origen='externo' ORDER BY h.id DESC LIMIT 100");
        $this->view('ventanilla/index', ['menu' => 'ventanilla', 'titulo' => 'Correspondencia externa', 'rows' => $rows]);
    }

    public function nueva(): void
    {
        $u = Auth::user();
        if ($this->esPost()) {
            $remitente = $this->in('remitente');
            if ($remitente === '') throw new \RuntimeException('Indique el nombre del remitente.');
            if ($this->inInt('destino') === 0) throw new \RuntimeException('Seleccione el destinatario.');
            $dest = DB::one('SELECT id, nombre, cargo FROM usuarios WHERE id=? AND activo=1', [$this->inInt('destino')]);
            if (!$dest) throw new \RuntimeException('Destinatario no válido.');
            $tipoExt = (int)DB::val("SELECT id FROM tipos_documento WHERE prefijo='EXT'");
            $institucion = $this->in('institucion');
            $contenido = '<p><strong>Remitente:</strong> ' . e($remitente) . ($institucion ? ' (' . e($institucion) . ')' : '') . '</p>'
                . '<p><strong>Documento:</strong> ' . e($this->in('documento')) . ' — <strong>Fojas:</strong> ' . e($this->in('fojas')) . '</p>'
                . ($this->in('observaciones') !== '' ? '<p>' . nl2br(e($this->in('observaciones'))) . '</p>' : '');
            $enlaces = [];
            foreach (preg_split('/[\s,;]+/', $this->in('enlaces'), -1, PREG_SPLIT_NO_EMPTY) as $x) {
                if (!preg_match('#^https?://[^\s<>"\']+$#i', $x) || mb_strlen($x) > 500) throw new \RuntimeException('El enlace «' . mb_substr($x, 0, 60) . '» no es válido. Debe comenzar con http:// o https:// (copie y pegue el enlace completo del Drive).');
                $enlaces[$x] = $x;
            }
            if (count($enlaces) > 10) throw new \RuntimeException('Puede registrar hasta 10 enlaces.');
            $hojaId = DB::tx(function () use ($u, $enlaces, $dest, $tipoExt, $contenido, $remitente, $institucion) {
                [$docId, $hojaId] = C::crearDocumento($u, $tipoExt, [
                    'destinatario_nombre' => $dest['nombre'], 'destinatario_cargo' => $dest['cargo'], 'referencia' => $this->in('referencia'), 'contenido' => $contenido,
                ]);
                DB::update('hojas_ruta', $hojaId, ['origen' => 'externo', 'ext_remitente' => mb_substr($remitente, 0, 150), 'ext_institucion' => mb_substr($institucion, 0, 150), 'ext_fojas' => mb_substr($this->in('fojas'), 0, 30), 'ext_documento' => mb_substr($this->in('documento'), 0, 120), 'ext_anexos' => mb_substr($this->in('anexos'), 0, 80), 'ext_celular' => mb_substr($this->in('celular'), 0, 30)]);
                $files = $_FILES['archivos'] ?? null;
                if ($files && is_array($files['name'])) {
                    foreach ($files['name'] as $i => $nombre) {
                        if ($files['error'][$i] === UPLOAD_ERR_NO_FILE) continue;
                        [$orig, $disco, $mime, $tam] = Uploader::guardar(['name' => $nombre, 'tmp_name' => $files['tmp_name'][$i], 'size' => $files['size'][$i], 'error' => $files['error'][$i]]);
                        DB::insert('adjuntos', ['hoja_id' => $hojaId, 'documento_id' => $docId, 'nombre_original' => $orig, 'nombre_disco' => $disco, 'mime' => $mime, 'tamano' => $tam, 'subido_por' => $u['id'], 'creado_en' => ahora()]);
                    }
                }
                foreach ($enlaces as $x) DB::insert('enlaces_hoja', ['hoja_id' => $hojaId, 'url' => $x, 'titulo' => '', 'creado_por' => $u['id'], 'creado_en' => ahora()]);
                C::derivar($u, $hojaId, (int)$dest['id'], 'oficial', 'PARA SU ATENCIÓN', $this->in('proveido') ?: 'Correspondencia externa recibida en ventanilla', $this->in('urgente') === '1');
                Audit::log('ventanilla', 'hoja', $hojaId);
                return $hojaId;
            });
            flash('Correspondencia externa registrada y derivada.');
            redirect('ventanilla/cargo', ['id' => $hojaId]);
        }
        $this->view('ventanilla/nueva', ['menu' => 'ventanilla', 'titulo' => 'Registrar correspondencia externa']);
    }

    /** Cargo de recepción (para quien entrega) + etiqueta con logo, código y QR (para pegar en el documento). */
    public function cargo(): void
    {
        $h = C::hoja($this->inInt('id'));
        if ($h['origen'] !== 'externo') throw new \RuntimeException('Esta hoja no es de correspondencia externa.');
        $der = DB::one("SELECT d.*, au.nombre, au.cargo, ao.nombre AS oficina, ru.nombre AS registrador, ru.cargo AS registrador_cargo FROM derivaciones d
            JOIN usuarios au ON au.id=d.a_usuario_id JOIN oficinas ao ON ao.id=au.oficina_id JOIN usuarios ru ON ru.id=d.de_usuario_id
            WHERE d.hoja_id=? AND d.estado<>'cancelado' ORDER BY d.id LIMIT 1", [$h['id']]);
        $solo = in_array($this->in('solo'), ['cargo', 'etiqueta'], true) ? $this->in('solo') : '';
        $copias = max(1, min(12, $this->inInt('copias') ?: ($solo === 'etiqueta' ? 6 : 2)));
        $this->view('ventanilla/cargo', ['h' => $h, 'der' => $der, 'solo' => $solo, 'copias' => $copias, 'titulo' => 'Recepción ' . $h['nur']], 'layout_print');
    }

    /** Sello de recepción: escudo + QR para imprimir sobre la copia de la nota de presentación. */
    public function sello(): void
    {
        $h = C::hoja($this->inInt('id'));
        if ($h['origen'] !== 'externo') throw new \RuntimeException('Esta hoja no es de correspondencia externa.');
        $validas = ['sd' => 'Superior derecha', 'md' => 'Media derecha', 'id' => 'Inferior derecha', 'si' => 'Superior izquierda', 'mi' => 'Media izquierda', 'ii' => 'Inferior izquierda'];
        $pos = array_values(array_intersect(array_keys($validas), (array)($_GET['pos'] ?? [])));
        if (!$pos && !isset($_GET['f'])) $pos = ['sd'];
        $tam = in_array($this->in('tam'), ['p', 'm', 'g'], true) ? $this->in('tam') : 'm';
        $dx = max(-30, min(30, (int)$this->in('dx', '0'))); $dy = max(-30, min(30, (int)$this->in('dy', '0')));
        if (!isset($_GET['f'])) Audit::log('sello_qr', 'hoja', (int)$h['id'], implode(',', $pos));
        $this->view('ventanilla/sello', ['h' => $h, 'pos' => $pos, 'validas' => $validas, 'tam' => $tam, 'dx' => $dx, 'dy' => $dy, 'titulo' => 'Sello QR ' . $h['nur']], 'layout_print');
    }
}
