<?php
// Página del reverso con el QR de seguimiento. Requiere: $hoja, $pos, $tam
use App\Services\Ajustes;
$logo = Ajustes::logoUrl(); $entidad = Ajustes::entidad();
$enlace = url_publica('consulta/index', ['nur' => $hoja['nur'], 'codigo' => $hoja['codigo_consulta']]);
?>
<style>.rv-q{width:64mm;max-width:90mm}.rv-q.tam-p{width:52mm}.rv-q.tam-g{width:80mm}.rv-qr{width:100%;max-width:60mm;margin:0 auto}.rv-qr svg{display:block;width:100%;height:auto;max-width:60mm}.rv-esc img{max-height:14mm;max-width:30mm}</style>
<section class="pagina rv-hoja">
  <div class="rv-q pos-<?= e($pos) ?> tam-<?= e($tam) ?>">
    <div class="rv-esc"><?php if ($logo): ?><img src="<?= e($logo) ?>" alt="Escudo"><?php else: ?><b><?= e($entidad) ?></b><?php endif; ?></div>
    <div class="rv-tit">¿DÓNDE ESTÁ MI TRÁMITE?</div>
    <div class="rv-qr" data-qr="<?= e($enlace) ?>" data-qr-bytes="1"></div>
    <div class="rv-ins">Apunte la cámara de su celular a este código: verá <b>en qué oficina está su trámite</b>, sin ingresar datos.</div>
    <div class="rv-nur"><?= e($hoja['nur']) ?></div>
    <div class="rv-cod">Código de control: <b><?= e($hoja['codigo_consulta']) ?></b></div>
  </div>
</section>
