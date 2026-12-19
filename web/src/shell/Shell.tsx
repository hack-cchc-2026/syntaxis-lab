import type { Me } from '@syntaxis/shared'
import { Database, FileSpreadsheet, HardHat, House, LoaderCircle, LogOut, Ruler } from 'lucide-react'
import { type ReactNode, useEffect, useId } from 'react'

import { EditorBmp } from '../bmp/EditorBmp'
import { PantallaEdp } from '../edp/PantallaEdp'
import { PantallaTurno } from '../terreno/PantallaTurno'
import { puede } from '../lib/permisos'
import { href, useRuta } from '../lib/ruta'
import { PantallaMantenedores } from '../maestros/PantallaMantenedores'
import { Inicio } from '../inicio/PantallaInicio'
import { foco } from '../ui/clases'
import { Aviso } from '../ui/componentes'

interface Props {
  me: Me
  cambiando: boolean
  onCambiarProyecto: (proyectoId: number) => void
  onCerrarSesion: () => void
}

interface Seccion {
  id: string
  titulo: string
  icono: ReactNode
  visible: boolean
  /** Pantalla que muestra, si no se deduce del id (Mi turno es la portada del capataz). */
  pantalla?: 'turno'
}

// App shell: encabezado con proyecto y sesión, navegación según los permisos de /me y la
// pantalla de la ruta (#/mantenedores/contratos, #/bmp/12). Parte de add-web-design-system 2.2.
export function Shell({ me, cambiando, onCambiarProyecto, onCerrarSesion }: Props) {
  const ruta = useRuta()
  const idSelector = useId()
  // El capataz no ve nada del estado de pago, ni siquiera en el nombre (RF-ROL-07).
  const soloCapataz = me.roles.length > 0 && me.roles.every((r) => r === 'capataz')
  const marca = soloCapataz ? 'Rito · Obra' : 'EDP 0 HH'
  const proyectoId = me.proyecto_activo
  // El capataz entra directo a informar: su portada es Mi turno y no tiene otra "Inicio".
  const portadaTurno = soloCapataz && puede(me, 'reportes', 'crear')

  const secciones: Seccion[] = [
    {
      id: '',
      titulo: 'Inicio',
      icono: <House aria-hidden className="size-4" />,
      visible: !portadaTurno,
    },
    {
      id: portadaTurno ? '' : 'turno',
      pantalla: 'turno',
      titulo: 'Mi turno',
      icono: <HardHat aria-hidden className="size-4" />,
      visible: puede(me, 'reportes', 'crear'),
    },
    {
      id: 'mantenedores',
      titulo: 'Mantenedores',
      icono: <Database aria-hidden className="size-4" />,
      visible: puede(me, 'mantenedores', 'ver'),
    },
    {
      id: 'edp',
      titulo: 'Estado de pago',
      icono: <FileSpreadsheet aria-hidden className="size-4" />,
      visible: puede(me, 'edp', 'ver'),
    },
    {
      id: 'bmp',
      titulo: 'Medición y pago (BMP)',
      icono: <Ruler aria-hidden className="size-4" />,
      visible: puede(me, 'bmp', 'ver'),
    },
  ]
  const [, seccion = '', detalle] = ruta.split('/')
  // Solo se buscan las secciones visibles: si el rol no tiene la sección, no se nombra (RF-ROL-07).
  const actual = secciones.find((s) => s.visible && s.id === seccion)
  const noDisponible = seccion !== '' && !actual

  useEffect(() => {
    document.title = actual && (actual.id || actual.pantalla) ? `${actual.titulo} · ${marca}` : marca
  }, [actual, marca])

  let contenido: ReactNode
  if (noDisponible) {
    contenido = (
      <Aviso
        tipo="info"
        accion={
          <a href={href('/')} className={`font-medium text-primary underline ${foco}`}>
            Ir al inicio
          </a>
        }
      >
        Esta sección no está disponible para tu rol.
      </Aviso>
    )
  } else if (proyectoId && actual?.pantalla === 'turno') {
    contenido = (
      <PantallaTurno key={`${me.persona.id}-${proyectoId}`} proyectoId={proyectoId} personaId={me.persona.id} />
    )
  } else if (!proyectoId || !actual || actual.id === '') {
    contenido = <Inicio me={me} />
  } else if (actual.id === 'edp') {
    contenido = <PantallaEdp key={proyectoId} me={me} proyectoId={proyectoId} />
  } else if (actual.id === 'mantenedores') {
    contenido = <PantallaMantenedores me={me} proyectoId={proyectoId} entidad={detalle} />
  } else {
    contenido = (
      <EditorBmp key={proyectoId} me={me} proyectoId={proyectoId} partidaId={detalle ? Number(detalle) : null} />
    )
  }

  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <header className="flex flex-wrap items-center gap-4 border-b border-nav-line bg-nav px-4 py-2 text-nav-ink sm:px-6">
        <a
          href={href('/')}
          className="rounded-sm font-condensed text-xl font-bold focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-inverse"
        >
          {marca}
        </a>

        {me.proyectos.length > 0 && (
          <div className="flex items-center gap-2">
            <label htmlFor={idSelector} className="text-sm text-nav-ink-2">
              Proyecto
            </label>
            <select
              id={idSelector}
              value={proyectoId ?? ''}
              disabled={cambiando}
              onChange={(e) => onCambiarProyecto(Number(e.target.value))}
              className="h-11 rounded-md border border-nav-line bg-nav-2 px-2 text-nav-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-focus-inverse sm:h-9"
            >
              {me.proyectos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.codigo} · {p.nombre}
                </option>
              ))}
            </select>
            {cambiando && (
              <span role="status" className="flex items-center">
                <LoaderCircle aria-hidden className="size-4 animate-spin" />
                <span className="sr-only">Cambiando de proyecto</span>
              </span>
            )}
          </div>
        )}

        <div className="ml-auto flex items-center gap-3">
          <p className="text-sm text-nav-ink-2">{me.persona.nombre}</p>
          <button
            type="button"
            onClick={onCerrarSesion}
            className="flex h-11 items-center gap-2 rounded-md border border-nav-line px-3 text-sm font-medium text-nav-ink hover:bg-nav-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-inverse sm:h-9"
          >
            <LogOut aria-hidden className="size-4" />
            Cerrar sesión
          </button>
        </div>
      </header>

      <div className="flex flex-1 flex-col md:flex-row">
        <nav
          aria-label="Secciones"
          className="border-b border-nav-line bg-nav md:w-56 md:shrink-0 md:border-r md:border-b-0"
        >
          <ul className="flex gap-1 overflow-x-auto p-2 md:flex-col">
            {secciones
              .filter((s) => s.visible)
              .map((s) => {
                const activa = (actual?.id ?? '') === s.id
                return (
                  <li key={s.id || 'inicio'}>
                    <a
                      href={href(`/${s.id}`)}
                      aria-current={activa ? 'page' : undefined}
                      className={`flex min-h-11 items-center gap-2 rounded-md px-3 text-sm whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-focus-inverse md:min-h-9 ${
                        activa
                          ? 'bg-nav-2 font-medium text-nav-ink'
                          : 'text-nav-ink-2 hover:bg-nav-2 hover:text-nav-ink'
                      }`}
                    >
                      {s.icono}
                      {s.titulo}
                    </a>
                  </li>
                )
              })}
          </ul>
        </nav>
        <main className="min-w-0 flex-1 p-4 sm:p-6">{contenido}</main>
      </div>
    </div>
  )
}
