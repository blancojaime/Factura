import { Store } from 'lucide-react'

// Pantalla temporal de la Fase 1: solo confirma que Tailwind, íconos y PWA funcionan.
export default function App() {
  return (
    <main className="min-h-full flex flex-col items-center justify-center gap-4 p-6 text-center">
      <Store size={64} className="text-marca" />
      <h1 className="text-3xl font-extrabold">FeriaStock</h1>
      <p>Fase 1 lista: el entorno funciona.</p>
      <button className="btn btn-primario btn-grande max-w-xs">Botón de prueba</button>
    </main>
  )
}
