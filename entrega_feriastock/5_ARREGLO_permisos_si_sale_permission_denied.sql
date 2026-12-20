-- =====================================================================
-- FeriaStock · Permisos de tablas para usuarios con sesión (rol "authenticated")
-- Supabase ya no da estos permisos automáticamente. Sin ellos aparece:
--     "permission denied for table usuarios"
-- La seguridad real sigue siendo RLS (políticas por fila): este script solo abre la puerta
-- de la tabla; las políticas deciden QUÉ filas ve/escribe cada persona.
-- Es seguro ejecutarlo más de una vez.
-- =====================================================================
grant usage on schema public to authenticated;
grant select, insert, update, delete on all tables in schema public to authenticated;

-- Tablas que solo escriben los triggers/funciones internas: la app solo puede leerlas
revoke insert, update, delete on public.auditoria, public.ajustes_stock, public.detalle_ventas_costos from authenticated;
-- La clave del dueño nunca es accesible desde la app (solo por funciones)
revoke all on public.negocio_secretos from authenticated, anon;
-- El público sin sesión no accede a nada
revoke all on all tables in schema public from anon;
