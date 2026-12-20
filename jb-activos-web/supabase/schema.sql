-- ════════════════════════════════════════════════════════════════════════════
-- JB-Activos Web · Esquema de la base de datos en línea (Supabase / PostgreSQL)
-- Ejecutar UNA SOLA VEZ en: Supabase → SQL Editor → New query → pegar todo → Run.
-- Es seguro volver a ejecutarlo (usa IF NOT EXISTS / OR REPLACE).
-- ════════════════════════════════════════════════════════════════════════════

-- ── Perfiles de usuario (el login real lo gestiona Supabase Auth) ───────────
create table if not exists public.perfiles (
  id uuid primary key references auth.users(id) on delete cascade,
  usuario text unique not null,
  nombre text,
  rol text not null default 'PENDIENTE' check (rol in ('ADMIN','INVENTARIADOR','ALMACEN','PENDIENTE')),
  activo boolean not null default true,
  creado timestamptz default now()
);

-- El PRIMER usuario que se registra queda como ADMIN; los demás quedan PENDIENTES hasta que el administrador les asigne rol.
create or replace function public.nuevo_perfil() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.perfiles(id, usuario, nombre, rol)
  values (new.id, split_part(new.email,'@',1),
          coalesce(new.raw_user_meta_data->>'nombre', split_part(new.email,'@',1)),
          case when (select count(*) from public.perfiles) = 0 then 'ADMIN' else 'PENDIENTE' end);
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.nuevo_perfil();

-- Rol del usuario conectado (NULL si está desactivado o no tiene perfil)
create or replace function public.mi_rol() returns text
language sql stable security definer set search_path = public as $$
  select rol from public.perfiles where id = auth.uid() and activo
$$;

-- ── Configuración de la entidad (una fila) ──────────────────────────────────
create table if not exists public.config (
  clave text primary key,
  valor jsonb not null default '{}'::jsonb,
  actualizado timestamptz default now()
);

-- ── Datos de inventario ─────────────────────────────────────────────────────
create table if not exists public.edificios (
  id uuid primary key, cod_edif text not null unique, descripcion text, sector text, direccion text, ubicacion_gps text,
  responsable text, cargo text, observacion text, foto_1 text, foto_acta text, actualizado timestamptz default now()
);
create table if not exists public.ambientes (
  id uuid primary key, cod_edif text not null, cod_amb text not null, des_ambiente text, responsable text, observacion text,
  actualizado timestamptz default now(), unique (cod_edif, cod_amb)
);
create table if not exists public.cuentas (
  id uuid primary key, cod_cta text not null unique, partida text, descripcion_partida text, cuenta text,
  descripcion_cuenta text, tipo_ficha text default 'GENERAL', actualizado timestamptz default now()
);
create table if not exists public.aux_cta (
  id uuid primary key, cod_cta text not null, cod_aux text not null, des_auxiliar text, tipo_ficha text default '',
  actualizado timestamptz default now(), unique (cod_cta, cod_aux)
);
create table if not exists public.activos (
  id uuid primary key,                       -- UID: el mismo que usa la app móvil
  codigo_num text not null unique,           -- código sin separadores: impide códigos repetidos entre usuarios
  cod_edif text not null, cod_amb text not null, cod_cta text not null, cod_aux text not null, correlativo integer not null,
  codigo_ant text, descripcion text, cantidad numeric default 1, estado text, material text, color text, marca text, serie text,
  alto numeric, ancho numeric, largo numeric, costo_unit numeric, donacion boolean default false, responsable text, cargo text,
  foto_1 text, foto_2 text, foto_3 text, foto_4 text, foto_serie text, observacion text,
  fecha_registro timestamptz, fecha_modificacion timestamptz, inventariador text,
  ficha_completa boolean default false, sticker_impreso boolean default false,
  anulado boolean default false, motivo_anulacion text, fecha_anulacion timestamptz, anulado_por text,
  tipo_ficha text default 'GENERAL', datos_tec text, situacion text default 'EN_USO',
  actualizado timestamptz default now()
);
create index if not exists activos_ubic on public.activos(cod_edif, cod_amb);
create table if not exists public.docs_almacen (
  id uuid primary key, tipo text not null, numero integer not null, anio integer not null, fecha timestamptz,
  datos jsonb default '{}'::jsonb, items jsonb default '[]'::jsonb, actualizado timestamptz default now(),
  unique (tipo, anio, numero)
);

-- ── Seguridad por filas (RLS) ───────────────────────────────────────────────
alter table public.perfiles enable row level security;
alter table public.config enable row level security;
do $$ declare t text; begin
  foreach t in array array['edificios','ambientes','cuentas','aux_cta','activos','docs_almacen'] loop
    execute format('alter table public.%I enable row level security', t);
  end loop;
end $$;

-- perfiles: cada quien ve el suyo; el ADMIN ve y modifica todos
drop policy if exists perfiles_ver on public.perfiles;
create policy perfiles_ver on public.perfiles for select to authenticated using (id = auth.uid() or public.mi_rol() = 'ADMIN');
drop policy if exists perfiles_adm on public.perfiles;
create policy perfiles_adm on public.perfiles for update to authenticated using (public.mi_rol() = 'ADMIN') with check (public.mi_rol() = 'ADMIN');

-- config: todos los activos leen; solo ADMIN escribe
drop policy if exists config_ver on public.config;
create policy config_ver on public.config for select to authenticated using (public.mi_rol() is not null and public.mi_rol() <> 'PENDIENTE');
drop policy if exists config_esc on public.config;
create policy config_esc on public.config for all to authenticated using (public.mi_rol() = 'ADMIN') with check (public.mi_rol() = 'ADMIN');

-- datos: lectura para cualquier rol habilitado; escritura según rol
do $$ declare t text; begin
  foreach t in array array['edificios','ambientes','cuentas','aux_cta','activos'] loop
    execute format('drop policy if exists %I on public.%I', t||'_ver', t);
    execute format($p$create policy %I on public.%I for select to authenticated using (public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN'))$p$, t||'_ver', t);
    execute format('drop policy if exists %I on public.%I', t||'_esc', t);
    execute format($p$create policy %I on public.%I for all to authenticated using (public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN')) with check (public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN'))$p$, t||'_esc', t);
  end loop;
end $$;
-- (ALMACEN necesita crear/editar activos en el ingreso y salida de almacén; la interfaz le limita el resto.)
drop policy if exists docs_ver on public.docs_almacen;
create policy docs_ver on public.docs_almacen for select to authenticated using (public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN'));
drop policy if exists docs_esc on public.docs_almacen;
create policy docs_esc on public.docs_almacen for all to authenticated using (public.mi_rol() in ('ADMIN','ALMACEN')) with check (public.mi_rol() in ('ADMIN','ALMACEN'));

-- ── Almacenamiento de fotografías (bucket privado «fotos») ──────────────────
insert into storage.buckets (id, name, public) values ('fotos','fotos', false) on conflict (id) do nothing;
drop policy if exists fotos_ver on storage.objects;
create policy fotos_ver on storage.objects for select to authenticated using (bucket_id = 'fotos' and public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN'));
drop policy if exists fotos_ins on storage.objects;
create policy fotos_ins on storage.objects for insert to authenticated with check (bucket_id = 'fotos' and public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN'));
drop policy if exists fotos_upd on storage.objects;
create policy fotos_upd on storage.objects for update to authenticated using (bucket_id = 'fotos' and public.mi_rol() in ('ADMIN','INVENTARIADOR','ALMACEN'));
drop policy if exists fotos_del on storage.objects;
create policy fotos_del on storage.objects for delete to authenticated using (bucket_id = 'fotos' and public.mi_rol() = 'ADMIN');

-- Los permisos de la API para usuarios autenticados (las reglas RLS de arriba son las que filtran)
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on all tables in schema public to authenticated;
grant execute on function public.mi_rol() to authenticated;
