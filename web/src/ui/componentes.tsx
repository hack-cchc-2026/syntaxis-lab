import { CircleAlert, LoaderCircle, X } from 'lucide-react'
import { type ReactNode, useEffect, useId, useRef } from 'react'
import { createPortal } from 'react-dom'

import { botonPeligroSolido, botonPrimario, botonSecundario, foco } from './clases'

export function Cargando({ texto = 'Cargando…' }: { texto?: string }) {
  return (
    <p role="status" className="flex items-center gap-2 py-6 text-ink-2">
      <LoaderCircle aria-hidden className="size-5 animate-spin" />
      {texto}
    </p>
  )
}

export function Aviso({
  children,
  tipo = 'error',
  accion,
}: {
  children: ReactNode
  tipo?: 'error' | 'exito' | 'info'
  accion?: ReactNode
}) {
  const estilos = {
    error: 'border-danger bg-danger-soft text-danger',
    exito: 'border-success bg-success-soft text-success',
    info: 'border-line bg-primary-soft text-ink',
  }[tipo]
  return (
    <div
      role={tipo === 'error' ? 'alert' : 'status'}
      className={`flex flex-wrap items-center gap-3 rounded-md border p-3 ${estilos}`}
    >
      {tipo === 'error' && <CircleAlert aria-hidden className="size-4 shrink-0" />}
      <p className="flex-1">{children}</p>
      {accion}
    </div>
  )
}

export function Chip({ children, tono = 'neutro' }: { children: ReactNode; tono?: 'neutro' | 'alerta' | 'exito' }) {
  const estilos =
    tono === 'alerta'
      ? 'border-warning bg-accent-soft text-warning'
      : tono === 'exito'
        ? 'border-success bg-success-soft text-success'
        : 'border-line bg-surface-disabled text-ink-2'
  return (
    <span className={`inline-flex items-center rounded-sm border px-1.5 text-xs font-medium ${estilos}`}>
      {children}
    </span>
  )
}

/** Campo con etiqueta, ayuda y error asociados (aria-describedby / aria-invalid). */
export function Campo({
  etiqueta,
  error,
  ayuda,
  obligatorio,
  children,
}: {
  etiqueta: string
  error?: string
  ayuda?: string
  obligatorio?: boolean
  children: (props: PropsCampo) => ReactNode
}) {
  const id = useId()
  const idAyuda = `${id}-ayuda`
  const idError = `${id}-error`
  const descritoPor = [error ? idError : null, ayuda ? idAyuda : null].filter(Boolean).join(' ')
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-sm font-medium text-ink">
        {etiqueta}
        {obligatorio && (
          <span className="text-ink-3" aria-hidden>
            {' '}
            *
          </span>
        )}
      </label>
      {children({
        id,
        'aria-required': obligatorio ? true : undefined,
        'aria-invalid': error ? true : undefined,
        'aria-describedby': descritoPor || undefined,
      })}
      {ayuda && (
        <p id={idAyuda} className="text-xs text-ink-3">
          {ayuda}
        </p>
      )}
      {error && (
        <p id={idError} className="text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  )
}

export interface PropsCampo {
  id: string
  'aria-required'?: true
  'aria-invalid'?: true
  'aria-describedby'?: string
}

/**
 * Panel lateral modal para crear o editar; Esc o la X lo cierran. Se monta sobre el body y deja
 * inerte el resto de la app, así el foco no se va detrás del panel; al cerrar vuelve a donde estaba.
 */
export function PanelLateral({
  titulo,
  onCerrar,
  children,
  pie,
}: {
  titulo: string
  onCerrar: () => void
  children: ReactNode
  pie?: ReactNode
}) {
  const idTitulo = useId()
  const ref = useRef<HTMLElement>(null)

  const cerrar = useRef(onCerrar)
  useEffect(() => {
    cerrar.current = onCerrar
  }, [onCerrar])

  useEffect(() => {
    const anterior = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const app = document.getElementById('root')
    app?.setAttribute('inert', '')
    const primero = ref.current?.querySelector<HTMLElement>(
      'input:not([type=hidden]), select, textarea, [tabindex="0"], button',
    )
    primero?.focus()
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !e.defaultPrevented) cerrar.current()
    }
    window.addEventListener('keydown', alTeclear)
    return () => {
      window.removeEventListener('keydown', alTeclear)
      app?.removeAttribute('inert')
      if (anterior?.isConnected) anterior.focus()
    }
  }, [])

  return createPortal(
    <>
      <div aria-hidden className="fixed inset-0 z-20 bg-ink/40" />
      <aside
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        className="fixed inset-y-0 right-0 z-20 flex w-full max-w-md flex-col border-l border-line-strong bg-surface shadow-lg"
      >
        <header className="flex items-center gap-3 border-b border-line px-5 py-3">
          <h2 id={idTitulo} className="flex-1 font-condensed text-lg font-semibold">
            {titulo}
          </h2>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar"
            className={`flex size-11 items-center justify-center rounded-md text-ink-2 hover:bg-canvas sm:size-9 ${foco}`}
          >
            <X aria-hidden className="size-5" />
          </button>
        </header>
        <div className="flex-1 overflow-y-auto px-5 py-4">{children}</div>
        {pie && <footer className="flex flex-wrap gap-3 border-t border-line px-5 py-3">{pie}</footer>}
      </aside>
    </>,
    document.body,
  )
}

/** Confirmación con el foco en la acción segura (Cancelar). */
export function Confirmar({
  titulo,
  mensaje,
  textoConfirmar,
  textoOcupado = 'Procesando…',
  peligro,
  ocupado,
  onConfirmar,
  onCancelar,
}: {
  titulo: string
  mensaje: string
  textoConfirmar: string
  textoOcupado?: string
  peligro?: boolean
  ocupado?: boolean
  onConfirmar: () => void
  onCancelar: () => void
}) {
  const idTitulo = useId()
  const idMensaje = useId()
  const cancelar = useRef<HTMLButtonElement>(null)
  useEffect(() => cancelar.current?.focus(), [])
  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-ink/40 p-4">
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        aria-describedby={idMensaje}
        onKeyDown={(e) => {
          if (e.key !== 'Escape') return
          // Solo cierra la confirmación, no el panel que está debajo.
          e.preventDefault()
          e.stopPropagation()
          onCancelar()
        }}
        className="w-full max-w-sm rounded-md border border-line-strong bg-surface p-5"
      >
        <h2 id={idTitulo} className="font-condensed text-lg font-semibold">
          {titulo}
        </h2>
        <p id={idMensaje} className="mt-2 text-ink-2">
          {mensaje}
        </p>
        <div className="mt-5 flex justify-end gap-3">
          <button ref={cancelar} type="button" onClick={onCancelar} className={botonSecundario}>
            Cancelar
          </button>
          <button
            type="button"
            disabled={ocupado}
            onClick={onConfirmar}
            className={peligro ? botonPeligroSolido : botonPrimario}
          >
            {ocupado ? textoOcupado : textoConfirmar}
          </button>
        </div>
      </div>
    </div>
  )
}
