-- Pruebas automáticas de RLS y lógica. Pensadas para un Postgres de prueba con auth.users
-- simulado (NO ejecutar en producción: crea y borra datos de ejemplo).
\set ON_ERROR_STOP off
create temp table res(prueba text, ok boolean);
grant all on res to authenticated, anon;
insert into auth.users(id) values
 ('a0000000-0000-0000-0000-000000000001'),  -- dueño A
 ('a0000000-0000-0000-0000-000000000002'),  -- vendedor A
 ('b0000000-0000-0000-0000-000000000001');  -- dueño B

-- Dueño A crea negocio, puesto, vendedor, producto, stock y traspaso
set role authenticated; set request.jwt.sub = 'a0000000-0000-0000-0000-000000000001';
select public.fs_crear_negocio('Calzados A','Dueño A','70000001') as neg \gset
insert into public.almacenes(id,negocio_id,nombre,tipo) values ('c0000000-0000-0000-0000-000000000001', :'neg','Puesto 1','puesto');
insert into public.usuarios(id,negocio_id,rol,nombre,almacen_id) values ('a0000000-0000-0000-0000-000000000002', :'neg','vendedor','Vendedor A','c0000000-0000-0000-0000-000000000001');
insert into public.productos(id,negocio_id,nombre,categoria,precio_venta,precio_minimo) values ('d0000000-0000-0000-0000-000000000001', :'neg','Zapatilla','calzado_nuevo',200,150);
insert into public.productos_costos values ('d0000000-0000-0000-0000-000000000001', :'neg',90);
insert into public.productos(id,negocio_id,nombre,categoria,precio_venta,precio_minimo) values ('d0000000-0000-0000-0000-000000000002', :'neg','Bota (solo depósito)','calzado_nuevo',300,250);
insert into public.variantes(id,negocio_id,producto_id,tipo,etiqueta) values
 ('e0000000-0000-0000-0000-000000000001', :'neg','d0000000-0000-0000-0000-000000000001','talla','38'),
 ('e0000000-0000-0000-0000-000000000002', :'neg','d0000000-0000-0000-0000-000000000002','talla','40');
select id as dep from public.almacenes where tipo='deposito' \gset
insert into public.stock(negocio_id,almacen_id,variante_id,cantidad) values
 (:'neg', :'dep','e0000000-0000-0000-0000-000000000001',10),
 (:'neg', :'dep','e0000000-0000-0000-0000-000000000002',4);
insert into public.traspasos(id,negocio_id,origen_id,destino_id,creado_por) values ('f0000000-0000-0000-0000-000000000001', :'neg', :'dep','c0000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000001');
insert into public.traspaso_items(negocio_id,traspaso_id,variante_id,cantidad) values (:'neg','f0000000-0000-0000-0000-000000000001','e0000000-0000-0000-0000-000000000001',5);
select public.fs_definir_pin('1234');
select public.fs_ajustar_stock('99000000-0000-0000-0000-000000000001', :'dep','e0000000-0000-0000-0000-000000000002', 6, 'ingreso');
select public.fs_ajustar_stock('99000000-0000-0000-0000-000000000001', :'dep','e0000000-0000-0000-0000-000000000002', 6, 'ingreso (reintento)');
insert into res select 'ajuste de stock es idempotente (4+6=10)', cantidad=10 from public.stock where almacen_id=:'dep' and variante_id='e0000000-0000-0000-0000-000000000002';
select public.fs_guardar_verificador('salt','hash',200000);
insert into res select 'traspaso: depósito 10→5', cantidad=5 from public.stock where almacen_id=:'dep' and variante_id='e0000000-0000-0000-0000-000000000001';
insert into res select 'traspaso: puesto 0→5', cantidad=5 from public.stock where almacen_id='c0000000-0000-0000-0000-000000000001';
insert into res select 'PIN correcto acepta', public.fs_verificar_pin('1234');
insert into res select 'PIN incorrecto rechaza', not public.fs_verificar_pin('0000');

-- Vendedor A
set request.jwt.sub = 'a0000000-0000-0000-0000-000000000002';
insert into res select 'vendedor obtiene verificador de clave', count(*)=1 from public.fs_obtener_verificador();
do $$ begin perform public.fs_ajustar_stock(gen_random_uuid(),'c0000000-0000-0000-0000-000000000001','e0000000-0000-0000-0000-000000000001',100);
  insert into res values ('vendedor NO puede ajustar stock', false);
exception when others then insert into res values ('vendedor NO puede ajustar stock', true); end $$;
insert into res select 'vendedor ve solo producto de su puesto', count(*)=1 from public.productos;
insert into res select 'vendedor NO ve costos', count(*)=0 from public.productos_costos;
insert into res select 'vendedor NO ve costos de ventas', count(*)=0 from public.detalle_ventas_costos;
insert into res select 'vendedor NO ve auditoría', count(*)=0 from public.auditoria;
do $$ begin perform 1 from public.negocio_secretos; insert into res values ('vendedor NO lee la clave (tabla secretos)', false);
exception when others then insert into res values ('vendedor NO lee la clave (tabla secretos)', true); end $$;
insert into public.ventas(id,negocio_id,almacen_id,vendedor_id,fecha,metodo_pago,total) values ('11000000-0000-0000-0000-000000000001', :'neg','c0000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000002',current_date,'efectivo',140);
insert into public.detalle_ventas(id,venta_id,negocio_id,variante_id,cantidad,precio_unitario,subtotal) values ('12000000-0000-0000-0000-000000000001','11000000-0000-0000-0000-000000000001', :'neg','e0000000-0000-0000-0000-000000000001',1,140,140);
insert into res select 'venta descuenta stock del puesto (5→4)', cantidad=4 from public.stock where almacen_id='c0000000-0000-0000-0000-000000000001';
insert into res select 'venta bajo mínimo queda marcada', bajo_minimo from public.detalle_ventas where id='12000000-0000-0000-0000-000000000001';
-- duplicado (reenvío offline) con mismo UUID no duplica
insert into public.ventas(id,negocio_id,almacen_id,vendedor_id,fecha,metodo_pago,total) values ('11000000-0000-0000-0000-000000000001', :'neg','c0000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000002',current_date,'efectivo',140) on conflict (id) do nothing;
insert into res select 'reenvío con mismo UUID no duplica', count(*)=1 from public.ventas;
-- no puede borrar ni editar ventas
with d as (delete from public.ventas returning 1) insert into res select 'vendedor NO puede borrar ventas', count(*)=0 from d;
with u as (update public.ventas set total=1 returning 1) insert into res select 'vendedor NO puede editar ventas', count(*)=0 from u;
-- no puede suplantar a otro vendedor
do $$ begin
  insert into public.ventas(negocio_id,almacen_id,vendedor_id,fecha,metodo_pago,total) values ((select negocio_id from public.usuarios where id=auth.uid()),'c0000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000001',current_date,'efectivo',1);
  insert into res values ('vendedor NO puede vender a nombre del dueño', false);
exception when others then insert into res values ('vendedor NO puede vender a nombre del dueño', true); end $$;
-- no puede cambiarse el rol
with u as (update public.usuarios set rol='dueno' returning 1) insert into res select 'vendedor NO puede ascenderse a dueño', count(*)=0 from u;
-- no puede mover stock a mano
with u as (update public.stock set cantidad=999 returning 1) insert into res select 'vendedor NO puede editar stock', count(*)=0 from u;
-- fiado + abono
insert into public.ventas(id,negocio_id,almacen_id,vendedor_id,fecha,metodo_pago,total) values ('11000000-0000-0000-0000-000000000002', :'neg','c0000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000002',current_date,'fiado',200);
insert into public.detalle_ventas(venta_id,negocio_id,variante_id,cantidad,precio_unitario,subtotal) values ('11000000-0000-0000-0000-000000000002', :'neg','e0000000-0000-0000-0000-000000000001',1,200,200);
insert into public.fiados(id,negocio_id,venta_id,almacen_id,vendedor_id,cliente_nombre,cliente_celular,monto_total) values ('13000000-0000-0000-0000-000000000001', :'neg','11000000-0000-0000-0000-000000000002','c0000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000002','Juana','71111111',200);
insert into public.abonos(negocio_id,fiado_id,almacen_id,monto,creado_por,fecha) values (:'neg','13000000-0000-0000-0000-000000000001','c0000000-0000-0000-0000-000000000001',50,'a0000000-0000-0000-0000-000000000002',current_date);
insert into res select 'fiado: saldo 200 − 50 = 150', saldo=150 and estado='pendiente' from public.fiados;
insert into public.abonos(negocio_id,fiado_id,almacen_id,monto,creado_por,fecha) values (:'neg','13000000-0000-0000-0000-000000000001','c0000000-0000-0000-0000-000000000001',150,'a0000000-0000-0000-0000-000000000002',current_date);
insert into res select 'fiado: pagado completo', saldo=0 and estado='pagado' from public.fiados;
-- solicitud de anulación
insert into public.solicitudes_anulacion(id,negocio_id,venta_id,solicitado_por,motivo) values ('14000000-0000-0000-0000-000000000001', :'neg','11000000-0000-0000-0000-000000000001','a0000000-0000-0000-0000-000000000002','Error de cobro');
do $$ begin perform public.fs_resolver_anulacion('14000000-0000-0000-0000-000000000001', true);
  insert into res values ('vendedor NO puede aprobar anulaciones', false);
exception when others then insert into res values ('vendedor NO puede aprobar anulaciones', true); end $$;

-- Dueño A resuelve
set request.jwt.sub = 'a0000000-0000-0000-0000-000000000001';
insert into res select 'dueño ve costos', count(*)=1 from public.productos_costos;
insert into res select 'dueño ve costo congelado en venta', costo_unitario=90 from public.detalle_ventas_costos limit 1;
select public.fs_resolver_anulacion('14000000-0000-0000-0000-000000000001', true);
insert into res select 'anulación devuelve stock (3→4)', cantidad=4 from public.stock where almacen_id='c0000000-0000-0000-0000-000000000001';
insert into res select 'venta queda anulada', estado='anulada' from public.ventas where id='11000000-0000-0000-0000-000000000001';
insert into res select 'auditoría registró bajo mínimo', count(*)>=1 from public.auditoria where accion='venta_bajo_minimo';
insert into res select 'auditoría registró solicitud de anulación', count(*)>=1 from public.auditoria where tabla='solicitudes_anulacion';
with d as (delete from public.ventas returning 1) insert into res select 'ni el dueño puede borrar ventas', count(*)=0 from d;

-- Dueño B (otro negocio) no ve nada de A
set request.jwt.sub = 'b0000000-0000-0000-0000-000000000001';
select public.fs_crear_negocio('Telas B','Dueño B') as negb \gset
insert into res select 'negocio B no ve productos de A', count(*)=0 from public.productos;
insert into res select 'negocio B no ve ventas de A', count(*)=0 from public.ventas;
insert into res select 'negocio B no ve usuarios de A', count(*)=1 from public.usuarios;
insert into res select 'negocio B no ve auditoría de A', count(*)=0 from public.auditoria;
do $$ begin
  insert into public.productos(negocio_id,nombre,categoria,precio_venta,precio_minimo) values ('00000000-0000-0000-0000-000000000000','x','telas',1,1);
  insert into res values ('B NO puede escribir en negocio ajeno', false);
exception when others then insert into res values ('B NO puede escribir en negocio ajeno', true); end $$;

-- anon no ve nada
reset role; set role anon;
do $$ begin perform 1 from public.productos; insert into res values ('anon sin acceso', false);
exception when others then insert into res values ('anon sin acceso', true); end $$;
reset role;
select case when ok then 'OK    ' else 'FALLÓ ' end || prueba as resultado from res order by ok, prueba;
select count(*) filter (where not ok) as fallos, count(*) as total from res;
