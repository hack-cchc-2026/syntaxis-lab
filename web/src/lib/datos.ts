import { useCallback, useEffect, useState } from 'react'

import { apiGet } from './api'

interface Estado<T> {
  ruta: string | null
  datos: T | null
  error: unknown
}

/** GET con estado de carga y error; `ruta` null no carga nada. */
export function useDatos<T>(ruta: string | null) {
  const [estado, setEstado] = useState<Estado<T>>({ ruta: null, datos: null, error: null })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    if (ruta === null) return
    const control = new AbortController()
    apiGet<T>(ruta, control.signal).then(
      (datos) => setEstado({ ruta, datos, error: null }),
      (error: unknown) => {
        if (!control.signal.aborted) setEstado({ ruta, datos: null, error })
      },
    )
    return () => control.abort()
  }, [ruta, version])

  const recargar = useCallback(() => setVersion((v) => v + 1), [])
  const vigente = estado.ruta === ruta
  return {
    datos: vigente ? estado.datos : null,
    error: vigente ? estado.error : null,
    cargando: ruta !== null && (!vigente || (estado.datos === null && estado.error === null)),
    recargar,
  }
}

/** Varias listas a la vez (por ejemplo, las fuentes de un formulario), por nombre. */
export function useVarias<T>(rutas: Record<string, string>) {
  const clave = JSON.stringify(rutas)
  const [estado, setEstado] = useState<{ clave: string; datos: Record<string, T> }>({
    clave: '',
    datos: {},
  })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    const pedidas = JSON.parse(clave) as Record<string, string>
    const control = new AbortController()
    Promise.all(
      Object.entries(pedidas).map(async ([nombre, ruta]) => {
        try {
          return [nombre, await apiGet<T>(ruta, control.signal)] as const
        } catch {
          return null
        }
      }),
    ).then((pares) => {
      if (control.signal.aborted) return
      const datos: Record<string, T> = {}
      for (const par of pares) if (par) datos[par[0]] = par[1]
      setEstado({ clave, datos })
    })
    return () => control.abort()
  }, [clave, version])

  const recargar = useCallback(() => setVersion((v) => v + 1), [])
  return { datos: estado.clave === clave ? estado.datos : {}, recargar }
}
