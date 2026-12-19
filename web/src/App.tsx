import { MENSAJE_SIN_ACCESO, type Me } from '@syntaxis/shared'
import { LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'

import { PantallaIngreso } from './ingreso/PantallaIngreso'
import { PantallaInicio } from './inicio/PantallaInicio'
import { ErrorApi, apiGet } from './lib/api'
import { useSesion } from './lib/sesion'
import { supabase } from './lib/supabase'

const CLAVE_PROYECTO = 'edp.proyecto-activo'

function proyectoGuardado(): number | null {
  const valor = Number(localStorage.getItem(CLAVE_PROYECTO))
  return Number.isInteger(valor) && valor > 0 ? valor : null
}

/** GET /me en el proyecto pedido; si ya no tiene acceso a ese proyecto, en el primero. */
async function cargarMe(proyecto: number | null, signal: AbortSignal): Promise<Me> {
  if (proyecto !== null) {
    try {
      return await apiGet<Me>(`/me?proyecto_id=${proyecto}`, signal)
    } catch (error) {
      if (!(error instanceof ErrorApi && error.status === 404)) throw error
    }
  }
  return apiGet<Me>('/me', signal)
}

interface DatosUsuario {
  userId: string
  me: Me | null
  error: string | null
}

export default function App() {
  const sesion = useSesion()
  const userId = sesion.tipo === 'activa' ? sesion.sesion.user.id : null
  const [datos, setDatos] = useState<DatosUsuario | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const [proyectoPedido, setProyectoPedido] = useState<number | null>(proyectoGuardado)
  const [intento, setIntento] = useState(0)

  useEffect(() => {
    if (!userId) return
    const control = new AbortController()
    cargarMe(proyectoPedido, control.signal).then(
      (me) => {
        if (me.proyecto_activo) localStorage.setItem(CLAVE_PROYECTO, String(me.proyecto_activo))
        setAviso(null)
        setDatos({ userId, me, error: null })
        // Si el proyecto pedido ya no está disponible, la API eligió otro.
        if (me.proyecto_activo !== proyectoPedido) setProyectoPedido(me.proyecto_activo)
      },
      async (error: unknown) => {
        if (control.signal.aborted) return
        if (error instanceof ErrorApi && error.codigo === 'sin_acceso') {
          // Registro cerrado (RF-AUT-04): se informa y no queda sesión abierta.
          setAviso(MENSAJE_SIN_ACCESO)
          await supabase?.auth.signOut({ scope: 'local' })
          return
        }
        setDatos({
          userId,
          me: null,
          error: 'No pudimos cargar tus proyectos. Revisa que la API esté arriba e intenta de nuevo.',
        })
      },
    )
    return () => control.abort()
  }, [userId, proyectoPedido, intento])

  async function cerrarSesion() {
    setAviso(null)
    await supabase?.auth.signOut()
  }

  if (sesion.tipo === 'cargando') return <Cargando texto="Revisando tu sesión…" />
  if (sesion.tipo === 'anonima') return <PantallaIngreso aviso={aviso} />

  const actuales = datos?.userId === userId ? datos : null
  if (!actuales) return <Cargando texto="Cargando tus proyectos…" />
  if (!actuales.me) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas p-6">
        <div role="alert" className="max-w-md rounded-md border border-danger bg-danger-soft p-4 text-danger">
          <p>{actuales.error}</p>
          <div className="mt-3 flex gap-3">
            <button
              type="button"
              onClick={() => setIntento((n) => n + 1)}
              className="h-9 rounded-md bg-primary px-3 font-medium text-on-primary hover:bg-primary-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
            >
              Reintentar
            </button>
            <button
              type="button"
              onClick={cerrarSesion}
              className="h-9 rounded-md border border-line-strong bg-surface px-3 font-medium text-ink hover:bg-canvas focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
            >
              Cerrar sesión
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <PantallaInicio
      me={actuales.me}
      cambiando={proyectoPedido !== null && proyectoPedido !== actuales.me.proyecto_activo}
      onCambiarProyecto={setProyectoPedido}
      onCerrarSesion={cerrarSesion}
    />
  )
}

function Cargando({ texto }: { texto: string }) {
  return (
    <div role="status" className="flex min-h-screen items-center justify-center gap-2 bg-canvas text-ink-2">
      <LoaderCircle aria-hidden className="size-5 animate-spin" />
      {texto}
    </div>
  )
}
