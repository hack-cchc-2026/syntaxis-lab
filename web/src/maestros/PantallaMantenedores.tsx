import type { Me } from '@syntaxis/shared'
import { useId } from 'react'

import { href } from '../lib/ruta'
import { entrada, foco } from '../ui/clases'
import { MANTENEDORES } from './config'
import { Mantenedor } from './Mantenedor'

const GRUPOS = ['Contrato', 'Terreno', 'AWP', 'Catálogos'] as const

export function PantallaMantenedores({
  me,
  proyectoId,
  entidad,
}: {
  me: Me
  proyectoId: number
  entidad: string | undefined
}) {
  const config = MANTENEDORES.find((m) => m.id === entidad) ?? MANTENEDORES[1]
  const idSelector = useId()

  return (
    <div className="flex flex-col gap-6 lg:flex-row">
      <nav aria-label="Mantenedores" className="lg:w-56 lg:shrink-0">
        <div className="flex flex-col gap-1 lg:hidden">
          <label htmlFor={idSelector} className="text-sm font-medium">
            Mantenedor
          </label>
          <select
            id={idSelector}
            value={config.id}
            onChange={(e) => (window.location.hash = `/mantenedores/${e.target.value}`)}
            className={entrada}
          >
            {MANTENEDORES.map((m) => (
              <option key={m.id} value={m.id}>
                {m.grupo} · {m.titulo}
              </option>
            ))}
          </select>
        </div>
        <div className="hidden flex-col gap-4 lg:flex">
          {GRUPOS.map((grupo) => (
            <div key={grupo}>
              <h2 className="px-2 text-xs font-semibold tracking-wide text-ink-3 uppercase">{grupo}</h2>
              <ul className="mt-1 flex flex-col">
                {MANTENEDORES.filter((m) => m.grupo === grupo).map((m) => (
                  <li key={m.id}>
                    <a
                      href={href(`/mantenedores/${m.id}`)}
                      aria-current={m.id === config.id ? 'page' : undefined}
                      className={`block rounded-md px-2 py-1.5 text-sm ${foco} ${
                        m.id === config.id
                          ? 'bg-primary-soft font-medium text-primary-strong'
                          : 'text-ink-2 hover:bg-surface hover:text-ink'
                      }`}
                    >
                      {m.titulo}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </nav>
      <div className="min-w-0 flex-1">
        <Mantenedor key={`${config.id}-${proyectoId}`} config={config} me={me} proyectoId={proyectoId} />
      </div>
    </div>
  )
}
