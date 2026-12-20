# Supabase · Fase 2

0. Orden: 01 → 03.
1. `01_esquema_y_seguridad.sql` → **ejecutar en Supabase (SQL Editor)**. Crea tablas, triggers, RLS y bucket `fotos`.
2. `02_pruebas_seguridad.sql` → solo para un Postgres de prueba (NO ejecutar en producción).

## Tablas extra (además de las pedidas)
`ajustes_stock` + `03_complementos.sql` (ingreso de mercadería idempotente, clave del dueño verificable sin internet).
`stock` (existencias por puesto), `traspaso_items`, `productos_costos` y `detalle_ventas_costos`
(costos, solo dueño), `solicitudes_anulacion`, `negocio_secretos` (clave del dueño, inaccesible por API).

## Decisiones de seguridad
- RLS filtra filas, no columnas: por eso el **costo** vive en tablas aparte que el vendedor no puede leer.
- Nadie puede borrar ventas; se anulan con `fs_resolver_anulacion` (devuelve el stock).
- Venta bajo el precio mínimo: el servidor **no la rechaza** (bloquearía la cola offline) sino que la marca
  `bajo_minimo` y la registra en auditoría para el dueño.
- Stock solo cambia por triggers (ventas, traspasos, anulaciones).

## Permisos de tablas
`04_permisos_tablas.sql`: Supabase nuevo no da permisos de tabla al rol `authenticated` automáticamente (error `permission denied for table ...`). Ejecutar después de 01 y 03. Es idempotente.
