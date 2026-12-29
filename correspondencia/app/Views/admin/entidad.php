<form method="post" enctype="multipart/form-data" class="form card narrow"><?= csrf_field() ?>
  <p class="muted">Estos datos se imprimen en la <b>hoja de ruta</b>, la <b>etiqueta</b> y el <b>cargo de recepción</b>.</p>
  <label>Nombre oficial de la entidad<input name="nombre" value="<?= e($nombre) ?>" required maxlength="150"></label>
  <label>Entidad superior o línea adicional (opcional)<input name="superior" value="<?= e($superior) ?>" maxlength="150" placeholder="Ej. Estado Plurinacional de Bolivia"></label>
  <label>Dirección pública del sistema (para los QR de seguimiento)<input name="url_publica" value="<?= e($url_publica) ?>" maxlength="150" placeholder="https://gamlaja.com"><small class="muted">Es la dirección que escribe el público en su navegador. Si queda vacía, se usa la dirección con la que usted ingresó.</small></label>
  <fieldset class="card"><legend><b>Numeración de los CITE</b></legend>
    <label>Formato del CITE<input name="cite_formato" id="cite_formato" value="<?= e($cite_formato) ?>" maxlength="80" required><small class="muted">Escriba el formato con estas fichas: <code>{OFICINA}</code> siglas de la Secretaría/Dirección, <code>{TIPO}</code> tipo de documento (INF, CAR, MEM…), <code>{N}</code> número correlativo, <code>{AÑO}</code> gestión, <code>{ENTIDAD}</code> sigla de la entidad. El formato recomendado es <code>{OFICINA}-{TIPO}-{N}/{AÑO}</code>.</small></label>
    <label>Cantidad de dígitos del número<select name="cite_digitos" id="cite_digitos"><?php foreach ([1, 2, 3, 4, 5] as $d): ?><option value="<?= $d ?>" <?= $cite_digitos === $d ? 'selected' : '' ?>><?= $d ?> (<?= str_pad('7', $d, '0', STR_PAD_LEFT) ?>)</option><?php endforeach; ?></select></label>
    <p>Así quedará el CITE: <b id="cite_ejemplo"><?= e(App\Services\Numerador::armarCite($cite_formato, 'SMAF', 'INF', 1, (int)date('Y'), $cite_digitos)) ?></b></p>
    <p class="muted">Las siglas de cada Secretaría o Dirección se escriben en Administración → Oficinas (campo «Siglas del CITE»), y el prefijo de cada documento en Administración → Tipos de documento. Los CITE ya emitidos no cambian.</p></fieldset>
  <label>Tamaño de papel por defecto para imprimir<select name="papel"><?php foreach (papeles() as $k => [$t]): ?><option value="<?= e($k) ?>" <?= $papel === $k ? 'selected' : '' ?>><?= e($t) ?></option><?php endforeach; ?></select><small class="muted">Se aplica a hojas de ruta, cargos, sellos, documentos y reportes. En cada impresión se puede elegir otro tamaño.</small></label>
  <label>Logo (PNG o JPG, máx. 1 MB; fondo blanco o transparente)<input type="file" name="logo" accept="image/png,image/jpeg"></label>
  <?php if ($logo): ?><p>Logo actual:<br><img src="<?= e($logo) ?>" alt="Logo" style="max-height:90px;border:1px solid #d5dce6;padding:6px;background:#fff"></p>
  <label class="radio"><input type="checkbox" name="quitar_logo" value="1"> Quitar el logo actual</label><?php endif; ?>
  <button class="btn primary">Guardar</button></form>
