import { NOMBRE_ACCION, NOMBRE_MODULO, NOMBRE_ROL, type Me } from '@syntaxis/shared'

/** Inicio: rol en el proyecto activo y módulos que permite (GET /me). */
export function Inicio({ me }: { me: Me }) {
  const activo = me.proyectos.find((p) => p.id === me.proyecto_activo)
  const roles = me.roles.map((r) => NOMBRE_ROL[r]).join(' y ')

  if (!activo) {
    return (
      <section className="mx-auto max-w-4xl rounded-md border border-line bg-surface p-6">
        <h1 className="font-condensed text-xl font-semibold">Sin proyectos asignados</h1>
        <p className="mt-2 text-ink-2">
          Todavía no tienes un rol en ningún proyecto. Pide acceso al administrador.
        </p>
      </section>
    )
  }

  return (
    <section className="mx-auto max-w-4xl">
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
    </section>
  )
}
