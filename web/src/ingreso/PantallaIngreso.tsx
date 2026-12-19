import { CircleAlert, Eye, EyeOff, LoaderCircle } from 'lucide-react'
import { useEffect, useId, useState, type FormEvent } from 'react'

import { supabase } from '../lib/supabase'

const CLAVE_MINIMA = 8

const CLASE_CAMPO =
  'h-10 w-full rounded-md border border-line-strong bg-surface px-3 text-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-focus aria-invalid:border-danger'

interface Props {
  /** Mensaje que deja la app al rechazar una cuenta (por ejemplo, sin acceso). */
  aviso?: string | null
}

// Ingreso con Google o con correo y clave, sin segundo factor (RF-AUT-01 a RF-AUT-03).
export function PantallaIngreso({ aviso }: Props) {
  const idCorreo = useId()
  const idClave = useId()
  const idMensaje = useId()
  const idAyudaClave = useId()
  const [correo, setCorreo] = useState('')
  const [clave, setClave] = useState('')
  const [verClave, setVerClave] = useState(false)
  const [enviando, setEnviando] = useState<'correo' | 'google' | null>(null)
  const [error, setError] = useState<string | null>(null)

  const mensaje = error ?? aviso ?? null

  useEffect(() => {
    document.title = 'Ingresar · EDP 0 HH'
  }, [])

  async function ingresarConCorreo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!supabase) return
    setError(null)
    setEnviando('correo')
    const { error: fallo } = await supabase.auth.signInWithPassword({
      email: correo.trim(),
      password: clave,
    })
    setEnviando(null)
    if (fallo) {
      // No revela si falló el correo o la clave.
      setError(
        fallo.status === 400 || fallo.status === 401 || fallo.code === 'invalid_credentials'
          ? 'Correo o clave incorrectos'
          : 'No pudimos conectar. Intenta de nuevo en un momento.',
      )
    }
  }

  async function ingresarConGoogle() {
    if (!supabase) return
    setError(null)
    setEnviando('google')
    const { error: fallo } = await supabase.auth.signInWithOAuth({
      provider: 'google',
      options: { redirectTo: window.location.origin },
    })
    if (fallo) {
      setEnviando(null)
      setError('No pudimos abrir el ingreso con Google. Intenta de nuevo.')
    }
  }

  return (
    <div className="flex min-h-screen bg-canvas">
      <aside className="hidden w-96 shrink-0 flex-col justify-between bg-nav p-10 text-nav-ink lg:flex">
        <div>
          <p className="font-condensed text-3xl font-bold">EDP 0 HH</p>
          <p className="mt-4 text-lg text-nav-ink-2">
            Confeccionar un estado de pago cuesta 0 HH. Las personas solo revisan.
          </p>
        </div>
        <p className="text-sm text-nav-ink-2">Syntaxis Lab · Hack CChC 2026</p>
      </aside>

      <main className="flex flex-1 items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <p className="font-condensed text-2xl font-bold lg:hidden">EDP 0 HH</p>
          <h1 className="mt-2 font-condensed text-xl font-semibold lg:mt-0">Ingresar</h1>
          <p className="mt-1 text-ink-2">Usa la cuenta con la que te invitaron al proyecto.</p>

          {!supabase && (
            <p role="alert" className="mt-6 rounded-md border border-danger bg-danger-soft p-3 text-danger">
              {import.meta.env.DEV ? (
                <>
                  Falta configurar Supabase: copia <span className="font-mono">web/.env.example</span> a{' '}
                  <span className="font-mono">web/.env.local</span> y completa la URL y la publishable key.
                </>
              ) : (
                'El ingreso no está disponible por ahora. Intenta más tarde.'
              )}
            </p>
          )}

          {mensaje && (
            <p
              id={idMensaje}
              role="alert"
              className="mt-6 flex gap-2 rounded-md border border-danger bg-danger-soft p-3 text-danger"
            >
              <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
              <span>{mensaje}</span>
            </p>
          )}

          <button
            type="button"
            onClick={ingresarConGoogle}
            disabled={!supabase || enviando !== null}
            className="mt-6 flex h-11 w-full items-center justify-center gap-2 rounded-md border border-line-strong bg-surface font-medium text-ink hover:bg-canvas focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus disabled:cursor-not-allowed disabled:bg-surface-disabled disabled:text-ink-disabled sm:h-10"
          >
            {enviando === 'google' && <LoaderCircle aria-hidden className="size-4 animate-spin" />}
            Continuar con Google
          </button>

          <div className="my-6 flex items-center gap-3 text-sm text-ink-3">
            <span className="h-px flex-1 bg-line" />o con tu correo
            <span className="h-px flex-1 bg-line" />
          </div>

          <form onSubmit={ingresarConCorreo} className="flex flex-col gap-4">
            <div className="flex flex-col gap-1">
              <label htmlFor={idCorreo} className="text-sm font-medium text-ink-2">
                Correo
              </label>
              <input
                id={idCorreo}
                type="email"
                required
                autoComplete="email"
                value={correo}
                onChange={(e) => setCorreo(e.target.value)}
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? idMensaje : undefined}
                className={CLASE_CAMPO}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor={idClave} className="text-sm font-medium text-ink-2">
                Clave
              </label>
              <div className="relative">
                <input
                  id={idClave}
                  type={verClave ? 'text' : 'password'}
                  required
                  minLength={CLAVE_MINIMA}
                  autoComplete="current-password"
                  value={clave}
                  onChange={(e) => setClave(e.target.value)}
                  aria-invalid={error ? true : undefined}
                  aria-describedby={error ? `${idMensaje} ${idAyudaClave}` : idAyudaClave}
                  className={`${CLASE_CAMPO} pr-11`}
                />
                <button
                  type="button"
                  onClick={() => setVerClave((v) => !v)}
                  aria-label={verClave ? 'Ocultar clave' : 'Mostrar clave'}
                  aria-pressed={verClave}
                  className="absolute inset-y-0 right-0 flex w-10 items-center justify-center rounded-md text-ink-3 hover:text-ink focus-visible:outline-2 focus-visible:outline-focus"
                >
                  {verClave ? <EyeOff aria-hidden className="size-4" /> : <Eye aria-hidden className="size-4" />}
                </button>
              </div>
              <p id={idAyudaClave} className="text-sm text-ink-3">
                Mínimo {CLAVE_MINIMA} caracteres.
              </p>
            </div>
            <button
              type="submit"
              disabled={!supabase || enviando !== null}
              className="flex h-11 items-center justify-center gap-2 rounded-md bg-primary font-medium text-on-primary hover:bg-primary-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus disabled:cursor-not-allowed disabled:bg-surface-disabled disabled:text-ink-disabled sm:h-10"
            >
              {enviando === 'correo' && <LoaderCircle aria-hidden className="size-4 animate-spin" />}
              {enviando === 'correo' ? 'Ingresando…' : 'Ingresar'}
            </button>
          </form>
        </div>
      </main>
    </div>
  )
}
