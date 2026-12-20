-- =====================================================================
-- FeriaStock · COMPLETAR INSTALACIÓN (para quien ya ejecutó solo la primera parte)
-- Pegar COMPLETO en Supabase > SQL Editor (en modo 'Database') > Run. UNA sola vez.
-- Incluye: complementos (ajustes de stock, clave del dueño, fotos JPEG) + permisos de tablas.
-- =====================================================================

-- =====================================================================
-- FeriaStock · Complementos (ejecutar DESPUÉS de 01_esquema_y_seguridad.sql)
-- =====================================================================

-- 1. Ajustes de stock (ingreso de mercadería / correcciones). Idempotente: el mismo id no se aplica dos veces.
create table public.ajustes_stock (
  id          uuid primary key,
  negocio_id  uuid not null references public.negocios(id) on delete cascade,
  almacen_id  uuid not null references public.almacenes(id),
  variante_id uuid not null references public.variantes(id),
  delta       numeric(12,2) not null,
  motivo      text,
  creado_por  uuid references public.usuarios(id),
  creado_en   timestamptz not null default now()
);
alter table public.ajustes_stock enable row level security;
create policy ajs_dueno on public.ajustes_stock for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));

create function public.fs_ajustar_stock(p_id uuid, p_almacen uuid, p_variante uuid, p_delta numeric, p_motivo text default null)
returns void language plpgsql security definer set search_path = '' as $$
declare v_neg uuid := public.fs_negocio_id(); v_ok uuid;
begin
  if not public.fs_es_dueno() then raise exception 'Solo el dueño puede ajustar existencias'; end if;
  if not exists (select 1 from public.almacenes where id = p_almacen and negocio_id = v_neg)
     or not exists (select 1 from public.variantes where id = p_variante and negocio_id = v_neg) then
    raise exception 'Almacén o variante no pertenecen a tu negocio';
  end if;
  insert into public.ajustes_stock (id, negocio_id, almacen_id, variante_id, delta, motivo, creado_por)
  values (p_id, v_neg, p_almacen, p_variante, p_delta, p_motivo, auth.uid())
  on conflict (id) do nothing returning id into v_ok;
  if v_ok is not null then
    perform public.fs_mover_stock(v_neg, p_almacen, p_variante, p_delta);
  end if;
end $$;

-- 2. Clave del dueño verificable SIN internet (PBKDF2 calculado en el celular del dueño)
alter table public.negocio_secretos
  add column pin_salt text, add column pin_pbkdf2 text, add column pin_iter int;

create function public.fs_guardar_verificador(p_salt text, p_hash text, p_iter int) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.fs_es_dueno() then raise exception 'Solo el dueño puede cambiar la clave'; end if;
  update public.negocio_secretos
     set pin_salt = p_salt, pin_pbkdf2 = p_hash, pin_iter = p_iter
   where negocio_id = public.fs_negocio_id();
end $$;

create function public.fs_obtener_verificador() returns table (salt text, hash text, iter int)
language sql stable security definer set search_path = '' as $$
  select pin_salt, pin_pbkdf2, pin_iter from public.negocio_secretos
   where negocio_id = public.fs_negocio_id() and pin_pbkdf2 is not null
$$;

-- 3. Fotos: WebP, con JPEG de respaldo (algunos iPhone no pueden generar WebP)
update storage.buckets set allowed_mime_types = array['image/webp','image/jpeg'] where id = 'fotos';

revoke execute on all functions in schema public from public, anon;
grant execute on function
  public.fs_ajustar_stock(uuid,uuid,uuid,numeric,text),
  public.fs_guardar_verificador(text,text,int),
  public.fs_obtener_verificador()
to authenticated;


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
