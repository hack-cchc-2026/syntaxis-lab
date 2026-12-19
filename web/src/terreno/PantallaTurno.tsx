import {
  Camera,
  CircleAlert,
  CircleCheck,
  FileWarning,
  Images,
  LoaderCircle,
  RotateCw,
  Send,
  WifiOff,
  X,
} from 'lucide-react'
import { type FormEvent, useId, useRef, useState, useSyncExternalStore } from 'react'

import { apiFormulario, escucharEventos, erroresPorCampo, mensajeDeError } from '../lib/api'
import { useDatos } from '../lib/datos'
import { formatear } from '../lib/formato'
import { botonPrimario, botonSecundario, entrada, foco } from '../ui/clases'
import { Aviso, Cargando } from '../ui/componentes'
import { FotoEvidencia, miniatura } from '../ui/FotoEvidencia'
import { guardarBorrador, leerBorrador } from './borrador'

// Mi turno: el capataz informa el avance con texto y fotos y Rito, el agente de terreno, responde
// mostrando sus pasos (add-edp-review 2.1 y 2.3; RF-AGT-01 a RF-AGT-04). Aquí no hay montos,
// precios ni % de pago (RF-ROL-07, RF-MOV-11): la API tampoco los entrega.
// Uso en terreno: texto base de 16 px (tokens: "en terreno nada bajo 14 px") y redactor fijo abajo.

interface SubEtapa {
  orden: number
  nombre: string
  avance: number
  en_revision: boolean
}

interface Tarea {
  iwp: string
  nombre: string
  unidad: string
  cantidad: number | null
  sub_etapas: SubEtapa[]
}

interface AvanceRespuesta {
  iwp: string
  tarea: string
  sub_etapa_nombre: string
  avance_anterior: string
  avance: string
  a_revision: boolean
}

interface Resultado {
  avances: AvanceRespuesta[]
  evidencia_faltante: string[]
  causa_nombre: string | null
  alternativas: { iwp: string; tarea: string }[]
  respuestas_rapidas: string[]
}

interface Reporte {
  id: number
  estado: string
  texto: string | null
  respuesta: string | null
  recibido_en: string
  resultado: Resultado | null
  adjuntos: { id: number; tipo: string; nombre: string | null }[]
}

interface Hoy {
  fecha: string
  cuadrilla: string | null
  turno: string | null
  tareas: Tarea[]
  reportes: Reporte[]
}

type Respondido = Resultado & { mensaje: string | null }

/** Lo que se está procesando ahora: pasos en vivo hasta que llega el resultado. */
interface EnCurso {
  reporte: Reporte
  fotos: string[]
  pasos: string[]
  resultado: Respondido | null
  error: string | null
}

const MAX_FOTOS = 4
const LADO_MAXIMO = 1600
const pct = (v: number | string) => `${Math.round(Number(v) * 100)}\u00a0%`
const partesHora = new Intl.DateTimeFormat('es-CL', {
  day: '2-digit',
  month: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
  timeZone: 'America/Santiago',
})

/** "19-12 11:02", hora de la obra. */
function hora(iso: string): string {
  const p = Object.fromEntries(partesHora.formatToParts(new Date(iso)).map((x) => [x.type, x.value]))
  return `${p.day}-${p.month} ${p.hour}:${p.minute}`
}

function suscribirConexion(aviso: () => void) {
  window.addEventListener('online', aviso)
  window.addEventListener('offline', aviso)
  return () => {
    window.removeEventListener('online', aviso)
    window.removeEventListener('offline', aviso)
  }
}

/** Foto más liviana para subir con poca señal: lado mayor de 1.600 px en JPEG. */
async function reducir(archivo: File): Promise<File> {
  try {
    const imagen = await createImageBitmap(archivo)
    const escala = Math.min(1, LADO_MAXIMO / Math.max(imagen.width, imagen.height))
    const lienzo = document.createElement('canvas')
    lienzo.width = Math.round(imagen.width * escala)
    lienzo.height = Math.round(imagen.height * escala)
    lienzo.getContext('2d')?.drawImage(imagen, 0, 0, lienzo.width, lienzo.height)
    imagen.close()
    const blob = await new Promise<Blob | null>((listo) => lienzo.toBlob(listo, 'image/jpeg', 0.8))
    if (!blob) return archivo
    return new File([blob], `${archivo.name.replace(/\.\w+$/, '')}.jpg`, {
      type: 'image/jpeg',
    })
  } catch {
    return archivo
  }
}

export function PantallaTurno({ proyectoId, personaId }: { proyectoId: number; personaId: number }) {
  const hoy = useDatos<Hoy>(`/proyectos/${proyectoId}/hoy`)
  const [enCurso, setEnCurso] = useState<EnCurso | null>(null)

  if (hoy.error) {
    return (
      <Aviso
        accion={
          <button type="button" onClick={hoy.recargar} className={botonSecundario}>
            Reintentar
          </button>
        }
      >
        {mensajeDeError(hoy.error)}
      </Aviso>
    )
  }
  if (!hoy.datos) return <Cargando texto="Cargando tu turno…" />
  const datos = hoy.datos

  async function procesar(reporte: Reporte, fotos: string[]) {
    let estado: EnCurso = { reporte, fotos, pasos: [], resultado: null, error: null }
    const cambiar = (cambio: Partial<EnCurso>) => {
      estado = { ...estado, ...cambio }
      setEnCurso(estado)
    }
    setEnCurso(estado)
    try {
      await escucharEventos(`/reportes/${reporte.id}/eventos`, (tipo, d) => {
        const evento = d as { texto?: string; mensaje?: string } & Resultado
        if (tipo === 'paso' && evento.texto) cambiar({ pasos: [...estado.pasos, evento.texto] })
        else if (tipo === 'resultado') cambiar({ resultado: { ...evento, mensaje: evento.mensaje ?? null } })
        else if (tipo === 'error') cambiar({ error: evento.mensaje ?? 'No pude procesar el reporte.' })
      })
      if (!estado.resultado && !estado.error) cambiar({ error: 'Se cortó la conexión con Rito.' })
    } catch (error) {
      cambiar({ error: mensajeDeError(error) })
    }
    hoy.recargar()
  }

  // Mientras se recarga el turno, el reporte en curso sigue a la vista y no se duplica.
  const anteriores = datos.reportes.filter((r) => r.id !== enCurso?.reporte.id)
  const ocupado = !!enCurso && !enCurso.resultado && !enCurso.error
  const ultimo = enCurso?.resultado ?? anteriores.at(-1)?.resultado

  return (
    <section aria-labelledby="titulo-turno" className="mx-auto flex max-w-2xl flex-col gap-5 text-lg">
      <header>
        <h1 id="titulo-turno" className="font-condensed text-2xl font-semibold">
          Mi turno
        </h1>
        <p className="mt-1 text-ink-2">
          {datos.cuadrilla ?? 'Sin cuadrilla asignada'}
          {datos.turno ? ` · ${datos.turno}` : ''} · {formatear(datos.fecha, 'fecha')}
        </p>
      </header>

      <Tareas tareas={datos.tareas} abiertas={datos.reportes.length === 0} />

      <div className="flex flex-col rounded-md border border-line-strong bg-surface">
        <h2 className="px-4 pt-4 font-condensed text-xl font-semibold">Conversación con Rito</h2>
        <div role="log" aria-live="polite" aria-label="Reportes y respuestas" className="p-4">
          <ol className="flex flex-col gap-5">
            {anteriores.length === 0 && !enCurso && (
              <li className="text-ink-2">
                Cuéntale a Rito qué avanzó tu cuadrilla, con una foto si puedes. Él arma el avance y lo deja para
                revisión de oficina técnica.
              </li>
            )}
            {anteriores.map((r) => (
              <Intercambio
                key={r.id}
                reporte={r}
                resultado={r.resultado ? { ...r.resultado, mensaje: r.respuesta } : null}
                onPedirRespuesta={ocupado || r.estado === 'procesado' ? undefined : () => void procesar(r, [])}
              />
            ))}
            {enCurso && (
              <Intercambio
                reporte={enCurso.reporte}
                fotosLocales={enCurso.fotos}
                pasos={enCurso.pasos}
                resultado={enCurso.resultado}
                error={enCurso.error}
                trabajando={ocupado}
                onPedirRespuesta={enCurso.error ? () => void procesar(enCurso.reporte, enCurso.fotos) : undefined}
              />
            )}
          </ol>
        </div>
        <Redactor
          personaId={personaId}
          proyectoId={proyectoId}
          ocupado={ocupado}
          sugerencias={(ultimo?.respuestas_rapidas ?? []).filter(Boolean)}
          onEnviado={procesar}
        />
      </div>
    </section>
  )
}

function Tareas({ tareas, abiertas }: { tareas: Tarea[]; abiertas: boolean }) {
  return (
    <details open={abiertas} className="rounded-md border border-line-strong bg-surface">
      <summary
        className={`flex min-h-11 cursor-pointer items-center px-4 py-3 font-condensed text-xl font-semibold ${foco}`}
      >
        Tareas de tu cuadrilla ({tareas.length})
      </summary>
      {tareas.length === 0 ? (
        <p className="px-4 pb-4 text-ink-2">No tienes tareas asignadas en este turno.</p>
      ) : (
        <ul className="flex flex-col gap-4 px-4 pb-4">
          {tareas.map((t) => {
            const listas = t.sub_etapas.filter((s) => s.avance >= 1 && !s.en_revision).length
            const enRevision = t.sub_etapas.filter((s) => s.en_revision)
            const siguiente = t.sub_etapas.find((s) => s.avance < 1)
            const resumen = [
              `${listas} de ${t.sub_etapas.length} listas`,
              ...enRevision.map((s) => `${s.nombre} en revisión de OT`),
            ].join(' · ')
            return (
              <li key={t.iwp} className="flex flex-col gap-1">
                <p className="flex flex-wrap items-baseline gap-x-2">
                  <span className="font-mono text-base text-ink">{t.iwp}</span>
                  <span className="font-medium">{t.nombre}</span>
                </p>
                <div
                  role="progressbar"
                  aria-label={`${t.iwp}: sub-etapas listas`}
                  aria-valuemin={0}
                  aria-valuemax={t.sub_etapas.length}
                  aria-valuenow={listas}
                  aria-valuetext={resumen}
                  className="flex h-3 gap-0.5"
                >
                  {t.sub_etapas.map((s) => (
                    <span
                      key={s.orden}
                      className={`flex-1 rounded-sm ${
                        s.en_revision
                          ? 'border border-primary bg-primary-soft'
                          : s.avance >= 1
                            ? 'bg-success'
                            : s.avance > 0
                              ? 'bg-primary'
                              : 'bg-line-strong'
                      }`}
                    />
                  ))}
                </div>
                <p className="text-base text-ink-2">{resumen}</p>
                {siguiente && (
                  <p className="text-base text-ink-2">
                    Sigue: {siguiente.nombre} ({pct(siguiente.avance)})
                  </p>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </details>
  )
}

function Intercambio({
  reporte,
  fotosLocales,
  pasos = [],
  resultado,
  error = null,
  trabajando = false,
  onPedirRespuesta,
}: {
  reporte: Reporte
  fotosLocales?: string[]
  pasos?: string[]
  resultado: Respondido | null
  error?: string | null
  trabajando?: boolean
  onPedirRespuesta?: () => void
}) {
  return (
    <li className="flex flex-col gap-3">
      <div className="ml-auto flex max-w-5/6 flex-col items-end gap-2">
        {fotosLocales && fotosLocales.length > 0 ? (
          <div className="flex flex-wrap justify-end gap-2">
            {fotosLocales.map((u) => (
              <img key={u} src={u} alt="Foto que estás enviando" className={miniatura} />
            ))}
          </div>
        ) : (
          reporte.adjuntos.length > 0 && (
            <div className="flex flex-wrap justify-end gap-2">
              {reporte.adjuntos.map((a, i, todas) => (
                <FotoEvidencia key={a.id} adjuntoId={a.id} alt={`Foto ${i + 1} de ${todas.length} de tu reporte`} />
              ))}
            </div>
          )
        )}
        {reporte.texto && (
          <p className="rounded-md bg-primary-soft px-3 py-2 whitespace-pre-line text-ink">{reporte.texto}</p>
        )}
        <p className="text-sm text-ink-3">Tú · {hora(reporte.recibido_en)}</p>
      </div>

      <div className="flex max-w-11/12 gap-2">
        <img src="/rito.png" alt="" className="size-10 shrink-0 rounded-full bg-canvas object-cover" />
        <div className="flex min-w-0 flex-col gap-2">
          <p className="text-base font-semibold">Rito</p>
          {pasos.length > 0 && (
            <ul aria-label="Pasos de Rito" className="flex flex-col gap-1 text-base text-ink-2">
              {pasos.map((p) => (
                <li key={p} className="flex items-start gap-1">
                  <CircleCheck aria-hidden className="mt-1 size-4 shrink-0 text-success" />
                  {p}
                </li>
              ))}
            </ul>
          )}
          {trabajando && (
            <p className="flex items-center gap-1 text-base text-ink-2" role="status">
              <LoaderCircle aria-hidden className="size-4 animate-spin" />
              Rito está revisando tu reporte…
            </p>
          )}
          {error && (
            <p className="flex items-start gap-1 text-base text-danger" role="alert">
              <CircleAlert aria-hidden className="mt-1 size-4 shrink-0" />
              {error}
            </p>
          )}
          {!resultado && !trabajando && !error && reporte.estado !== 'procesado' && (
            <p className="text-base text-ink-2">Rito todavía no te responde este reporte.</p>
          )}
          {onPedirRespuesta && !resultado && (
            <button type="button" onClick={onPedirRespuesta} className={`${botonSecundario} self-start`}>
              <RotateCw aria-hidden className="size-4" />
              Pedir respuesta a Rito
            </button>
          )}
          {resultado && <Respuesta resultado={resultado} />}
        </div>
      </div>
    </li>
  )
}

function Respuesta({ resultado }: { resultado: Respondido }) {
  return (
    <div className="flex flex-col gap-2 rounded-md border border-line bg-canvas px-3 py-2">
      {resultado.mensaje && <p className="whitespace-pre-line text-ink">{resultado.mensaje}</p>}
      {resultado.avances.length > 0 && (
        <ul className="flex flex-col gap-1">
          {resultado.avances.map((a) => (
            <li key={`${a.iwp}-${a.sub_etapa_nombre}`} className="text-base">
              <span className="font-mono">{a.iwp}</span> {a.sub_etapa_nombre}:{' '}
              <span className="font-condensed whitespace-nowrap tabular-nums">
                {pct(a.avance_anterior)} → {pct(a.avance)}
              </span>
              {a.a_revision && <span className="text-warning"> · Rito no está seguro: si puedes, manda otra foto</span>}
            </li>
          ))}
        </ul>
      )}
      {resultado.evidencia_faltante.length > 0 && (
        <ul className="flex flex-col gap-1 text-base text-warning">
          {resultado.evidencia_faltante.map((e) => (
            <li key={e} className="flex items-start gap-1">
              <FileWarning aria-hidden className="mt-1 size-4 shrink-0" />
              Falta: {e}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function Redactor({
  personaId,
  proyectoId,
  ocupado,
  sugerencias,
  onEnviado,
}: {
  personaId: number
  proyectoId: number
  ocupado: boolean
  sugerencias: string[]
  onEnviado: (reporte: Reporte, fotos: string[]) => void
}) {
  const [inicial] = useState(() => leerBorrador(personaId, proyectoId))
  const [texto, setTexto] = useState(inicial.texto)
  const [fotos, setFotos] = useState<{ archivo: File; url: string }[]>([])
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<{
    campo: string | null
    mensaje: string
  } | null>(null)
  const [nota, setNota] = useState<string | null>(null)
  // El mismo id en cada reintento, también tras recargar: si se perdió la respuesta, la API no
  // duplica el reporte. Se guarda con el borrador y cambia solo cuando el envío se confirma.
  const idCliente = useRef<string>(inicial.idCliente)
  const camara = useRef<HTMLInputElement>(null)
  const galeria = useRef<HTMLInputElement>(null)
  const enLinea = useSyncExternalStore(suscribirConexion, () => navigator.onLine)
  const idTexto = useId()
  const idError = useId()

  function escribir(valor: string) {
    setTexto(valor)
    setError(null)
    guardarBorrador(personaId, proyectoId, { texto: valor, idCliente: idCliente.current })
  }

  async function agregar(archivos: FileList | null) {
    if (!archivos) return
    const elegidas = Array.from(archivos)
    const cupo = MAX_FOTOS - fotos.length
    const nuevas = await Promise.all(
      elegidas.slice(0, cupo).map(async (a) => {
        const archivo = await reducir(a)
        return { archivo, url: URL.createObjectURL(archivo) }
      }),
    )
    setFotos((f) => [...f, ...nuevas])
    setError(null)
    setNota(
      elegidas.length > cupo
        ? `Se ${nuevas.length === 1 ? 'agregó 1' : `agregaron ${nuevas.length}`}; el máximo es ${MAX_FOTOS} fotos por reporte.`
        : null,
    )
  }

  // Una respuesta rápida va con su propio id y no toca el borrador que se esté escribiendo.
  async function enviar(contenido: string, adjuntas: { archivo: File; url: string }[], rapidaId?: string) {
    const formulario = new FormData()
    formulario.append('id_cliente', rapidaId ?? idCliente.current)
    if (contenido.trim()) formulario.append('texto', contenido.trim())
    for (const f of adjuntas) formulario.append('fotos', f.archivo)
    setEnviando(true)
    setError(null)
    try {
      const reporte = await apiFormulario<Reporte>(`/proyectos/${proyectoId}/reportes`, formulario)
      if (!rapidaId) {
        idCliente.current = crypto.randomUUID()
        escribir('')
        setFotos([])
      }
      setNota(null)
      onEnviado(
        reporte,
        adjuntas.map((f) => f.url),
      )
    } catch (e) {
      const [campo, mensaje] = Object.entries(erroresPorCampo(e))[0] ?? [
        null,
        e instanceof DOMException && e.name === 'TimeoutError'
          ? 'No hubo respuesta a tiempo. Tu texto y fotos siguen aquí; vuelve a enviar.'
          : mensajeDeError(e),
      ]
      setError({ campo, mensaje })
    } finally {
      setEnviando(false)
    }
  }

  function alEnviar(e: FormEvent) {
    e.preventDefault()
    void enviar(texto, fotos)
  }

  function rapida(s: string) {
    if (/foto/i.test(s)) camara.current?.click()
    else void enviar(s, [], crypto.randomUUID())
  }

  const bloqueado = ocupado || enviando
  const entradaFoto = (ref: typeof camara, conCamara: boolean) => (
    <input
      ref={ref}
      type="file"
      accept="image/jpeg,image/png,image/webp"
      capture={conCamara ? 'environment' : undefined}
      multiple
      className="sr-only"
      tabIndex={-1}
      aria-hidden
      onChange={(e) => {
        void agregar(e.target.files)
        e.target.value = ''
      }}
    />
  )

  return (
    <form
      onSubmit={alEnviar}
      className="sticky bottom-0 flex flex-col gap-3 rounded-b-md border-t border-line bg-surface p-4 pb-[max(1rem,env(safe-area-inset-bottom))]"
    >
      {!enLinea && (
        <Aviso tipo="info">
          <span className="flex items-start gap-1">
            <WifiOff aria-hidden className="mt-1 size-4 shrink-0" />
            Sin señal. Tu texto y fotos quedan aquí; envíalos cuando vuelva.
          </span>
        </Aviso>
      )}
      {sugerencias.length > 0 && (
        <div className="flex flex-wrap gap-2" role="group" aria-label="Respuestas rápidas">
          {sugerencias.map((s) => (
            <button
              key={s}
              type="button"
              disabled={bloqueado}
              onClick={() => rapida(s)}
              className={`min-h-11 rounded-md border border-primary bg-surface px-3 text-base font-medium text-primary hover:bg-primary-soft disabled:border-line disabled:text-ink-disabled ${foco}`}
            >
              {s}
            </button>
          ))}
        </div>
      )}
      <label htmlFor={idTexto} className="text-base font-medium">
        ¿Qué avanzó tu cuadrilla?
      </label>
      <textarea
        id={idTexto}
        rows={3}
        value={texto}
        onChange={(e) => escribir(e.target.value)}
        placeholder="Por ejemplo: IWP-113, listos los 12 arriostramientos del eje C"
        aria-invalid={error?.campo === 'texto' ? true : undefined}
        aria-describedby={error ? idError : undefined}
        className={`${entrada} h-auto py-2 text-lg sm:h-auto`}
      />
      {fotos.length > 0 && (
        <ul className="flex flex-wrap gap-3" aria-label="Fotos para enviar">
          {fotos.map((f, i) => (
            <li key={f.url} className="relative">
              <img src={f.url} alt={`Foto ${i + 1} para enviar`} className={miniatura} />
              <button
                type="button"
                onClick={() => {
                  URL.revokeObjectURL(f.url)
                  setFotos((todas) => todas.filter((x) => x !== f))
                  setNota(null)
                }}
                aria-label={`Quitar foto ${i + 1}`}
                className={`absolute -top-3 -right-3 flex size-11 items-center justify-center rounded-full border border-line-strong bg-surface text-ink ${foco}`}
              >
                <X aria-hidden className="size-5" />
              </button>
            </li>
          ))}
        </ul>
      )}
      {nota && <p className="text-base text-ink-2">{nota}</p>}
      {error && (
        <p id={idError} role="alert" className="flex items-start gap-1 text-base text-danger">
          <CircleAlert aria-hidden className="mt-1 size-4 shrink-0" />
          {error.mensaje}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        {entradaFoto(camara, true)}
        {entradaFoto(galeria, false)}
        <button
          type="button"
          disabled={bloqueado || fotos.length >= MAX_FOTOS}
          onClick={() => camara.current?.click()}
          className={botonSecundario}
        >
          <Camera aria-hidden className="size-4" />
          {fotos.length >= MAX_FOTOS ? 'Máximo 4 fotos' : 'Sacar foto'}
        </button>
        <button
          type="button"
          disabled={bloqueado || fotos.length >= MAX_FOTOS}
          onClick={() => galeria.current?.click()}
          className={botonSecundario}
        >
          <Images aria-hidden className="size-4" />
          Elegir de la galería
        </button>
        <button type="submit" disabled={bloqueado} className={`${botonPrimario} ml-auto`}>
          {enviando ? (
            <LoaderCircle aria-hidden className="size-4 animate-spin" />
          ) : (
            <Send aria-hidden className="size-4" />
          )}
          {enviando ? 'Enviando…' : 'Enviar a Rito'}
        </button>
      </div>
    </form>
  )
}
