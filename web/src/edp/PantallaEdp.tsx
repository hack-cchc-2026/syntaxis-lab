import type { Me } from '@syntaxis/shared'
import {
  Check,
  CircleAlert,
  CircleCheck,
  FileDown,
  ImageOff,
  FilePen,
  ListChecks,
  LoaderCircle,
  RefreshCw,
  Send,
  Undo2,
} from 'lucide-react'
import { type FormEvent, type ReactNode, useId, useMemo, useState } from 'react'

import { api, apiDescarga, erroresPorCampo, mensajeDeError } from '../lib/api'
import { useDatos } from '../lib/datos'
import { formatear, formatoMonto, formatoPorcentaje } from '../lib/formato'
import { puede } from '../lib/permisos'
import { botonPrimario, botonSecundario, entrada, foco } from '../ui/clases'
import { Aviso, Campo, Cargando, Chip, Confirmar, PanelLateral } from '../ui/componentes'
import { FotoEvidencia } from '../ui/FotoEvidencia'

// Estado de pago: vista del EDP y bandeja de revisión de oficina técnica (add-edp-review 3.1;
// RF-EDP-02, RF-EDP-03, RF-EDP-05). Los montos los calcula el backend; aquí solo se muestran.

interface Detalle {
  iwp: string
  sub_etapa: number
  nombre: string
  avance: string
  ganado: string
  anterior: string
  periodo: string
  pendiente_documento: string
  documento_faltante: string | null
  pendiente_validacion: string
  avance_id?: number
  fecha?: string
  estado?: string
  confianza?: string | null
  explicacion?: string | null
  comentario?: string | null
  fotos?: number[]
}

interface Linea {
  id: number
  partida_id: number
  codigo: string
  descripcion: string
  unidad: string
  precio_unitario: number
  cantidad_contrato: number
  cantidad_anterior: number
  cantidad_periodo: number
  cantidad_acumulada: number
  monto_periodo: number
  monto_acumulado: number
  pct_acumulado: number
  pendiente_documento: number
  sobre_contrato: boolean
  detalle: Detalle[]
  requiere_revision: boolean
  motivo_revision: string | null
  decision_mandante: string
  comentario_mandante: string | null
}

interface EdpResumen {
  id: number
  contrato_id: number
  numero: number
  revision: number
  periodo_desde: string | null
  corte: string
  estado: string
  moneda: string
  uf_corte: number | null
  bruto: number
  reajuste: number
  retencion: number
  amortizacion: number
  descuentos: number
  neto: number
  neto_clp: number | null
}

interface EdpDelProyecto extends EdpResumen {
  contrato_codigo: string
  contrato_nombre: string
  por_revisar: number
}

interface Edp extends EdpResumen {
  lineas: Linea[]
}

const ESTADO_EDP: Record<string, string> = {
  en_revision: 'En revisión',
  enviado: 'Enviado al mandante',
  aprobado: 'Aprobado',
  observado: 'Observado por el mandante',
}

// Decisión del mandante por partida (add-edp-review 3.3, RF-EDP-06).
const DECISION_MANDANTE: Record<string, string> = {
  pendiente: 'Sin decisión',
  aprobada: 'Aprobada',
  observada: 'Observada',
  respaldo: 'Respaldo pedido',
  rechazada: 'Rechazada',
}
const OBJETADAS = ['observada', 'respaldo', 'rechazada']
// Así llega al avance el comentario del mandante cuando OT crea la revisión (armado.COMENTARIO_MANDANTE).
const COMENTARIO_MANDANTE = 'Mandante: '
const ACCION_MANDANTE: Record<string, string> = {
  aprobada: 'Aprobar',
  observada: 'Observar',
  respaldo: 'Pedir respaldo',
  rechazada: 'Rechazar',
}

const ESTADO_AVANCE: Record<string, string> = {
  propuesto: 'Propuesto por el agente',
  validado: 'Validado',
  validado_parcial: 'Validado parcial',
  respaldo_pedido: 'Respaldo pedido',
  observado: 'Observado',
}

const PENDIENTES = ['propuesto', 'respaldo_pedido', 'observado']

const cantidad = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 3 })
// La UF va con sus 2 decimales: con ese valor se calcula el reajuste.
const valorUf = new Intl.NumberFormat('es-CL', {
  style: 'currency',
  currency: 'CLP',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

function pct(fraccion: string | number | null | undefined): string {
  if (fraccion === null || fraccion === undefined) return '—'
  return formatoPorcentaje(Math.round(Number(fraccion) * 1000) / 10)
}

export function PantallaEdp({ me, proyectoId }: { me: Me; proyectoId: number }) {
  const lista = useDatos<EdpDelProyecto[]>(`/proyectos/${proyectoId}/edp`)
  const [elegido, setElegido] = useState<number | null>(null)
  // Al crear una revisión se pasa al EDP nuevo; su aviso de éxito viaja con el cambio.
  const [avisoNuevo, setAvisoNuevo] = useState<string | null>(null)
  const idSelector = useId()

  if (lista.error) return <Aviso>{mensajeDeError(lista.error)}</Aviso>
  if (!lista.datos) return <Cargando texto="Cargando los estados de pago…" />
  if (lista.datos.length === 0) {
    return (
      <section className="flex flex-col gap-4">
        <h1 className="font-condensed text-2xl font-semibold">Estado de pago</h1>
        <Aviso tipo="info">Aún no hay estados de pago. Se arman solos al día de corte del contrato.</Aviso>
      </section>
    )
  }
  const actual = lista.datos.find((e) => e.id === elegido) ?? lista.datos[0]

  return (
    <section aria-labelledby="titulo-edp" className="flex flex-col gap-5">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <h1 id="titulo-edp" className="font-condensed text-2xl font-semibold">
            Estado de pago
          </h1>
          <p className="mt-1 text-ink-2">
            {actual.contrato_codigo} · {actual.contrato_nombre}
          </p>
        </div>
        <div className="flex flex-col gap-1">
          <label htmlFor={idSelector} className="text-sm font-medium">
            EDP
          </label>
          <select
            id={idSelector}
            value={actual.id}
            onChange={(e) => {
              setElegido(Number(e.target.value))
              setAvisoNuevo(null)
            }}
            className={entrada}
          >
            {lista.datos.map((e) => (
              <option key={e.id} value={e.id}>
                EDP {e.numero}
                {e.revision ? ` rev. ${e.revision}` : ''} · corte {formatear(e.corte, 'fecha')} ·{' '}
                {ESTADO_EDP[e.estado] ?? e.estado}
              </option>
            ))}
          </select>
        </div>
      </header>
      <DetalleEdp
        key={actual.id}
        me={me}
        edpId={actual.id}
        avisoInicial={actual.id === elegido ? avisoNuevo : null}
        revisionPosterior={lista.datos.some(
          (e) => e.contrato_id === actual.contrato_id && e.numero === actual.numero && e.revision > actual.revision,
        )}
        onCambio={(otroId, texto) => {
          if (otroId) {
            setElegido(otroId)
            setAvisoNuevo(texto ?? null)
          }
          lista.recargar()
        }}
      />
    </section>
  )
}

type Ocupado = 'lote' | 'armar' | 'enviar' | 'decidir' | 'pdf' | 'aprobar' | 'devolver' | 'revision' | null
type Confirmacion = 'enviar' | 'aprobar' | 'devolver' | null
type ErrorDecision = { campo: string | null; mensaje: string }

function Girando({ activo, children }: { activo: boolean; children: ReactNode }) {
  return activo ? <LoaderCircle aria-hidden className="size-4 animate-spin" /> : children
}

function DetalleEdp({
  me,
  edpId,
  avisoInicial,
  revisionPosterior,
  onCambio,
}: {
  me: Me
  edpId: number
  avisoInicial: string | null
  revisionPosterior: boolean
  onCambio: (otroId?: number, texto?: string) => void
}) {
  const cargado = useDatos<Edp>(`/edp/${edpId}`)
  // Tras una decisión la API devuelve el EDP vuelto a armar; ese reemplaza al cargado.
  const [actualizado, setEdp] = useState<Edp | null>(null)
  const edp = actualizado ?? cargado.datos
  const [filtro, setFiltro] = useState<'revisar' | 'todas' | null>(null)
  const [abierta, setAbierta] = useState<number | null>(null)
  const [aviso, setAviso] = useState<{
    tipo: 'exito' | 'error'
    texto: string
  } | null>(avisoInicial ? { tipo: 'exito', texto: avisoInicial } : null)
  const [ocupado, setOcupado] = useState<Ocupado>(null)
  const [confirmar, setConfirmar] = useState<Confirmacion>(null)

  // Lo interno de oficina técnica (bandeja, confianza del agente, comentarios) no lo ve el mandante.
  const interno = puede(me, 'revision_edp', 'ver')
  const enRevision = edp?.estado === 'en_revision'
  const puedeRevisar = puede(me, 'revision_edp', 'editar') && enRevision
  const puedeEnviar = puede(me, 'revision_edp', 'aprobar') && enRevision
  // Solo el mandante decide sobre el EDP enviado; gerencia también aprueba en `edp`, pero es interna.
  const decideMandante = !interno && puede(me, 'edp', 'aprobar') && edp?.estado === 'enviado'
  const puedeCorregir = puede(me, 'revision_edp', 'editar') && edp?.estado === 'observado' && !revisionPosterior
  const objetadas = edp?.lineas.filter((l) => OBJETADAS.includes(l.decision_mandante)) ?? []
  const porRevisar = useMemo(() => edp?.lineas.filter((l) => l.requiere_revision) ?? [], [edp])
  const enLote = useMemo(
    () =>
      edp?.lineas
        .filter((l) => !l.requiere_revision)
        .flatMap((l) => l.detalle)
        .filter((d) => d.estado === 'propuesto').length ?? 0,
    [edp],
  )

  if (cargado.error) return <Aviso>{mensajeDeError(cargado.error)}</Aviso>
  if (!edp) return <Cargando texto="Cargando el EDP…" />

  const vista = interno ? (filtro ?? (porRevisar.length > 0 && puedeRevisar ? 'revisar' : 'todas')) : 'todas'
  const filas = vista === 'revisar' ? porRevisar : edp.lineas
  const linea = edp.lineas.find((l) => l.partida_id === abierta) ?? null

  /** Ejecuta la acción; si falla devuelve el error para mostrarlo donde corresponde. */
  async function accion(cual: Ocupado, texto: string, llamada: () => Promise<Edp>): Promise<unknown> {
    setOcupado(cual)
    setAviso(null)
    try {
      const nuevo = await llamada()
      setEdp(nuevo)
      setAviso({ tipo: 'exito', texto })
      if (nuevo.id === edpId) onCambio()
      else onCambio(nuevo.id, texto)
      return null
    } catch (error) {
      return error
    } finally {
      setOcupado(null)
    }
  }

  async function enPagina(cual: Ocupado, texto: string, llamada: () => Promise<Edp>) {
    const error = await accion(cual, texto, llamada)
    if (error) setAviso({ tipo: 'error', texto: mensajeDeError(error) })
  }

  async function decidir(cuerpo: Cuerpo, texto: string): Promise<ErrorDecision | null> {
    if (!linea) return null
    const ruta = decideMandante ? 'mandante' : 'decision'
    const error = await accion('decidir', texto, () =>
      api<Edp>('POST', `/edp/${edp!.id}/lineas/${linea.id}/${ruta}`, cuerpo),
    )
    if (!error) {
      setAbierta(null)
      return null
    }
    const [campo, mensaje] = Object.entries(erroresPorCampo(error))[0] ?? [null, mensajeDeError(error)]
    return { campo, mensaje }
  }

  /** El PDF lo arma la API con los montos guardados; aquí solo se descarga con el token. */
  async function descargarPdf() {
    setOcupado('pdf')
    setAviso(null)
    try {
      const { url, nombre } = await apiDescarga(`/edp/${edp!.id}/pdf`)
      const enlace = document.createElement('a')
      enlace.href = url
      enlace.download = nombre ?? `EDP-${edp!.numero}${edp!.revision ? `-rev${edp!.revision}` : ''}.pdf`
      document.body.append(enlace)
      enlace.click()
      enlace.remove()
      setTimeout(() => URL.revokeObjectURL(url), 60_000)
    } catch (error) {
      setAviso({ tipo: 'error', texto: mensajeDeError(error) })
    } finally {
      setOcupado(null)
    }
  }

  const acciones = (
    <div
      aria-busy={ocupado !== null}
      className="flex flex-wrap items-start gap-3 rounded-md border border-line-strong bg-surface p-3"
    >
      {puedeRevisar && (
        <button
          type="button"
          disabled={ocupado !== null || enLote === 0}
          onClick={() =>
            enPagina('lote', 'Avances sobre el umbral validados.', async () => {
              const r = await api<{ validados: number; edp: Edp }>('POST', `/edp/${edp.id}/validar-lote`)
              return r.edp
            })
          }
          className={botonSecundario}
        >
          <Girando activo={ocupado === 'lote'}>
            <ListChecks aria-hidden className="size-4" />
          </Girando>
          {ocupado === 'lote'
            ? 'Validando…'
            : `Validar ${enLote} ${enLote === 1 ? 'avance' : 'avances'} sobre el umbral`}
        </button>
      )}
      {puedeRevisar && (
        <button
          type="button"
          disabled={ocupado !== null}
          onClick={() =>
            enPagina('armar', 'EDP armado de nuevo con los avances al día.', () =>
              api<Edp>('POST', `/contratos/${edp.contrato_id}/edp`, {
                corte: edp.corte,
              }),
            )
          }
          className={botonSecundario}
        >
          <Girando activo={ocupado === 'armar'}>
            <RefreshCw aria-hidden className="size-4" />
          </Girando>
          {ocupado === 'armar' ? 'Armando…' : 'Volver a armar'}
        </button>
      )}
      <button type="button" disabled={ocupado !== null} onClick={() => void descargarPdf()} className={botonSecundario}>
        <Girando activo={ocupado === 'pdf'}>
          <FileDown aria-hidden className="size-4" />
        </Girando>
        {ocupado === 'pdf' ? 'Preparando PDF…' : enRevision ? 'Descargar borrador en PDF' : 'Descargar PDF'}
      </button>
      {puedeCorregir && (
        <button
          type="button"
          disabled={ocupado !== null}
          onClick={() =>
            enPagina(
              'revision',
              `Revisión creada. Las partidas observadas por el mandante volvieron a la bandeja.`,
              () => api<Edp>('POST', `/edp/${edp.id}/revision`),
            )
          }
          className={`${botonPrimario} sm:ml-auto`}
        >
          <Girando activo={ocupado === 'revision'}>
            <FilePen aria-hidden className="size-4" />
          </Girando>
          {ocupado === 'revision' ? 'Creando revisión…' : 'Crear revisión'}
        </button>
      )}
      {decideMandante && (
        <div className="flex flex-col gap-1 sm:ml-auto sm:items-end">
          {objetadas.length > 0 ? (
            <button
              type="button"
              disabled={ocupado !== null}
              onClick={() => setConfirmar('devolver')}
              className={botonPrimario}
            >
              <Girando activo={ocupado === 'devolver'}>
                <Undo2 aria-hidden className="size-4" />
              </Girando>
              {ocupado === 'devolver' ? 'Devolviendo…' : 'Devolver con observaciones'}
            </button>
          ) : (
            <button
              type="button"
              disabled={ocupado !== null}
              onClick={() => setConfirmar('aprobar')}
              className={botonPrimario}
            >
              <Girando activo={ocupado === 'aprobar'}>
                <CircleCheck aria-hidden className="size-4" />
              </Girando>
              {ocupado === 'aprobar' ? 'Aprobando…' : `Aprobar EDP ${edp.numero}`}
            </button>
          )}
          {objetadas.length > 0 && (
            <p className="text-sm text-ink-3">
              {objetadas.length === 1
                ? '1 partida con observaciones. Para aprobar el EDP, cambia esa decisión a Aprobar.'
                : `${objetadas.length} partidas con observaciones. Para aprobar el EDP, cambia esas decisiones a Aprobar.`}
            </p>
          )}
        </div>
      )}
      {puedeEnviar && (
        <div className="flex flex-col gap-1 sm:ml-auto sm:items-end">
          <button
            type="button"
            disabled={ocupado !== null || porRevisar.length > 0}
            onClick={() => setConfirmar('enviar')}
            className={botonPrimario}
          >
            <Girando activo={ocupado === 'enviar'}>
              <Send aria-hidden className="size-4" />
            </Girando>
            {ocupado === 'enviar' ? 'Enviando…' : 'Enviar al mandante'}
          </button>
          {porRevisar.length > 0 && (
            <p className="text-sm text-ink-3">
              Revisa {porRevisar.length === 1 ? 'la partida marcada' : `las ${porRevisar.length} partidas marcadas`}{' '}
              para enviar.
            </p>
          )}
        </div>
      )}
    </div>
  )

  return (
    <div className="flex flex-col gap-5">
      <Resumen edp={edp} porRevisar={interno ? porRevisar.length : 0}>
        {acciones}
      </Resumen>

      {aviso && <Aviso tipo={aviso.tipo}>{aviso.texto}</Aviso>}
      {!aviso && decideMandante && (
        <Aviso tipo="info">
          Abre cada partida para aprobarla, observarla, pedir respaldo o rechazarla. Salvo al aprobar, deja un
          comentario. Al final, aprueba el EDP o devuélvelo con tus observaciones.
        </Aviso>
      )}
      {!aviso && edp.estado === 'observado' && (
        <Aviso tipo="info">
          {!interno
            ? 'Devolviste este EDP con observaciones. Oficina técnica prepara una revisión; la verás aquí cuando te la envíe.'
            : revisionPosterior
              ? 'El mandante devolvió este EDP y ya tiene una revisión. Elígela en el selector de EDP.'
              : `El mandante devolvió este EDP con ${objetadas.length === 1 ? '1 partida observada' : `${objetadas.length} partidas observadas`}. ${
                  puedeCorregir
                    ? 'Crea una revisión: esas partidas vuelven a la bandeja con su comentario.'
                    : 'Oficina técnica debe crear una revisión.'
                }`}
        </Aviso>
      )}

      {interno && (
        <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Partidas a mostrar">
          {(['revisar', 'todas'] as const).map((v) => (
            <button
              key={v}
              type="button"
              aria-pressed={vista === v}
              onClick={() => setFiltro(v)}
              className={`inline-flex h-11 items-center gap-1 rounded-md border px-3 text-sm sm:h-9 ${foco} ${
                vista === v
                  ? 'border-primary bg-primary-soft font-semibold text-ink'
                  : 'border-line-strong bg-surface font-medium text-ink-2'
              }`}
            >
              {vista === v && <Check aria-hidden className="size-4" />}
              {v === 'revisar' ? `Por revisar (${porRevisar.length})` : `Todas (${edp.lineas.length})`}
            </button>
          ))}
        </div>
      )}

      {puedeRevisar && porRevisar.length === 0 && (
        <Aviso tipo="exito">No quedan partidas por revisar. El EDP está listo para enviar.</Aviso>
      )}
      {filas.length > 0 && (
        <TablaLineas
          lineas={filas}
          moneda={edp.moneda}
          interno={interno}
          conMandante={edp.estado !== 'en_revision'}
          onAbrir={setAbierta}
        />
      )}

      {linea && (
        <PanelLinea
          linea={linea}
          moneda={edp.moneda}
          editable={puedeRevisar}
          interno={interno}
          mandante={decideMandante}
          conMandante={edp.estado !== 'en_revision'}
          ocupado={ocupado === 'decidir'}
          onCerrar={() => setAbierta(null)}
          onDecidir={decidir}
        />
      )}
      {confirmar === 'aprobar' && (
        <Confirmar
          titulo={`Aprobar EDP ${edp.numero}`}
          mensaje={`Las partidas sin decisión se aprobarán y el EDP ${edp.numero} por ${formatoMonto(edp.neto, edp.moneda)} quedará aprobado para pago. No podrás cambiarlo después.`}
          textoConfirmar={`Aprobar EDP ${edp.numero}`}
          textoOcupado="Aprobando…"
          ocupado={ocupado === 'aprobar'}
          onCancelar={() => setConfirmar(null)}
          onConfirmar={async () => {
            await enPagina('aprobar', `EDP ${edp.numero} aprobado.`, () => api<Edp>('POST', `/edp/${edp.id}/aprobar`))
            setConfirmar(null)
          }}
        />
      )}
      {confirmar === 'devolver' && (
        <Confirmar
          titulo={`Devolver EDP ${edp.numero}`}
          mensaje={`Oficina técnica recibirá tus observaciones en ${objetadas.map((l) => l.codigo).join(', ')} y preparará una revisión.`}
          textoConfirmar="Devolver con observaciones"
          textoOcupado="Devolviendo…"
          ocupado={ocupado === 'devolver'}
          onCancelar={() => setConfirmar(null)}
          onConfirmar={async () => {
            await enPagina('devolver', `EDP ${edp.numero} devuelto a oficina técnica con tus observaciones.`, () =>
              api<Edp>('POST', `/edp/${edp.id}/devolver`),
            )
            setConfirmar(null)
          }}
        />
      )}
      {confirmar === 'enviar' && (
        <Confirmar
          titulo={`Enviar EDP ${edp.numero} al mandante`}
          mensaje={`${
            enLote > 0
              ? `Se validarán a tu nombre ${enLote === 1 ? 'el avance' : `los ${enLote} avances`} sobre el umbral y el`
              : 'El'
          } EDP quedará cerrado. Para corregirlo habrá que crear una revisión.`}
          textoConfirmar={`Enviar EDP ${edp.numero}`}
          textoOcupado="Enviando…"
          ocupado={ocupado === 'enviar'}
          onCancelar={() => setConfirmar(null)}
          onConfirmar={async () => {
            await enPagina('enviar', `EDP ${edp.numero} enviado al mandante. Ya no se puede modificar.`, () =>
              api<Edp>('POST', `/edp/${edp.id}/enviar`),
            )
            setConfirmar(null)
          }}
        />
      )}
      <p className="text-sm text-ink-3">
        Montos calculados por el sistema con la BMP vigente al corte: precio unitario por cantidad validada. El agente
        propone avances; nunca escribe un monto.
      </p>
    </div>
  )
}

function Resumen({ edp, porRevisar, children }: { edp: Edp; porRevisar: number; children?: ReactNode }) {
  const monto = (v: number) => formatoMonto(v, edp.moneda)
  const filas: [string, number][] = [
    ['Bruto del período', edp.bruto],
    ['Reajuste UF', edp.reajuste],
    ['Retención', -edp.retencion],
    ['Amortización del anticipo', -edp.amortizacion],
  ]
  if (edp.descuentos) filas.push(['Descuentos', -edp.descuentos])
  return (
    <div className="grid items-start gap-4 lg:grid-cols-[1fr_auto]">
      <div className="flex flex-col gap-4">
        <dl className="grid grid-cols-2 gap-4 rounded-md border border-line-strong bg-surface p-4 sm:grid-cols-4">
          <div>
            <dt className="text-sm text-ink-3">EDP</dt>
            <dd className="font-condensed text-xl font-semibold">
              N° {edp.numero}
              {edp.revision ? ` rev. ${edp.revision}` : ''}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-3">Período</dt>
            <dd className="text-ink">
              {edp.periodo_desde ? `${formatear(edp.periodo_desde, 'fecha')} al ` : 'Hasta el '}
              <span className="whitespace-nowrap">{formatear(edp.corte, 'fecha')}</span>
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-3">Estado</dt>
            <dd className="flex flex-wrap items-center gap-2 text-ink">
              {ESTADO_EDP[edp.estado] ?? edp.estado}
              {edp.estado === 'en_revision' && porRevisar > 0 && <Chip tono="alerta">{porRevisar} por revisar</Chip>}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-3">UF al corte</dt>
            <dd className="font-condensed tabular-nums text-ink">
              {edp.uf_corte ? valorUf.format(edp.uf_corte) : '—'}
            </dd>
          </div>
        </dl>
        {children}
      </div>
      <dl className="min-w-72 rounded-md border border-line-strong bg-surface p-4 font-condensed tabular-nums">
        {filas.map(([etiqueta, valor]) => (
          <div key={etiqueta} className="flex justify-between gap-6 py-0.5">
            <dt className="font-sans text-sm text-ink-2">{etiqueta}</dt>
            <dd className="text-ink">{valor < 0 ? `− ${monto(-valor)}` : monto(valor)}</dd>
          </div>
        ))}
        <div className="mt-2 flex justify-between gap-6 border-t border-line-strong pt-2">
          <dt className="font-sans font-semibold">Líquido a pagar</dt>
          <dd className="text-xl font-semibold text-ink">{monto(edp.neto)}</dd>
        </div>
        {edp.neto_clp !== null && <p className="text-right text-sm text-ink-3">{formatoMonto(edp.neto_clp, 'CLP')}</p>}
      </dl>
    </div>
  )
}

function TablaLineas({
  lineas,
  moneda,
  interno,
  conMandante,
  onAbrir,
}: {
  lineas: Linea[]
  moneda: string
  interno: boolean
  conMandante: boolean
  onAbrir: (partidaId: number) => void
}) {
  const total = lineas.reduce((s, l) => s + l.monto_periodo, 0)
  const numero = 'px-3 py-2 text-right font-condensed tabular-nums'
  return (
    <div className="overflow-x-auto rounded-md border border-line-strong bg-surface">
      <table className="w-full border-collapse text-left text-sm">
        <caption className="sr-only">Partidas del estado de pago</caption>
        <thead className="bg-canvas font-condensed text-ink-2">
          <tr>
            <th scope="col" className="border-b border-line-strong px-3 py-2 font-semibold">
              Partida
            </th>
            <th scope="col" className="border-b border-line-strong px-3 py-2 text-right font-semibold">
              Cantidad del período
            </th>
            <th scope="col" className="border-b border-line-strong px-3 py-2 text-right font-semibold">
              Avance acumulado
            </th>
            <th scope="col" className="border-b border-line-strong px-3 py-2 text-right font-semibold">
              Monto del período
            </th>
            {conMandante && (
              <th scope="col" className="border-b border-line-strong px-3 py-2 font-semibold">
                {interno ? 'Mandante' : 'Tu decisión'}
              </th>
            )}
            {interno && (
              <th scope="col" className="border-b border-line-strong px-3 py-2 font-semibold">
                Revisión
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {lineas.map((l) => (
            <tr key={l.partida_id} className="border-b border-line-soft align-top last:border-b-0 hover:bg-canvas">
              <td className="px-3 py-2">
                <button
                  type="button"
                  onClick={() => onAbrir(l.partida_id)}
                  className={`inline-block min-h-11 rounded-sm text-left sm:min-h-0 ${foco}`}
                >
                  <span className="font-mono text-primary underline-offset-2 hover:underline">{l.codigo}</span>{' '}
                  <span className="text-ink">{l.descripcion}</span>
                </button>
              </td>
              <td className={numero}>
                {cantidad.format(l.cantidad_periodo)} {l.unidad}
              </td>
              <td className={numero}>{formatoPorcentaje(l.pct_acumulado)}</td>
              <td className={numero}>{formatoMonto(l.monto_periodo, moneda)}</td>
              {conMandante && (
                <td className="px-3 py-2">
                  <ChipDecision decision={l.decision_mandante} />
                </td>
              )}
              {interno && (
                <td className="px-3 py-2">
                  {l.requiere_revision ? (
                    <span className="flex items-start gap-1 text-warning">
                      <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
                      <span className="text-ink">{l.motivo_revision}</span>
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-success">
                      <CircleCheck aria-hidden className="size-4" />
                      <span className="text-ink">Lista</span>
                    </span>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t border-line-strong bg-canvas font-medium">
            <th scope="row" colSpan={3} className="px-3 py-2 text-right">
              Total de las partidas mostradas
            </th>
            <td className={numero}>{formatoMonto(total, moneda)}</td>
            {conMandante && <td />}
            {interno && <td />}
          </tr>
        </tfoot>
      </table>
    </div>
  )
}

type Cuerpo = { accion?: string; decision?: string; porcentaje?: number; comentario?: string }
type Decision = 'validar_parcial' | 'pedir_respaldo' | 'observar'

function PanelLinea({
  linea,
  moneda,
  editable,
  interno,
  mandante,
  conMandante,
  ocupado,
  onCerrar,
  onDecidir,
}: {
  linea: Linea
  moneda: string
  editable: boolean
  interno: boolean
  mandante: boolean
  conMandante: boolean
  ocupado: boolean
  onCerrar: () => void
  onDecidir: (cuerpo: Cuerpo, texto: string) => Promise<ErrorDecision | null>
}) {
  const pendientes = linea.detalle.filter((d) => d.estado && PENDIENTES.includes(d.estado))
  const decide = editable && pendientes.length > 0
  const [decision, setDecision] = useState<Decision>('validar_parcial')
  const [porcentaje, setPorcentaje] = useState('')
  const [comentario, setComentario] = useState('')
  const [error, setError] = useState<ErrorDecision | null>(null)
  const [guardando, setGuardando] = useState<'validar' | 'otra' | null>(null)
  // Decisión del mandante: el botón del pie dice la acción elegida, para no aprobar sin verla.
  const [eleccion, setEleccion] = useState(
    linea.decision_mandante === 'pendiente' ? 'aprobada' : linea.decision_mandante,
  )
  const [nota, setNota] = useState(linea.comentario_mandante ?? '')
  const idDecision = useId()
  const idFormulario = useId()

  async function decidir(cuerpo: Cuerpo, texto: string, cual: 'validar' | 'otra') {
    setError(null)
    setGuardando(cual)
    const fallo = await onDecidir(cuerpo, texto)
    setGuardando(null)
    setError(fallo)
  }

  function enviar(e: FormEvent) {
    e.preventDefault()
    const textos = {
      validar_parcial: `Validado el ${porcentaje} % del avance del período; el resto queda para el siguiente.`,
      pedir_respaldo: 'Respaldo pedido al capataz. La partida sigue en la bandeja.',
      observar: 'Observación guardada. La partida sigue en la bandeja.',
    }
    void decidir(
      {
        accion: decision,
        porcentaje: decision === 'validar_parcial' ? Number(porcentaje.replace(',', '.')) : undefined,
        comentario: comentario.trim() || undefined,
      },
      textos[decision],
      'otra',
    )
  }

  const errorDe = (campo: string) => (error?.campo === campo ? error.mensaje : undefined)
  const errorGeneral = error && error.campo !== 'porcentaje' && error.campo !== 'comentario' ? error.mensaje : null

  if (mandante) {
    const guardar = () =>
      void decidir(
        { decision: eleccion, comentario: nota.trim() || undefined },
        eleccion === 'aprobada'
          ? `Partida ${linea.codigo} aprobada.`
          : `Partida ${linea.codigo} ${DECISION_MANDANTE[eleccion].toLowerCase()}. Al terminar, devuelve el EDP con tus observaciones.`,
        'otra',
      )
    return (
      <PanelLateral
        titulo={`${linea.codigo} · ${linea.descripcion}`}
        onCerrar={onCerrar}
        pie={
          <button type="submit" form={idFormulario} disabled={ocupado} className={botonPrimario}>
            <Girando activo={guardando === 'otra'}>
              <Check aria-hidden className="size-4" />
            </Girando>
            {guardando === 'otra' ? 'Guardando…' : `${ACCION_MANDANTE[eleccion]} ${linea.codigo}`}
          </button>
        }
      >
        <div className="flex flex-col gap-4">
          <Cifras linea={linea} moneda={moneda} />
          <DecisionDelMandante
            idFormulario={idFormulario}
            linea={linea}
            decision={eleccion}
            comentario={nota}
            error={error}
            onDecision={setEleccion}
            onComentario={setNota}
            onGuardar={guardar}
          />
          <DetalleSubEtapas linea={linea} interno={false} />
        </div>
      </PanelLateral>
    )
  }

  const pie = decide && (
    <>
      <button
        type="button"
        disabled={ocupado}
        onClick={() => void decidir({ accion: 'validar' }, 'Avance validado.', 'validar')}
        className={botonPrimario}
      >
        <Girando activo={guardando === 'validar'}>
          <CircleCheck aria-hidden className="size-4" />
        </Girando>
        {guardando === 'validar' ? 'Validando…' : 'Validar el avance'}
      </button>
      <button type="submit" form={idFormulario} disabled={ocupado} className={botonSecundario}>
        <Girando activo={guardando === 'otra'}>{null}</Girando>
        {guardando === 'otra' ? 'Guardando…' : 'Guardar otra decisión'}
      </button>
    </>
  )

  return (
    <PanelLateral titulo={`${linea.codigo} · ${linea.descripcion}`} onCerrar={onCerrar} pie={pie || undefined}>
      <div className="flex flex-col gap-4">
        <Cifras linea={linea} moneda={moneda} />
        {interno && linea.motivo_revision && <Aviso tipo="info">{linea.motivo_revision}</Aviso>}
        {conMandante && linea.decision_mandante !== 'pendiente' && <DecisionVista linea={linea} interno={interno} />}
        <DetalleSubEtapas linea={linea} interno={interno} />

        {decide && (
          <form id={idFormulario} onSubmit={enviar} className="flex flex-col gap-3 border-t border-line pt-4">
            <h3 className="font-condensed text-lg font-semibold">Tu decisión</h3>
            <p className="text-sm text-ink-2">
              Valida el avance con el botón de abajo o elige otra decisión y guárdala.
            </p>
            {errorGeneral && <Aviso>{errorGeneral}</Aviso>}
            <div className="flex flex-col gap-1">
              <label htmlFor={idDecision} className="text-sm font-medium">
                Otra decisión
              </label>
              <select
                id={idDecision}
                value={decision}
                onChange={(e) => {
                  setDecision(e.target.value as Decision)
                  setError(null)
                }}
                className={entrada}
              >
                <option value="validar_parcial">Validar una parte</option>
                <option value="pedir_respaldo">Pedir respaldo al capataz</option>
                <option value="observar">Observar</option>
              </select>
            </div>
            {decision === 'validar_parcial' && (
              <Campo
                etiqueta="% del avance del período que se valida"
                obligatorio
                ayuda="Entre 1 y 99. El resto queda para el siguiente período."
                error={errorDe('porcentaje')}
              >
                {(props) => (
                  <input
                    {...props}
                    required
                    inputMode="decimal"
                    value={porcentaje}
                    onChange={(e) => setPorcentaje(e.target.value)}
                    className={`${entrada} tabular-nums`}
                  />
                )}
              </Campo>
            )}
            <Campo
              etiqueta={decision === 'validar_parcial' ? 'Comentario' : 'Qué falta o qué se observa'}
              obligatorio={decision !== 'validar_parcial'}
              error={errorDe('comentario')}
            >
              {(props) => (
                <textarea
                  {...props}
                  required={decision !== 'validar_parcial'}
                  rows={2}
                  value={comentario}
                  onChange={(e) => setComentario(e.target.value)}
                  className={`${entrada} h-auto py-2 sm:h-auto`}
                />
              )}
            </Campo>
          </form>
        )}
      </div>
    </PanelLateral>
  )
}

function Cifras({ linea, moneda }: { linea: Linea; moneda: string }) {
  return (
    <dl className="grid grid-cols-2 gap-3 font-condensed tabular-nums">
      <div>
        <dt className="font-sans text-sm text-ink-3">Período</dt>
        <dd>
          {cantidad.format(linea.cantidad_periodo)} {linea.unidad}
        </dd>
      </div>
      <div>
        <dt className="font-sans text-sm text-ink-3">Monto del período</dt>
        <dd>{formatoMonto(linea.monto_periodo, moneda)}</dd>
      </div>
      <div>
        <dt className="font-sans text-sm text-ink-3">Acumulado</dt>
        <dd>
          {cantidad.format(linea.cantidad_acumulada)} de {cantidad.format(linea.cantidad_contrato)} {linea.unidad}
        </dd>
      </div>
      <div>
        <dt className="font-sans text-sm text-ink-3">Precio unitario</dt>
        <dd>{formatoMonto(linea.precio_unitario, moneda)}</dd>
      </div>
    </dl>
  )
}

function DetalleSubEtapas({ linea, interno }: { linea: Linea; interno: boolean }) {
  return (
    <>
      <h3 className="font-condensed text-lg font-semibold">De dónde sale el monto</h3>
      <ul className="flex flex-col gap-3">
        {linea.detalle.map((d) => (
          <li key={`${d.iwp}-${d.sub_etapa}`} className="rounded-md border border-line p-3">
            <p className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm">{d.iwp}</span>
              <span className="font-medium">{d.nombre}</span>
              {interno && d.estado && (
                <Chip tono={PENDIENTES.includes(d.estado) ? 'alerta' : 'neutro'}>
                  {ESTADO_AVANCE[d.estado] ?? d.estado}
                </Chip>
              )}
            </p>
            <p className="mt-1 text-sm text-ink-2">
              Avance {pct(d.avance)}
              {interno && d.confianza ? ` · confianza del agente ${pct(d.confianza)}` : ''}
              {d.fecha && (
                <>
                  {' · '}
                  <span className="whitespace-nowrap">{formatear(d.fecha, 'fecha')}</span>
                </>
              )}
            </p>
            <p className="mt-1 font-condensed text-sm tabular-nums text-ink">
              Período {cantidad.format(Number(d.periodo))} {linea.unidad} · ya pagado{' '}
              {cantidad.format(Number(d.anterior))} {linea.unidad}
            </p>
            {d.documento_faltante && (
              <p className="mt-1 text-sm text-warning">
                Falta {d.documento_faltante}: quedan {cantidad.format(Number(d.pendiente_documento))} {linea.unidad} por
                pagar cuando llegue.
              </p>
            )}
            {Number(d.pendiente_validacion) > 0 && (
              <p className="mt-1 text-sm text-ink-2">
                {cantidad.format(Number(d.pendiente_validacion))} {linea.unidad} quedan para el siguiente período.
              </p>
            )}
            {interno && d.explicacion && <p className="mt-2 text-sm text-ink">Agente: {d.explicacion}</p>}
            {interno && d.comentario && (
              <p className="mt-1 text-sm text-ink">
                {d.comentario.startsWith(COMENTARIO_MANDANTE) ? d.comentario : `Oficina técnica: ${d.comentario}`}
              </p>
            )}
            {interno &&
              d.avance_id !== undefined &&
              (d.fotos && d.fotos.length > 0 ? (
                <ul className="mt-2 flex flex-wrap gap-2" aria-label={`Fotos del reporte de ${d.iwp}`}>
                  {d.fotos.map((id, i, todas) => (
                    <li key={id}>
                      <FotoEvidencia
                        adjuntoId={id}
                        alt={`Foto ${i + 1} de ${todas.length} del reporte de ${d.iwp}${d.fecha ? `, ${formatear(d.fecha, 'fecha')}` : ''}`}
                      />
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 flex items-center gap-1 text-sm text-ink-3">
                  <ImageOff aria-hidden className="size-4" />
                  Sin fotos en este reporte
                </p>
              ))}
          </li>
        ))}
        {linea.detalle.length === 0 && <li className="text-ink-2">Sin avance en este período.</li>}
      </ul>
    </>
  )
}

function ChipDecision({ decision }: { decision: string }) {
  const objetada = OBJETADAS.includes(decision)
  return (
    <Chip tono={objetada ? 'alerta' : decision === 'aprobada' ? 'exito' : 'neutro'}>
      {objetada && <CircleAlert aria-hidden className="mr-1 size-3" />}
      {decision === 'aprobada' && <CircleCheck aria-hidden className="mr-1 size-3" />}
      {DECISION_MANDANTE[decision] ?? decision}
    </Chip>
  )
}

function DecisionVista({ linea, interno }: { linea: Linea; interno: boolean }) {
  return (
    <div className="rounded-md border border-line-strong p-3">
      <p className="flex items-center gap-2 text-sm text-ink-2">
        {interno ? 'Decisión del mandante' : 'Tu decisión'} <ChipDecision decision={linea.decision_mandante} />
      </p>
      {linea.comentario_mandante && <blockquote className="mt-1 text-ink">«{linea.comentario_mandante}»</blockquote>}
    </div>
  )
}

function DecisionDelMandante({
  idFormulario,
  linea,
  decision,
  comentario,
  error,
  onDecision,
  onComentario,
  onGuardar,
}: {
  idFormulario: string
  linea: Linea
  decision: string
  comentario: string
  error: ErrorDecision | null
  onDecision: (decision: string) => void
  onComentario: (texto: string) => void
  onGuardar: () => void
}) {
  const conComentario = OBJETADAS.includes(decision)
  const idTitulo = useId()
  const etiqueta: Record<string, string> = {
    observada: 'Qué observas',
    respaldo: 'Qué respaldo necesitas',
    rechazada: 'Por qué la rechazas',
  }
  return (
    <form
      id={idFormulario}
      onSubmit={(e) => {
        e.preventDefault()
        onGuardar()
      }}
      className="flex flex-col gap-3 rounded-md border border-line-strong p-3"
    >
      <fieldset aria-labelledby={idTitulo} className="flex flex-col gap-2">
        <h3 id={idTitulo} className="mb-1 font-condensed text-lg font-semibold">
          Tu decisión sobre la partida
        </h3>
        {error && error.campo !== 'comentario' && <Aviso>{error.mensaje}</Aviso>}
        {Object.keys(ACCION_MANDANTE).map((o) => (
          <label
            key={o}
            className="flex min-h-11 items-center gap-2 rounded-md border border-line-strong px-3 has-checked:border-primary has-checked:bg-primary-soft has-checked:font-medium sm:min-h-9"
          >
            <input
              type="radio"
              name={`decision-${linea.id}`}
              value={o}
              checked={decision === o}
              onChange={() => onDecision(o)}
              className={`size-4 accent-primary ${foco}`}
            />
            {ACCION_MANDANTE[o]}
          </label>
        ))}
      </fieldset>
      <Campo
        etiqueta={etiqueta[decision] ?? 'Comentario'}
        obligatorio={conComentario}
        error={error?.campo === 'comentario' ? error.mensaje : undefined}
      >
        {(props) => (
          <textarea
            {...props}
            required={conComentario}
            rows={3}
            value={comentario}
            onChange={(e) => onComentario(e.target.value)}
            className={`${entrada} h-auto py-2 sm:h-auto`}
          />
        )}
      </Campo>
    </form>
  )
}
