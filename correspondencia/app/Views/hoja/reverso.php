<?php $posiciones = ['sd' => 'Superior derecha', 'md' => 'Media derecha', 'id' => 'Inferior derecha', 'si' => 'Superior izquierda', 'mi' => 'Media izquierda', 'ii' => 'Inferior izquierda']; $tamanos = ['p' => 'Pequeño', 'm' => 'Mediano', 'g' => 'Grande']; ?>
<div class="noprint sello-barra">
  <form method="get" action="<?= url() ?>"><input type="hidden" name="r" value="hoja/reverso"><input type="hidden" name="id" value="<?= (int)$hoja['id'] ?>"><?php if (isset($_GET['papel'])): ?><input type="hidden" name="papel" value="<?= e(papel_actual()) ?>"><?php endif; ?>
    <div class="sb-titulo"><b>Reverso de la hoja de ruta: QR de seguimiento</b><span>Imprima esta hoja por el <u>dorso</u> de la hoja de ruta. Quien escanee el QR verá, sin usuario ni clave, dónde se encuentra el trámite.</span></div>
    <label>Posición <select name="pos" onchange="this.form.submit()"><?php foreach ($posiciones as $k => $t): ?><option value="<?= $k ?>" <?= $pos === $k ? 'selected' : '' ?>><?= e($t) ?></option><?php endforeach; ?></select></label>
    <label>Tamaño <select name="tam" onchange="this.form.submit()"><?php foreach ($tamanos as $k => $t): ?><option value="<?= $k ?>" <?= $tam === $k ? 'selected' : '' ?>><?= e($t) ?></option><?php endforeach; ?></select></label>
    <button type="button" class="btn primary" data-print>Imprimir reverso</button> <?= papel_selector() ?>
    <a class="btn" href="<?= url('hoja/imprimir', ['id' => $hoja['id']]) ?>">Volver a la hoja de ruta</a>
  </form>
  <p class="muted">Enlace que contiene el QR: <code><?= e(url_publica('consulta/index', ['nur' => $hoja['nur'], 'codigo' => $hoja['codigo_consulta']])) ?></code>. Si no es la dirección real de su sistema, corríjala en Administración → Entidad (“Dirección pública del sistema”).</p>
</div>
<?php include __DIR__ . '/_reverso_pagina.php'; ?>
