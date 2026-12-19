import {
  NOMBRE_ACCION,
  NOMBRE_MODULO,
  NOMBRE_ROL,
  type Me,
} from '@syntaxis/shared'
import { LoaderCircle, LogOut } from 'lucide-react'
import { useEffect, useId } from 'react'

interface Props {
  me: Me
  cambiando: boolean
  onCambiarProyecto: (proyectoId: number) => void
  onCerrarSesion: () => void
}

// Inicio provisorio: muestra el rol y los módulos que permite el proyecto activo
// (GET /me). El app shell con navegación por rol llega en add-web-design-system 2.2.
export function PantallaInicio({ me, cambiando, onCambiarProyecto, onCerrarSesion }: Props) {
  const idSelector = useId()
  const activo = me.proyectos.find((p) => p.id === me.proyecto_activo)
  const roles = me.roles.map((r) => NOMBRE_ROL[r]).join(' y ')
  // El capataz no ve nada del estado de pago, ni siquiera en el nombre (RF-ROL-07).
  const soloCapataz = me.roles.length > 0 && me.roles.every((r) => r === 'capataz')
  const marca = soloCapataz ? 'Rito · Obra' : 'EDP 0 HH'

  useEffect(() => {
    document.title = marca
  }, [marca])

  return (
    <div className="min-h-screen bg-canvas">
      <header className="flex flex-wrap items-center gap-4 border-b border-line bg-surface px-6 py-3">
        <p className="font-condensed text-xl font-bold">{marca}</p>

        {me.proyectos.length > 0 && (
          <div className="flex items-center gap-2">
            <label htmlFor={idSelector} className="text-sm text-ink-2">
              Proyecto
            </label>
            <select
              id={idSelector}
              value={me.proyecto_activo ?? ''}
              disabled={cambiando}
              onChange={(e) => onCambiarProyecto(Number(e.target.value))}
              className="h-11 rounded-md border border-line-strong bg-surface px-2 text-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-focus sm:h-9"
            >
              {me.proyectos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.codigo} · {p.nombre}
                </option>
              ))}
            </select>
            {cambiando && (
              <span role="status" className="flex items-center">
                <LoaderCircle aria-hidden className="size-4 animate-spin text-ink-3" />
                <span className="sr-only">Cambiando de proyecto</span>
              </span>
            )}
          </div>
        )}

        <div className="ml-auto flex items-center gap-3">
          <p className="text-sm text-ink-2">{me.persona.nombre}</p>
          <button
            type="button"
            onClick={onCerrarSesion}
            className="flex h-11 items-center gap-2 rounded-md border border-line-strong bg-surface px-3 text-sm font-medium text-ink hover:bg-canvas focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus sm:h-9"
          >
            <LogOut aria-hidden className="size-4" />
            Cerrar sesión
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-4xl p-6">
        {activo ? (
          <>
            <h1 className="font-condensed text-2xl font-bold">{activo.nombre}</h1>
            <p className="mt-1 text-ink-2">
              Tu rol en este proyecto: <span className="font-medium text-ink">{roles}</span>
            </p>

            <h2 className="mt-8 font-condensed text-lg font-semibold">Lo que puedes hacer aquí</h2>
            {me.permisos.length === 0 ? (
              <p className="mt-3 text-ink-2">Tu rol no tiene módulos habilitados en este proyecto.</p>
            ) : (
              <ul className="mt-3 grid gap-3 sm:grid-cols-2">
                {me.permisos.map((p) => (
                  <li key={p.modulo} className="rounded-md border border-line bg-surface p-4">
                    <p className="font-medium">{NOMBRE_MODULO[p.modulo]}</p>
                    <p className="mt-1 text-sm text-ink-3">
                      Puedes {p.acciones.map((a) => NOMBRE_ACCION[a]).join(', ')}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </>
        ) : (
          <section className="rounded-md border border-line bg-surface p-6">
            <h1 className="font-condensed text-xl font-semibold">Sin proyectos asignados</h1>
            <p className="mt-2 text-ink-2">
              Todavía no tienes un rol en ningún proyecto. Pide acceso al administrador.
            </p>
          </section>
        )}
      </main>
    </div>
  )
}
