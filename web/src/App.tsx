import { useEffect, useState } from 'react'

type EstadoApi = 'revisando' | 'ok' | 'sin-conexion'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

const TEXTO_ESTADO: Record<EstadoApi, string> = {
  revisando: 'Revisando la API…',
  ok: 'API conectada',
  'sin-conexion': 'Sin conexión con la API',
}

const ESTILO_ESTADO: Record<EstadoApi, string> = {
  revisando: 'bg-primary-soft text-primary-strong',
  ok: 'bg-success-soft text-success',
  'sin-conexion': 'bg-danger-soft text-danger',
}

// Pantalla provisoria de la base del monorepo: confirma que la web carga el tema
// de la dirección A y que llega a la API. Se reemplaza por el app shell (add-web-design-system).
export default function App() {
  const [estado, setEstado] = useState<EstadoApi>('revisando')

  useEffect(() => {
    const control = new AbortController()
    fetch(`${API_URL}/health`, { signal: control.signal })
      .then((respuesta) => setEstado(respuesta.ok ? 'ok' : 'sin-conexion'))
      .catch((error: unknown) => {
        if (!(error instanceof DOMException && error.name === 'AbortError')) {
          setEstado('sin-conexion')
        }
      })
    return () => control.abort()
  }, [])

  return (
    <div className="flex min-h-screen">
      <nav aria-label="Principal" className="w-56 shrink-0 bg-nav p-4 text-nav-ink">
        <p className="font-condensed text-xl font-bold">EDP 0 HH</p>
        <p className="mt-1 text-sm text-nav-ink-2">Planta Concentradora Sur</p>
      </nav>
      <main className="flex-1 p-8">
        <h1 className="font-condensed text-2xl font-bold">Base del proyecto</h1>
        <p className="mt-2 max-w-prose text-ink-2">
          Monorepo listo: web, app Android, API y código compartido. Confeccionar un estado de
          pago cuesta 0 HH; las personas solo revisan.
        </p>
        <section className="mt-6 max-w-md rounded-md border border-line bg-surface p-4">
          <h2 className="font-condensed text-lg font-semibold">Estado de la API</h2>
          <p
            role="status"
            className={`mt-3 inline-block rounded-sm px-2 py-1 text-sm font-medium ${ESTILO_ESTADO[estado]}`}
          >
            {TEXTO_ESTADO[estado]}
          </p>
          <a
            href={`${API_URL}/docs`}
            className="mt-3 block font-mono text-sm text-primary underline hover:text-primary-strong focus-visible:outline-2 focus-visible:outline-focus"
          >
            {API_URL}/docs
          </a>
        </section>
      </main>
    </div>
  )
}
