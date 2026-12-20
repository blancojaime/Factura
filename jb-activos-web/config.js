// ─────────────────────────────────────────────────────────────────────────────
// Conexión con el servidor en línea (Supabase). Ver MANUAL_APLICACION_WEB.
// · Si deja estos dos valores VACÍOS la aplicación funciona en MODO DEMO
//   (todo se guarda solo en el navegador de este equipo, sin servidor).
// · Si los completa, la aplicación trabaja EN LÍNEA con varios usuarios.
// La «anon key» es pública por diseño: la seguridad la dan las reglas (RLS) de schema.sql.
// NUNCA escriba aquí la «service_role key».
// ─────────────────────────────────────────────────────────────────────────────
export const CONFIG_WEB = {
  SUPABASE_URL: '',       // ej.: 'https://abcdxyz.supabase.co'
  SUPABASE_ANON_KEY: '',  // clave «anon public» del proyecto
  EMAIL_DOMINIO: 'gmail.com', // dominio REAL usado internamente (usuario@dominio); no se envía ningún correo. No lo cambie una vez creados los usuarios.
};
