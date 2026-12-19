import { useEffect, useState } from 'react'

/** Ruta de la app en el hash (#/mantenedores/contratos): no requiere configurar el servidor. */
export function useRuta(): string {
  const [ruta, setRuta] = useState(leer)
  useEffect(() => {
    const alCambiar = () => setRuta(leer())
    window.addEventListener('hashchange', alCambiar)
    return () => window.removeEventListener('hashchange', alCambiar)
  }, [])
  return ruta
}

function leer(): string {
  return window.location.hash.replace(/^#/, '') || '/'
}

export function href(ruta: string): string {
  return `#${ruta}`
}
