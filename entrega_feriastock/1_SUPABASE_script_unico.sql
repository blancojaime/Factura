-- =====================================================================
-- FeriaStock · SCRIPT ÚNICO PARA SUPABASE (esquema + seguridad + complementos)
-- Pegar COMPLETO en: Supabase > SQL Editor > New query > Run  (UNA sola vez)
-- =====================================================================

-- ########## PARTE 1 de 3: tablas, seguridad (RLS), triggers, bucket de fotos ##########
-- =====================================================================
-- FeriaStock · Fase 2 · Esquema, seguridad (RLS) y bucket de fotos
-- Ejecutar UNA sola vez en: Supabase → SQL Editor → New query → Run
-- =====================================================================
-- Reglas de diseño:
--  * Multi-negocio: toda tabla lleva negocio_id y RLS lo filtra.
--  * Los IDs (uuid) los genera el celular → la sincronización offline no duplica.
--  * El COSTO vive en tablas aparte (productos_costos, detalle_ventas_costos)
--    que SOLO el dueño puede leer. RLS filtra filas, no columnas; por eso se separan.
--  * Nadie puede borrar ventas. El vendedor solicita anulación y el dueño decide.
--  * Stock se mueve solo por triggers (ventas, traspasos, anulaciones).
-- =====================================================================

create extension if not exists pgcrypto with schema extensions;

-- ---------------------------------------------------------------------
-- 1. TABLAS
-- ---------------------------------------------------------------------

create table public.negocios (
  id          uuid primary key default gen_random_uuid(),
  nombre      text not null,
  creado_en   timestamptz not null default now()
);

create table public.almacenes (
  id          uuid primary key default gen_random_uuid(),
  negocio_id  uuid not null references public.negocios(id) on delete cascade,
  nombre      text not null,                                  -- "Depósito Central", "Puesto 3"
  tipo        text not null check (tipo in ('deposito','puesto')),
  activo      boolean not null default true,
  creado_en   timestamptz not null default now()
);

create table public.usuarios (
  id          uuid primary key references auth.users(id) on delete cascade,
  negocio_id  uuid not null references public.negocios(id) on delete cascade,
  rol         text not null check (rol in ('dueno','vendedor')),
  nombre      text not null,
  celular     text,
  almacen_id  uuid references public.almacenes(id) on delete set null,   -- puesto asignado
  activo      boolean not null default true,
  creado_en   timestamptz not null default now()
);

create table public.productos (
  id               uuid primary key default gen_random_uuid(),
  negocio_id       uuid not null references public.negocios(id) on delete cascade,
  nombre           text not null,
  categoria        text not null check (categoria in ('calzado_nuevo','calzado_2da','telas')),
  estado           text not null default 'nuevo' check (estado in ('nuevo','muy_bueno','regular')),
  unidad           text not null default 'par' check (unidad in ('par','metro')),
  precio_venta     numeric(12,2) not null check (precio_venta >= 0),   -- por par o por metro
  precio_minimo    numeric(12,2) not null check (precio_minimo >= 0),  -- límite de regateo
  stock_minimo     numeric(12,2) not null default 3,                   -- alerta de stock bajo
  foto_path        text,                                               -- ruta en el bucket "fotos"
  activo           boolean not null default true,
  creado_en        timestamptz not null default now(),
  actualizado_en   timestamptz not null default now(),
  check (precio_minimo <= precio_venta)
);

-- Solo dueño: costo de compra
create table public.productos_costos (
  producto_id    uuid primary key references public.productos(id) on delete cascade,
  negocio_id     uuid not null references public.negocios(id) on delete cascade,
  costo_unitario numeric(12,2) not null check (costo_unitario >= 0)
);

-- Talla (calzado) o Rollo (telas)
create table public.variantes (
  id           uuid primary key default gen_random_uuid(),
  negocio_id   uuid not null references public.negocios(id) on delete cascade,
  producto_id  uuid not null references public.productos(id) on delete cascade,
  tipo         text not null check (tipo in ('talla','rollo')),
  etiqueta     text not null,                                  -- "38"  /  "Rollo 1"
  creado_en    timestamptz not null default now(),
  unique (producto_id, etiqueta)
);

-- Existencias por lugar: pares (calzado) o metros (telas)
create table public.stock (
  almacen_id   uuid not null references public.almacenes(id) on delete cascade,
  variante_id  uuid not null references public.variantes(id) on delete cascade,
  negocio_id   uuid not null references public.negocios(id) on delete cascade,
  cantidad     numeric(12,2) not null default 0,
  actualizado_en timestamptz not null default now(),
  primary key (almacen_id, variante_id)
);

create table public.traspasos (
  id          uuid primary key default gen_random_uuid(),
  negocio_id  uuid not null references public.negocios(id) on delete cascade,
  origen_id   uuid not null references public.almacenes(id),
  destino_id  uuid not null references public.almacenes(id),
  creado_por  uuid not null references public.usuarios(id),
  fecha       date not null default (now() at time zone 'America/La_Paz')::date,
  nota        text,
  creado_en   timestamptz not null default now(),
  check (origen_id <> destino_id)
);

create table public.traspaso_items (
  id           uuid primary key default gen_random_uuid(),
  traspaso_id  uuid not null references public.traspasos(id) on delete cascade,
  negocio_id   uuid not null references public.negocios(id) on delete cascade,
  variante_id  uuid not null references public.variantes(id),
  cantidad     numeric(12,2) not null check (cantidad > 0)
);

create table public.ventas (
  id           uuid primary key default gen_random_uuid(),
  negocio_id   uuid not null references public.negocios(id) on delete cascade,
  almacen_id   uuid not null references public.almacenes(id),
  vendedor_id  uuid not null references public.usuarios(id),
  fecha        date not null,                                  -- fecha local del puesto
  metodo_pago  text not null check (metodo_pago in ('efectivo','qr','fiado')),
  total        numeric(12,2) not null check (total >= 0),
  estado       text not null default 'activa' check (estado in ('activa','anulada')),
  creado_en    timestamptz not null default now()              -- hora real de la venta (aunque suba tarde)
);

create table public.detalle_ventas (
  id              uuid primary key default gen_random_uuid(),
  venta_id        uuid not null references public.ventas(id) on delete cascade,
  negocio_id      uuid not null references public.negocios(id) on delete cascade,
  variante_id     uuid not null references public.variantes(id),
  cantidad        numeric(12,2) not null check (cantidad > 0), -- admite 2,5 metros
  precio_unitario numeric(12,2) not null check (precio_unitario >= 0),
  subtotal        numeric(12,2) not null check (subtotal >= 0),
  autorizado_pin  boolean not null default false,              -- el dueño dio su clave
  bajo_minimo     boolean not null default false               -- lo marca el servidor
);

-- Solo dueño: costo congelado al momento de la venta (para la ganancia real)
create table public.detalle_ventas_costos (
  detalle_id     uuid primary key references public.detalle_ventas(id) on delete cascade,
  negocio_id     uuid not null references public.negocios(id) on delete cascade,
  costo_unitario numeric(12,2) not null
);

create table public.fiados (
  id               uuid primary key default gen_random_uuid(),
  negocio_id       uuid not null references public.negocios(id) on delete cascade,
  venta_id         uuid references public.ventas(id) on delete set null,
  almacen_id       uuid not null references public.almacenes(id),
  vendedor_id      uuid not null references public.usuarios(id),
  cliente_nombre   text not null,
  cliente_celular  text not null,
  monto_total      numeric(12,2) not null check (monto_total > 0),
  saldo            numeric(12,2) not null default 0,
  estado           text not null default 'pendiente' check (estado in ('pendiente','pagado','anulado')),
  creado_en        timestamptz not null default now()
);

create table public.abonos (
  id          uuid primary key default gen_random_uuid(),
  fiado_id    uuid not null references public.fiados(id) on delete cascade,
  negocio_id  uuid not null references public.negocios(id) on delete cascade,
  almacen_id  uuid not null references public.almacenes(id),
  monto       numeric(12,2) not null check (monto > 0),
  metodo      text not null default 'efectivo' check (metodo in ('efectivo','qr')),
  creado_por  uuid not null references public.usuarios(id),
  fecha       date not null,
  creado_en   timestamptz not null default now()
);

create table public.gastos (
  id           uuid primary key default gen_random_uuid(),
  negocio_id   uuid not null references public.negocios(id) on delete cascade,
  almacen_id   uuid not null references public.almacenes(id),
  vendedor_id  uuid not null references public.usuarios(id),
  fecha        date not null,
  concepto     text not null,                                  -- almuerzo, flete, bolsas…
  monto        numeric(12,2) not null check (monto > 0),
  foto_path    text,                                           -- recibo opcional
  creado_en    timestamptz not null default now()
);

create table public.cierres (
  id                 uuid primary key default gen_random_uuid(),
  negocio_id         uuid not null references public.negocios(id) on delete cascade,
  almacen_id         uuid not null references public.almacenes(id),
  vendedor_id        uuid not null references public.usuarios(id),
  fecha              date not null,
  ventas_efectivo    numeric(12,2) not null default 0,
  ventas_qr          numeric(12,2) not null default 0,
  ventas_fiado       numeric(12,2) not null default 0,
  gastos_total       numeric(12,2) not null default 0,
  efectivo_esperado  numeric(12,2) not null,                   -- ventas efectivo − gastos (+ abonos en efectivo)
  efectivo_entregado numeric(12,2) not null,
  diferencia         numeric(12,2) generated always as (efectivo_entregado - efectivo_esperado) stored,
  nota               text,
  estado             text not null default 'pendiente' check (estado in ('pendiente','aprobado')),
  aprobado_por       uuid references public.usuarios(id),
  aprobado_en        timestamptz,
  creado_en          timestamptz not null default now(),
  unique (almacen_id, vendedor_id, fecha)
);

create table public.solicitudes_anulacion (
  id            uuid primary key default gen_random_uuid(),
  negocio_id    uuid not null references public.negocios(id) on delete cascade,
  venta_id      uuid not null references public.ventas(id) on delete cascade,
  solicitado_por uuid not null references public.usuarios(id),
  motivo        text not null,
  estado        text not null default 'pendiente' check (estado in ('pendiente','aprobada','rechazada')),
  resuelto_por  uuid references public.usuarios(id),
  resuelto_en   timestamptz,
  creado_en     timestamptz not null default now()
);

create table public.auditoria (
  id           bigint generated always as identity primary key,
  negocio_id   uuid not null,
  usuario_id   uuid,
  accion       text not null,                                  -- INSERT / UPDATE / DELETE / venta_bajo_minimo
  tabla        text not null,
  registro_id  text,
  antes        jsonb,
  despues      jsonb,
  creado_en    timestamptz not null default now()
);

-- Clave de autorización del dueño (para vender bajo el mínimo). Solo dueño.
create table public.negocio_secretos (
  negocio_id uuid primary key references public.negocios(id) on delete cascade,
  pin_hash   text
);

-- Índices
create index on public.usuarios (negocio_id);
create index on public.almacenes (negocio_id);
create index on public.productos (negocio_id);
create index on public.variantes (producto_id);
create index on public.stock (negocio_id);
create index on public.ventas (negocio_id, fecha);
create index on public.ventas (vendedor_id, fecha);
create index on public.detalle_ventas (venta_id);
create index on public.fiados (negocio_id, estado);
create index on public.abonos (fiado_id);
create index on public.gastos (negocio_id, fecha);
create index on public.cierres (negocio_id, fecha);
create index on public.traspaso_items (traspaso_id);
create index on public.auditoria (negocio_id, creado_en desc);

-- ---------------------------------------------------------------------
-- 2. FUNCIONES AUXILIARES (SECURITY DEFINER: evitan recursión en RLS)
-- ---------------------------------------------------------------------

create function public.fs_negocio_id() returns uuid
language sql stable security definer set search_path = '' as $$
  select negocio_id from public.usuarios where id = auth.uid() and activo
$$;

create function public.fs_rol() returns text
language sql stable security definer set search_path = '' as $$
  select rol from public.usuarios where id = auth.uid() and activo
$$;

create function public.fs_es_dueno() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select rol = 'dueno' from public.usuarios where id = auth.uid() and activo), false)
$$;

create function public.fs_almacen_id() returns uuid
language sql stable security definer set search_path = '' as $$
  select almacen_id from public.usuarios where id = auth.uid() and activo
$$;

-- ¿Este producto/variante tiene existencias registradas en MI puesto?
create function public.fs_variante_en_mi_puesto(p_variante uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.stock s
                 where s.variante_id = p_variante and s.almacen_id = public.fs_almacen_id())
$$;

create function public.fs_producto_en_mi_puesto(p_producto uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.stock s
                 join public.variantes v on v.id = s.variante_id
                 where v.producto_id = p_producto and s.almacen_id = public.fs_almacen_id())
$$;

-- ---------------------------------------------------------------------
-- 3. TRIGGERS DE NEGOCIO
-- ---------------------------------------------------------------------

-- 3.1 Auditoría genérica (quién cambió qué)
create function public.fs_auditar() returns trigger
language plpgsql security definer set search_path = '' as $$
declare v_old jsonb; v_new jsonb; v_neg uuid;
begin
  if TG_OP = 'INSERT' then v_new := to_jsonb(NEW);
  elsif TG_OP = 'UPDATE' then v_old := to_jsonb(OLD); v_new := to_jsonb(NEW);
  else v_old := to_jsonb(OLD); end if;
  v_neg := coalesce((v_new->>'negocio_id')::uuid, (v_old->>'negocio_id')::uuid);
  insert into public.auditoria (negocio_id, usuario_id, accion, tabla, registro_id, antes, despues)
  values (v_neg, auth.uid(), TG_OP, TG_TABLE_NAME,
          coalesce(v_new->>'id', v_old->>'id', v_new->>'producto_id', v_old->>'producto_id'),
          v_old, v_new);
  return coalesce(NEW, OLD);
end $$;

create trigger aud_productos  after update or delete on public.productos        for each row execute function public.fs_auditar();
create trigger aud_costos     after insert or update or delete on public.productos_costos for each row execute function public.fs_auditar();
create trigger aud_variantes  after update or delete on public.variantes        for each row execute function public.fs_auditar();
create trigger aud_almacenes  after update or delete on public.almacenes        for each row execute function public.fs_auditar();
create trigger aud_usuarios   after update or delete on public.usuarios         for each row execute function public.fs_auditar();
create trigger aud_ventas     after update or delete on public.ventas           for each row execute function public.fs_auditar();
create trigger aud_gastos     after update or delete on public.gastos           for each row execute function public.fs_auditar();
create trigger aud_cierres    after update or delete on public.cierres          for each row execute function public.fs_auditar();
create trigger aud_solicitud  after insert or update on public.solicitudes_anulacion for each row execute function public.fs_auditar();

create function public.fs_touch_producto() returns trigger
language plpgsql as $$ begin NEW.actualizado_en := now(); return NEW; end $$;
create trigger trg_touch_producto before update on public.productos
  for each row execute function public.fs_touch_producto();

-- 3.2 Mover stock (upsert +/-)
create function public.fs_mover_stock(p_neg uuid, p_alm uuid, p_var uuid, p_delta numeric) returns void
language sql security definer set search_path = '' as $$
  insert into public.stock (negocio_id, almacen_id, variante_id, cantidad)
  values (p_neg, p_alm, p_var, p_delta)
  on conflict (almacen_id, variante_id)
  do update set cantidad = public.stock.cantidad + excluded.cantidad, actualizado_en = now()
$$;
revoke all on function public.fs_mover_stock(uuid,uuid,uuid,numeric) from public, anon, authenticated;

-- 3.3 Al registrar un renglón de venta: descuenta stock, congela costo, marca bajo mínimo
create function public.fs_detalle_venta_ai() returns trigger
language plpgsql security definer set search_path = '' as $$
declare v_alm uuid; v_min numeric; v_prod uuid; v_costo numeric; v_vend uuid;
begin
  select almacen_id, vendedor_id into v_alm, v_vend from public.ventas where id = NEW.venta_id;
  select p.id, p.precio_minimo into v_prod, v_min
    from public.variantes v join public.productos p on p.id = v.producto_id
   where v.id = NEW.variante_id;

  perform public.fs_mover_stock(NEW.negocio_id, v_alm, NEW.variante_id, -NEW.cantidad);

  select costo_unitario into v_costo from public.productos_costos where producto_id = v_prod;
  insert into public.detalle_ventas_costos (detalle_id, negocio_id, costo_unitario)
  values (NEW.id, NEW.negocio_id, coalesce(v_costo, 0));

  if NEW.precio_unitario < v_min then
    update public.detalle_ventas set bajo_minimo = true where id = NEW.id;
    insert into public.auditoria (negocio_id, usuario_id, accion, tabla, registro_id, despues)
    values (NEW.negocio_id, v_vend, 'venta_bajo_minimo', 'detalle_ventas', NEW.id::text,
            jsonb_build_object('precio_vendido', NEW.precio_unitario, 'precio_minimo', v_min,
                               'autorizado_pin', NEW.autorizado_pin));
  end if;
  return NEW;
end $$;
create trigger trg_detalle_venta_ai after insert on public.detalle_ventas
  for each row execute function public.fs_detalle_venta_ai();

-- 3.4 Traspaso: sale del origen, entra al destino
create function public.fs_traspaso_item_ai() returns trigger
language plpgsql security definer set search_path = '' as $$
declare t public.traspasos;
begin
  select * into t from public.traspasos where id = NEW.traspaso_id;
  perform public.fs_mover_stock(NEW.negocio_id, t.origen_id,  NEW.variante_id, -NEW.cantidad);
  perform public.fs_mover_stock(NEW.negocio_id, t.destino_id, NEW.variante_id,  NEW.cantidad);
  return NEW;
end $$;
create trigger trg_traspaso_item_ai after insert on public.traspaso_items
  for each row execute function public.fs_traspaso_item_ai();

-- 3.5 Fiados: saldo inicial y recálculo con cada abono
create function public.fs_fiado_bi() returns trigger
language plpgsql as $$ begin NEW.saldo := NEW.monto_total; return NEW; end $$;
create trigger trg_fiado_bi before insert on public.fiados
  for each row execute function public.fs_fiado_bi();

create function public.fs_abono_ai() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update public.fiados f
     set saldo  = greatest(f.monto_total - coalesce((select sum(monto) from public.abonos where fiado_id = f.id), 0), 0),
         estado = case when f.monto_total - coalesce((select sum(monto) from public.abonos where fiado_id = f.id), 0) <= 0
                       then 'pagado' else f.estado end
   where f.id = NEW.fiado_id and f.estado <> 'anulado';
  return NEW;
end $$;
create trigger trg_abono_ai after insert on public.abonos
  for each row execute function public.fs_abono_ai();

-- ---------------------------------------------------------------------
-- 4. FUNCIONES PARA LA APP (RPC)
-- ---------------------------------------------------------------------

-- 4.1 Primer ingreso: el dueño crea su negocio y su "Depósito Central"
create function public.fs_crear_negocio(p_negocio text, p_nombre text, p_celular text default null)
returns uuid language plpgsql security definer set search_path = '' as $$
declare v_neg uuid; v_dep uuid;
begin
  if auth.uid() is null then raise exception 'Debes iniciar sesión'; end if;
  if exists (select 1 from public.usuarios where id = auth.uid()) then
    raise exception 'Este usuario ya pertenece a un negocio';
  end if;
  insert into public.negocios (nombre) values (p_negocio) returning id into v_neg;
  insert into public.almacenes (negocio_id, nombre, tipo) values (v_neg, 'Depósito Central', 'deposito') returning id into v_dep;
  insert into public.usuarios (id, negocio_id, rol, nombre, celular, almacen_id)
  values (auth.uid(), v_neg, 'dueno', p_nombre, p_celular, v_dep);
  insert into public.negocio_secretos (negocio_id) values (v_neg);
  return v_neg;
end $$;

-- 4.2 Dueño define su clave de autorización (4 a 6 dígitos)
create function public.fs_definir_pin(p_pin text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.fs_es_dueno() then raise exception 'Solo el dueño puede cambiar la clave'; end if;
  if p_pin !~ '^[0-9]{4,6}$' then raise exception 'La clave debe tener de 4 a 6 números'; end if;
  update public.negocio_secretos
     set pin_hash = extensions.crypt(p_pin, extensions.gen_salt('bf'))
   where negocio_id = public.fs_negocio_id();
end $$;

-- 4.3 Verificar la clave del dueño (cuando hay internet)
create function public.fs_verificar_pin(p_pin text) returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select pin_hash = extensions.crypt(p_pin, pin_hash)
                     from public.negocio_secretos where negocio_id = public.fs_negocio_id()), false)
$$;

-- 4.4 Dueño resuelve una solicitud de anulación (devuelve el stock)
create function public.fs_resolver_anulacion(p_solicitud uuid, p_aprobar boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare s public.solicitudes_anulacion; v public.ventas; d record;
begin
  if not public.fs_es_dueno() then raise exception 'Solo el dueño puede resolver anulaciones'; end if;
  select * into s from public.solicitudes_anulacion
   where id = p_solicitud and negocio_id = public.fs_negocio_id() and estado = 'pendiente';
  if not found then raise exception 'Solicitud no encontrada o ya resuelta'; end if;

  if p_aprobar then
    select * into v from public.ventas where id = s.venta_id;
    if v.estado = 'activa' then
      update public.ventas set estado = 'anulada' where id = v.id;
      for d in select variante_id, cantidad, negocio_id from public.detalle_ventas where venta_id = v.id loop
        perform public.fs_mover_stock(d.negocio_id, v.almacen_id, d.variante_id, d.cantidad);
      end loop;
      update public.fiados set estado = 'anulado', saldo = 0 where venta_id = v.id;
    end if;
  end if;
  update public.solicitudes_anulacion
     set estado = case when p_aprobar then 'aprobada' else 'rechazada' end,
         resuelto_por = auth.uid(), resuelto_en = now()
   where id = s.id;
end $$;

-- 4.5 Dueño aprueba un cierre de caja
create function public.fs_aprobar_cierre(p_cierre uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.fs_es_dueno() then raise exception 'Solo el dueño puede aprobar cierres'; end if;
  update public.cierres set estado = 'aprobado', aprobado_por = auth.uid(), aprobado_en = now()
   where id = p_cierre and negocio_id = public.fs_negocio_id();
end $$;

-- ---------------------------------------------------------------------
-- 5. SEGURIDAD A NIVEL DE FILA (RLS)
-- ---------------------------------------------------------------------

alter table public.negocios              enable row level security;
alter table public.almacenes             enable row level security;
alter table public.usuarios              enable row level security;
alter table public.productos             enable row level security;
alter table public.productos_costos      enable row level security;
alter table public.variantes             enable row level security;
alter table public.stock                 enable row level security;
alter table public.traspasos             enable row level security;
alter table public.traspaso_items        enable row level security;
alter table public.ventas                enable row level security;
alter table public.detalle_ventas        enable row level security;
alter table public.detalle_ventas_costos enable row level security;
alter table public.fiados                enable row level security;
alter table public.abonos                enable row level security;
alter table public.gastos                enable row level security;
alter table public.cierres               enable row level security;
alter table public.solicitudes_anulacion enable row level security;
alter table public.auditoria             enable row level security;
alter table public.negocio_secretos      enable row level security;

-- negocios
create policy neg_ver  on public.negocios for select to authenticated using (id = (select public.fs_negocio_id()));
create policy neg_edit on public.negocios for update to authenticated
  using (id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (id = (select public.fs_negocio_id()));

-- usuarios: cada uno se ve a sí mismo; el dueño ve y administra a todos los de su negocio
create policy usr_yo     on public.usuarios for select to authenticated using (id = (select auth.uid()));
create policy usr_dueno  on public.usuarios for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));

-- almacenes
create policy alm_dueno    on public.almacenes for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy alm_vendedor on public.almacenes for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and id = (select public.fs_almacen_id()));

-- productos: dueño todo; vendedor solo lo que hay en su puesto
create policy prod_dueno    on public.productos for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy prod_vendedor on public.productos for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and public.fs_producto_en_mi_puesto(id));

-- COSTOS: solo dueño (el vendedor no tiene ninguna política → no ve nada)
create policy costo_dueno on public.productos_costos for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy dvcosto_dueno on public.detalle_ventas_costos for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));

-- variantes
create policy var_dueno    on public.variantes for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy var_vendedor on public.variantes for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and public.fs_variante_en_mi_puesto(id));

-- stock (los movimientos los hacen los triggers; el dueño puede ajustar a mano)
create policy stk_dueno    on public.stock for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy stk_vendedor on public.stock for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and almacen_id = (select public.fs_almacen_id()));

-- traspasos: solo el dueño los crea; el vendedor ve los que llegan a su puesto
create policy tras_dueno    on public.traspasos for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy tras_vendedor on public.traspasos for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and destino_id = (select public.fs_almacen_id()));
create policy trasit_dueno    on public.traspaso_items for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy trasit_vendedor on public.traspaso_items for select to authenticated
  using (negocio_id = (select public.fs_negocio_id())
         and exists (select 1 from public.traspasos t where t.id = traspaso_id and t.destino_id = (select public.fs_almacen_id())));

-- ventas: el vendedor crea y ve solo las suyas; NADIE borra; solo el dueño modifica
create policy vta_dueno_ver  on public.ventas for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy vta_dueno_edit on public.ventas for update to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()));
create policy vta_ins on public.ventas for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and vendedor_id = (select auth.uid())
              and (almacen_id = (select public.fs_almacen_id()) or (select public.fs_es_dueno())));
create policy vta_vend_ver on public.ventas for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and vendedor_id = (select auth.uid()));

create policy dv_ins on public.detalle_ventas for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and exists (select 1 from public.ventas v where v.id = venta_id and v.vendedor_id = (select auth.uid())));
create policy dv_ver on public.detalle_ventas for select to authenticated
  using (negocio_id = (select public.fs_negocio_id())
         and ((select public.fs_es_dueno())
              or exists (select 1 from public.ventas v where v.id = venta_id and v.vendedor_id = (select auth.uid()))));

-- fiados / abonos: dueño todo; vendedor ve y registra los de su puesto
create policy fia_dueno on public.fiados for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy fia_vend_ver on public.fiados for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and almacen_id = (select public.fs_almacen_id()));
create policy fia_vend_ins on public.fiados for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and vendedor_id = (select auth.uid()) and almacen_id = (select public.fs_almacen_id()));

create policy abo_dueno on public.abonos for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy abo_vend_ver on public.abonos for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and almacen_id = (select public.fs_almacen_id()));
create policy abo_vend_ins on public.abonos for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and creado_por = (select auth.uid()) and almacen_id = (select public.fs_almacen_id()));

-- gastos: el vendedor registra y ve los suyos; no edita ni borra
create policy gas_dueno on public.gastos for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy gas_vend_ver on public.gastos for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and vendedor_id = (select auth.uid()));
create policy gas_vend_ins on public.gastos for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and vendedor_id = (select auth.uid()) and almacen_id = (select public.fs_almacen_id()));

-- cierres: el vendedor envía el suyo; el dueño aprueba (con fs_aprobar_cierre)
create policy cie_dueno on public.cierres for all to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()))
  with check (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy cie_vend_ver on public.cierres for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and vendedor_id = (select auth.uid()));
create policy cie_vend_ins on public.cierres for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and vendedor_id = (select auth.uid()) and almacen_id = (select public.fs_almacen_id())
              and estado = 'pendiente');

-- solicitudes de anulación
create policy sol_dueno on public.solicitudes_anulacion for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
create policy sol_vend_ver on public.solicitudes_anulacion for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and solicitado_por = (select auth.uid()));
create policy sol_vend_ins on public.solicitudes_anulacion for insert to authenticated
  with check (negocio_id = (select public.fs_negocio_id())
              and solicitado_por = (select auth.uid()) and estado = 'pendiente'
              and exists (select 1 from public.ventas v where v.id = venta_id and v.vendedor_id = (select auth.uid())));

-- auditoría y secretos: solo el dueño lee; nadie escribe directo (lo hacen los triggers)
create policy aud_dueno on public.auditoria for select to authenticated
  using (negocio_id = (select public.fs_negocio_id()) and (select public.fs_es_dueno()));
-- negocio_secretos: sin políticas → inaccesible por la API (solo vía fs_definir_pin / fs_verificar_pin)

-- ---------------------------------------------------------------------
-- 6. PERMISOS DE FUNCIONES Y TABLAS
-- ---------------------------------------------------------------------
revoke all on all tables in schema public from anon;
revoke execute on all functions in schema public from public, anon;
grant execute on function
  public.fs_negocio_id(), public.fs_rol(), public.fs_es_dueno(), public.fs_almacen_id(),
  public.fs_variante_en_mi_puesto(uuid), public.fs_producto_en_mi_puesto(uuid),
  public.fs_crear_negocio(text,text,text), public.fs_definir_pin(text), public.fs_verificar_pin(text),
  public.fs_resolver_anulacion(uuid,boolean), public.fs_aprobar_cierre(uuid)
to authenticated;
-- La tabla de secretos no se expone a ningún rol de la API
revoke all on public.negocio_secretos from authenticated, anon;

-- ---------------------------------------------------------------------
-- 7. BUCKET DE FOTOS (privado, solo WebP ≤ 150 KB, carpeta por negocio)
--    Ruta obligatoria:  {negocio_id}/productos/{uuid}.webp  o  {negocio_id}/recibos/{uuid}.webp
-- ---------------------------------------------------------------------
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('fotos', 'fotos', false, 153600, array['image/webp'])
on conflict (id) do update
  set public = false, file_size_limit = 153600, allowed_mime_types = array['image/webp'];

create policy fotos_ver on storage.objects for select to authenticated
  using (bucket_id = 'fotos' and (storage.foldername(name))[1] = (select public.fs_negocio_id())::text);
create policy fotos_subir on storage.objects for insert to authenticated
  with check (bucket_id = 'fotos' and (storage.foldername(name))[1] = (select public.fs_negocio_id())::text);
create policy fotos_editar on storage.objects for update to authenticated
  using (bucket_id = 'fotos' and (storage.foldername(name))[1] = (select public.fs_negocio_id())::text and (select public.fs_es_dueno()));
create policy fotos_borrar on storage.objects for delete to authenticated
  using (bucket_id = 'fotos' and (storage.foldername(name))[1] = (select public.fs_negocio_id())::text and (select public.fs_es_dueno()));


-- ########## PARTE 2 de 3: ajustes de stock, clave del dueño, fotos JPEG de respaldo ##########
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


-- ########## PARTE 3 de 3: permisos de tablas (necesario en Supabase nuevo) ##########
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
