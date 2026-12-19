import type { Session } from '@supabase/supabase-js'
import { useEffect, useState } from 'react'

import { supabase } from './supabase'

export type EstadoSesion =
  | { tipo: 'cargando' }
  | { tipo: 'anonima' }
  | { tipo: 'activa'; sesion: Session }

/** Sesión de Supabase Auth, actualizada al ingresar, refrescar o cerrar sesión. */
export function useSesion(): EstadoSesion {
  const [estado, setEstado] = useState<EstadoSesion>(
    supabase ? { tipo: 'cargando' } : { tipo: 'anonima' },
  )

  useEffect(() => {
    if (!supabase) return
    const { data } = supabase.auth.onAuthStateChange((_evento, sesion) => {
      setEstado(sesion ? { tipo: 'activa', sesion } : { tipo: 'anonima' })
    })
    return () => data.subscription.unsubscribe()
  }, [])

  return estado
}
