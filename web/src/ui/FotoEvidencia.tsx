import { ImageOff } from 'lucide-react'
import { useEffect, useState } from 'react'

import { apiArchivo } from '../lib/api'
import { foco } from './clases'

export const miniatura = 'size-20 rounded-md border border-line bg-canvas object-cover'

/**
 * Foto de un reporte de terreno, pedida con el token de la sesión (GET /evidencia/{id}).
 * La miniatura es un enlace que abre la foto en grande para leer su sello de fecha y lugar.
 */
export function FotoEvidencia({ adjuntoId, alt }: { adjuntoId: number; alt: string }) {
  const [estado, setEstado] = useState<{
    id: number
    url: string | null
    falla: boolean
  } | null>(null)
  useEffect(() => {
    const control = new AbortController()
    let creada: string | null = null
    apiArchivo(`/evidencia/${adjuntoId}`, control.signal).then(
      (u) => {
        if (control.signal.aborted) {
          URL.revokeObjectURL(u)
          return
        }
        creada = u
        setEstado({ id: adjuntoId, url: u, falla: false })
      },
      () => {
        if (!control.signal.aborted) setEstado({ id: adjuntoId, url: null, falla: true })
      },
    )
    return () => {
      control.abort()
      if (creada) URL.revokeObjectURL(creada)
    }
  }, [adjuntoId])
  const actual = estado?.id === adjuntoId ? estado : null
  if (actual?.url) {
    return (
      <a
        href={actual.url}
        target="_blank"
        rel="noopener"
        aria-label={`Ver en grande: ${alt}`}
        className={`block rounded-md ${foco}`}
      >
        <img src={actual.url} alt={alt} className={miniatura} />
      </a>
    )
  }
  if (actual?.falla) {
    return (
      <span
        className={`${miniatura} flex flex-col items-center justify-center gap-1 p-1 text-center text-sm text-ink-3`}
      >
        <ImageOff aria-hidden className="size-5" />
        Foto no disponible
      </span>
    )
  }
  return <span className={`${miniatura} block animate-pulse motion-reduce:animate-none`} aria-hidden />
}
