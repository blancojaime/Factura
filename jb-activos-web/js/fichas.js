// Campos de las fichas técnicas (generado desde la app móvil: ficha_tecnica.dart).
export const CAMPOS = {
"VEHICULO": [
{
"clave": "placa",
"etiqueta": "Placa",
"seccion": "Identificación del vehículo",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "clase",
"etiqueta": "Clase / tipo",
"seccion": "Identificación del vehículo",
"tipo": "opcion",
"opciones": [
"VOLQUETA",
"CAMIÓN",
"RETROEXCAVADORA",
"EXCAVADORA",
"MOTONIVELADORA",
"TRACTOR",
"RODILLO COMPACTADOR",
"CARGADOR FRONTAL",
"CAMIONETA",
"VAGONETA",
"MINIBÚS",
"BUS",
"AUTOMÓVIL",
"MOTOCICLETA",
"OTRO"
],
"unidad": ""
},
{
"clave": "categoria",
"etiqueta": "Categoría",
"seccion": "Identificación del vehículo",
"tipo": "opcion",
"opciones": [
"PESADO",
"LIVIANO"
],
"unidad": ""
},
{
"clave": "modelo",
"etiqueta": "Modelo",
"seccion": "Identificación del vehículo",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "anio",
"etiqueta": "Año de fabricación",
"seccion": "Identificación del vehículo",
"tipo": "numero",
"opciones": [],
"unidad": ""
},
{
"clave": "chasis",
"etiqueta": "N.º de chasis / VIN",
"seccion": "Identificación del vehículo",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "motor",
"etiqueta": "N.º de motor",
"seccion": "Identificación del vehículo",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "registro",
"etiqueta": "N.º registro RUAT / título",
"seccion": "Identificación del vehículo",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "combustible",
"etiqueta": "Combustible",
"seccion": "Características técnicas",
"tipo": "opcion",
"opciones": [
"GASOLINA",
"DIÉSEL",
"GNV",
"ELÉCTRICO",
"OTRO"
],
"unidad": ""
},
{
"clave": "cilindrada",
"etiqueta": "Cilindrada / potencia",
"seccion": "Características técnicas",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "transmision",
"etiqueta": "Transmisión",
"seccion": "Características técnicas",
"tipo": "opcion",
"opciones": [
"MANUAL",
"AUTOMÁTICA"
],
"unidad": ""
},
{
"clave": "traccion",
"etiqueta": "Tracción",
"seccion": "Características técnicas",
"tipo": "opcion",
"opciones": [
"4x2",
"4x4",
"6x4",
"6x6",
"OTRA"
],
"unidad": ""
},
{
"clave": "ejes",
"etiqueta": "N.º de ejes",
"seccion": "Características técnicas",
"tipo": "numero",
"opciones": [],
"unidad": ""
},
{
"clave": "capacidad_carga",
"etiqueta": "Capacidad de carga",
"seccion": "Características técnicas",
"tipo": "numero",
"opciones": [],
"unidad": "t"
},
{
"clave": "pasajeros",
"etiqueta": "Capacidad de pasajeros",
"seccion": "Características técnicas",
"tipo": "numero",
"opciones": [],
"unidad": ""
},
{
"clave": "kilometraje",
"etiqueta": "Kilometraje / horas de uso",
"seccion": "Estado de uso",
"tipo": "numero",
"opciones": [],
"unidad": ""
},
{
"clave": "unidad_uso",
"etiqueta": "Medido en",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"KILÓMETROS",
"HORAS"
],
"unidad": ""
},
{
"clave": "est_motor",
"etiqueta": "Estado del motor",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"BUENO",
"REGULAR",
"MALO"
],
"unidad": ""
},
{
"clave": "est_carroceria",
"etiqueta": "Estado de carrocería / pintura",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"BUENO",
"REGULAR",
"MALO"
],
"unidad": ""
},
{
"clave": "est_neumaticos",
"etiqueta": "Estado de neumáticos / orugas",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"BUENO",
"REGULAR",
"MALO"
],
"unidad": ""
},
{
"clave": "est_electrico",
"etiqueta": "Sistema eléctrico / luces",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"BUENO",
"REGULAR",
"MALO"
],
"unidad": ""
},
{
"clave": "est_cabina",
"etiqueta": "Cabina / tapizado",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"BUENO",
"REGULAR",
"MALO"
],
"unidad": ""
},
{
"clave": "funciona",
"etiqueta": "Funcionamiento",
"seccion": "Estado de uso",
"tipo": "opcion",
"opciones": [
"OPERATIVO",
"OPERATIVO CON FALLAS",
"INOPERATIVO"
],
"unidad": ""
},
{
"clave": "fecha_adq",
"etiqueta": "Fecha de adquisición",
"seccion": "Datos para el revalúo técnico",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "valor_adq",
"etiqueta": "Valor de adquisición",
"seccion": "Datos para el revalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "Bs"
},
{
"clave": "vida_util",
"etiqueta": "Vida útil total",
"seccion": "Datos para el revalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "años"
},
{
"clave": "vida_restante",
"etiqueta": "Vida útil restante estimada",
"seccion": "Datos para el revalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "años"
},
{
"clave": "valor_mercado",
"etiqueta": "Valor de mercado referencial",
"seccion": "Datos para el revalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "Bs"
},
{
"clave": "valor_residual",
"etiqueta": "Valor residual estimado",
"seccion": "Datos para el revalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "Bs"
},
{
"clave": "equipamiento",
"etiqueta": "Accesorios y equipamiento",
"seccion": "Observaciones del evaluador",
"tipo": "largo",
"opciones": [],
"unidad": ""
},
{
"clave": "obs_eval",
"etiqueta": "Observaciones técnicas",
"seccion": "Observaciones del evaluador",
"tipo": "largo",
"opciones": [],
"unidad": ""
}
],
"INMUEBLE": [
{
"clave": "tipo_inmueble",
"etiqueta": "Tipo de inmueble",
"seccion": "Identificación del inmueble",
"tipo": "opcion",
"opciones": [
"EDIFICIO",
"CASA",
"UNIDAD EDUCATIVA",
"ESTABLECIMIENTO DE SALUD",
"MÓDULO POLICIAL",
"TERRENO",
"OTRO"
],
"unidad": ""
},
{
"clave": "folio_real",
"etiqueta": "Folio real / matrícula",
"seccion": "Identificación del inmueble",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "cod_catastral",
"etiqueta": "Código catastral",
"seccion": "Identificación del inmueble",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "uso_actual",
"etiqueta": "Uso actual",
"seccion": "Identificación del inmueble",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "colindancias",
"etiqueta": "Colindancias",
"seccion": "Identificación del inmueble",
"tipo": "largo",
"opciones": [],
"unidad": ""
},
{
"clave": "sup_terreno",
"etiqueta": "Superficie del terreno",
"seccion": "Superficies y construcción",
"tipo": "numero",
"opciones": [],
"unidad": "m²"
},
{
"clave": "sup_construida",
"etiqueta": "Superficie construida",
"seccion": "Superficies y construcción",
"tipo": "numero",
"opciones": [],
"unidad": "m²"
},
{
"clave": "pisos",
"etiqueta": "N.º de pisos",
"seccion": "Superficies y construcción",
"tipo": "numero",
"opciones": [],
"unidad": ""
},
{
"clave": "anio_construccion",
"etiqueta": "Año de construcción",
"seccion": "Superficies y construcción",
"tipo": "numero",
"opciones": [],
"unidad": ""
},
{
"clave": "estructura",
"etiqueta": "Estructura",
"seccion": "Superficies y construcción",
"tipo": "opcion",
"opciones": [
"HORMIGÓN ARMADO",
"LADRILLO",
"ADOBE",
"MADERA",
"METÁLICA",
"MIXTA",
"OTRA"
],
"unidad": ""
},
{
"clave": "muros",
"etiqueta": "Muros",
"seccion": "Superficies y construcción",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "cubierta",
"etiqueta": "Cubierta / techo",
"seccion": "Superficies y construcción",
"tipo": "opcion",
"opciones": [
"CALAMINA",
"TEJA",
"LOSA",
"PAJA",
"OTRA"
],
"unidad": ""
},
{
"clave": "pisos_mat",
"etiqueta": "Material de pisos",
"seccion": "Superficies y construcción",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "carpinteria",
"etiqueta": "Carpintería (puertas y ventanas)",
"seccion": "Superficies y construcción",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "agua",
"etiqueta": "Agua potable",
"seccion": "Servicios básicos",
"tipo": "opcion",
"opciones": [
"SI",
"NO"
],
"unidad": ""
},
{
"clave": "luz",
"etiqueta": "Energía eléctrica",
"seccion": "Servicios básicos",
"tipo": "opcion",
"opciones": [
"SI",
"NO"
],
"unidad": ""
},
{
"clave": "alcantarillado",
"etiqueta": "Alcantarillado / pozo séptico",
"seccion": "Servicios básicos",
"tipo": "opcion",
"opciones": [
"SI",
"NO"
],
"unidad": ""
},
{
"clave": "gas",
"etiqueta": "Gas",
"seccion": "Servicios básicos",
"tipo": "opcion",
"opciones": [
"SI",
"NO"
],
"unidad": ""
},
{
"clave": "internet",
"etiqueta": "Internet / telefonía",
"seccion": "Servicios básicos",
"tipo": "opcion",
"opciones": [
"SI",
"NO"
],
"unidad": ""
},
{
"clave": "est_conserv",
"etiqueta": "Estado de conservación",
"seccion": "Estado de conservación",
"tipo": "opcion",
"opciones": [
"BUENO",
"REGULAR",
"MALO",
"RUINOSO"
],
"unidad": ""
},
{
"clave": "patologias",
"etiqueta": "Patologías observadas (humedad, fisuras…)",
"seccion": "Estado de conservación",
"tipo": "largo",
"opciones": [],
"unidad": ""
},
{
"clave": "fecha_adq",
"etiqueta": "Fecha de adquisición / construcción",
"seccion": "Datos para el avalúo técnico",
"tipo": "texto",
"opciones": [],
"unidad": ""
},
{
"clave": "valor_adq",
"etiqueta": "Valor de adquisición",
"seccion": "Datos para el avalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "Bs"
},
{
"clave": "valor_catastral",
"etiqueta": "Valor catastral",
"seccion": "Datos para el avalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "Bs"
},
{
"clave": "valor_mercado",
"etiqueta": "Valor de mercado referencial",
"seccion": "Datos para el avalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "Bs"
},
{
"clave": "vida_restante",
"etiqueta": "Vida útil restante estimada",
"seccion": "Datos para el avalúo técnico",
"tipo": "numero",
"opciones": [],
"unidad": "años"
},
{
"clave": "obs_eval",
"etiqueta": "Observaciones técnicas",
"seccion": "Observaciones del evaluador",
"tipo": "largo",
"opciones": [],
"unidad": ""
}
]
};
export const FOTOS = {
  VEHICULO: ['Frente', 'Posterior', 'Lateral derecho', 'Lateral izquierdo'],
  INMUEBLE: ['Fachada principal', 'Lateral / interior', 'Cubierta', 'Detalle / servicios'],
  GENERAL: ['Foto general', 'Detalle', 'Otra vista', 'Placa / serie'],
};
export const SLOTS = {
  GENERAL: ['foto_1', 'foto_2', 'foto_3', 'foto_serie'],
  VEHICULO: ['foto_1', 'foto_2', 'foto_3', 'foto_4'],
  INMUEBLE: ['foto_1', 'foto_2', 'foto_3', 'foto_4'],
};
export const TITULO_FICHA = {
  VEHICULO: 'FICHA TÉCNICA DE VEHÍCULO PARA REVALÚO TÉCNICO',
  INMUEBLE: 'FICHA TÉCNICA DE INMUEBLE PARA AVALÚO TÉCNICO',
  GENERAL: 'FICHA DE ACTIVO FIJO',
};
