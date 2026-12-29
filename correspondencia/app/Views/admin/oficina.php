<form method="post" class="form card narrow"><?= csrf_field() ?>
  <label>Nombre<input name="nombre" value="<?= e($o['nombre']) ?>" required maxlength="150"></label>
  <label>Sigla (se usa en el CITE)<input name="sigla" value="<?= e($o['sigla']) ?>" required maxlength="20"></label>
  <label>Siglas del CITE (opcional)<input name="sigla_cite" value="<?= e($o['sigla_cite'] ?? '') ?>" maxlength="20" placeholder="Ej. SMAF"><small class="muted">Son las iniciales de la Secretaría o Dirección que aparecen en el CITE de sus documentos (ejemplo: <b>SMAF</b>-INF-01/2026). Si lo deja vacío se usa la sigla de arriba. Las unidades que dependen de una Secretaría deben escribir aquí las mismas siglas de esa Secretaría.</small></label>
  <label>Depende de<select name="padre_id"><option value="0">— Ninguna —</option><?php foreach ($padres as $p): ?><option value="<?= (int)$p['id'] ?>" <?= $o['padre_id'] == $p['id'] ? 'selected' : '' ?>><?= e($p['nombre']) ?></option><?php endforeach; ?></select></label>
  <label class="radio"><input type="checkbox" name="activa" value="1" <?= $o['activa'] ? 'checked' : '' ?>> Activa</label>
  <button class="btn primary">Guardar</button> <a class="btn" href="<?= url('admin/oficinas') ?>">Cancelar</a></form>
