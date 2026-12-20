import { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Home, Package, BookUser, Menu, ShoppingBag, Receipt, Calculator, Loader2 } from 'lucide-react'
import { AuthProvider, useAuth } from './auth/AuthContext'
import { iniciarSync } from './sync/engine'
import { Layout } from './components/Layout'
import { Login, Registro, CompletarRegistro } from './pages/Acceso'
import Fiados from './pages/Fiados'
import Vender from './pages/vendedor/Vender'
import Gastos from './pages/vendedor/Gastos'
import Cierre from './pages/vendedor/Cierre'
import Hoy from './pages/dueno/Hoy'
import Mercaderia from './pages/dueno/Mercaderia'
import ProductoForm from './pages/dueno/ProductoForm'
import Mas from './pages/dueno/Mas'
import Traspasos from './pages/dueno/Traspasos'
import Equipo from './pages/dueno/Equipo'
import Cierres from './pages/dueno/Cierres'
import Anulaciones from './pages/dueno/Anulaciones'
import Auditoria from './pages/dueno/Auditoria'
import Clave from './pages/dueno/Clave'

const TABS_DUENO = [
  { to: '/hoy', texto: 'Hoy', icono: Home }, { to: '/mercaderia', texto: 'Mercadería', icono: Package },
  { to: '/fiados', texto: 'Fiados', icono: BookUser }, { to: '/mas', texto: 'Más', icono: Menu },
]
const TABS_VENDEDOR = [
  { to: '/vender', texto: 'Vender', icono: ShoppingBag }, { to: '/gastos', texto: 'Gastos', icono: Receipt },
  { to: '/fiados', texto: 'Fiados', icono: BookUser }, { to: '/cierre', texto: 'Cierre', icono: Calculator },
]

function Cargando() { return <div className="flex h-full items-center justify-center"><Loader2 size={48} className="animate-spin text-marca" /></div> }

function Rutas() {
  const { cargando, session, perfil, salir } = useAuth()
  useEffect(() => { if (perfil?.activo) iniciarSync() }, [perfil])
  if (cargando) return <Cargando />
  if (!session) return <Routes><Route path="/registro" element={<Registro />} /><Route path="*" element={<Login />} /></Routes>
  if (!perfil) return <CompletarRegistro />
  if (!perfil.activo) return (
    <div className="mx-auto max-w-md p-6 text-center"><h1 className="mb-3 text-2xl font-extrabold">Tu acceso fue desactivado</h1><p className="mb-4">Habla con el dueño del negocio.</p><button className="btn btn-primario btn-grande" onClick={salir}>Salir</button></div>
  )
  if (perfil.rol === 'dueno') return (
    <Routes>
      <Route element={<Layout tabs={TABS_DUENO} />}>
        <Route path="/hoy" element={<Hoy />} />
        <Route path="/mercaderia" element={<Mercaderia />} />
        <Route path="/mercaderia/nuevo" element={<ProductoForm />} />
        <Route path="/mercaderia/:id" element={<ProductoForm />} />
        <Route path="/fiados" element={<Fiados />} />
        <Route path="/mas" element={<Mas />} />
        <Route path="/mas/traspasos" element={<Traspasos />} />
        <Route path="/mas/cierres" element={<Cierres />} />
        <Route path="/mas/anulaciones" element={<Anulaciones />} />
        <Route path="/mas/equipo" element={<Equipo />} />
        <Route path="/mas/auditoria" element={<Auditoria />} />
        <Route path="/mas/clave" element={<Clave />} />
        <Route path="*" element={<Navigate to="/hoy" replace />} />
      </Route>
    </Routes>
  )
  return (
    <Routes>
      <Route element={<Layout tabs={TABS_VENDEDOR} />}>
        <Route path="/vender" element={<Vender />} />
        <Route path="/gastos" element={<Gastos />} />
        <Route path="/fiados" element={<Fiados />} />
        <Route path="/cierre" element={<Cierre />} />
        <Route path="*" element={<Navigate to="/vender" replace />} />
      </Route>
    </Routes>
  )
}

export default function App() {
  return <BrowserRouter><AuthProvider><Rutas /></AuthProvider></BrowserRouter>
}
