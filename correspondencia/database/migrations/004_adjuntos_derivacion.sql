-- v1.3: los archivos digitales pueden adjuntarse al derivar (se ligan a la derivación).
ALTER TABLE adjuntos ADD COLUMN derivacion_id INT UNSIGNED NULL AFTER documento_id;
ALTER TABLE adjuntos ADD KEY idx_adjuntos_derivacion (derivacion_id);
