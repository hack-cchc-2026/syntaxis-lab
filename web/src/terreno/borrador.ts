// Borrador del reporte guardado en el teléfono: el texto y el id con que se envía.
// La clave lleva a la persona, así otro capataz que entre en el mismo equipo no ve ni envía
// un texto ajeno. El id se guarda con el texto: si la respuesta se perdió y se reenvía tras
// recargar, la API devuelve el mismo reporte en vez de crear otro.

export interface Borrador {
  texto: string
  idCliente: string
}

const clave = (personaId: number, proyectoId: number) => `rito-borrador-${personaId}-${proyectoId}`

export function leerBorrador(personaId: number, proyectoId: number): Borrador {
  try {
    const guardado = JSON.parse(
      localStorage.getItem(clave(personaId, proyectoId)) ?? 'null',
    ) as Partial<Borrador> | null
    if (guardado && typeof guardado.texto === 'string' && typeof guardado.idCliente === 'string') {
      return { texto: guardado.texto, idCliente: guardado.idCliente }
    }
  } catch {
    // Un borrador ilegible se descarta.
  }
  return { texto: '', idCliente: crypto.randomUUID() }
}

export function guardarBorrador(personaId: number, proyectoId: number, borrador: Borrador) {
  if (borrador.texto) localStorage.setItem(clave(personaId, proyectoId), JSON.stringify(borrador))
  else localStorage.removeItem(clave(personaId, proyectoId))
}
