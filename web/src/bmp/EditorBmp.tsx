import type { Me } from '@syntaxis/shared'
import { Check, CircleCheck, CircleAlert, History, Plus, Trash2 } from 'lucide-react'
import { type FormEvent, useId, useMemo, useState } from 'react'

import { api, erroresPorCampo, mensajeDeError } from '../lib/api'
import { useDatos } from '../lib/datos'
import { formatear, formatoPorcentaje } from '../lib/formato'
import { puede } from '../lib/permisos'
import { href } from '../lib/ruta'
import { botonPrimario, botonSecundario, entrada, foco } from '../ui/clases'
import { Aviso, Campo, Cargando, Chip } from '../ui/componentes'

// Editor de la base de medición y pago (add-master-data 3.3; RF-BMP-01 a RF-BMP-05).

type Evidencia = 'foto' | 'video' | 'documento'
const EVIDENCIAS: { valor: Evidencia; texto: string }[] = [
  { valor: 'foto', texto: 'Foto' },
  { valor: 'video', texto: 'Video' },
  { valor: 'documento', texto: 'Documento' },
]

interface SubEtapa {
  orden?: number
  nombre: string
  criterio: string | null
  pct_fisico: number
  pct_pago: number
  evidencia: Evidencia[]
  evidencia_detalle: string | null
  documento_exigido: string | null
  pct_pago_sin_documento: number | null
}

interface Bmp {
  id: number
  partida_id: number
  version: number
  vigente_desde: string
  criterio_medicion: string
  unidad: string
  plantilla_id: number | null
  sub_etapas: SubEtapa[]
}

interface PartidaConBmp {
  partida_id: number
  codigo: string
  descripcion: string
  unidad: string
  activo: boolean
  version: number | null
  vigente_desde: string | null
}

interface Plantilla {
  id: number
  nombre: string
  unidad: string
}

/** Fila editable: los % como texto para permitir escribir "12,5". */
interface Fila {
  clave: number
  nombre: string
  criterio: string
  pct_fisico: string
  pct_pago: string
  evidencia: Evidencia[]
  evidencia_detalle: string
  documento_exigido: string
  pct_pago_sin_documento: string
}

let siguienteClave = 1

function aFila(s: SubEtapa): Fila {
  return {
    clave: siguienteClave++,
    nombre: s.nombre,
    criterio: s.criterio ?? '',
    pct_fisico: String(s.pct_fisico),
    pct_pago: String(s.pct_pago),
    evidencia: s.evidencia,
    evidencia_detalle: s.evidencia_detalle ?? '',
    documento_exigido: s.documento_exigido ?? '',
    pct_pago_sin_documento: s.pct_pago_sin_documento === null ? '' : String(s.pct_pago_sin_documento),
  }
}

function filaVacia(): Fila {
  return aFila({
    nombre: '',
    criterio: null,
    pct_fisico: 0,
    pct_pago: 0,
    evidencia: ['foto'],
    evidencia_detalle: null,
    documento_exigido: null,
    pct_pago_sin_documento: null,
  })
}

function numero(texto: string): number {
  const valor = Number(texto.trim().replace(',', '.'))
  return Number.isFinite(valor) ? valor : 0
}

function hoy(): string {
  const d = new Date()
  const dos = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`
}

export function EditorBmp({
  me,
  proyectoId,
  partidaId,
}: {
  me: Me
  proyectoId: number
  partidaId: number | null
}) {
  const resumen = useDatos<PartidaConBmp[]>(`/proyectos/${proyectoId}/bmp`)
  const elegida =
    resumen.datos?.find((p) => p.partida_id === partidaId) ??
    resumen.datos?.find((p) => p.activo) ??
    null

  return (
    <div className="flex flex-col gap-6 lg:flex-row">
      <nav aria-label="Partidas" className="lg:w-72 lg:shrink-0">
        <h1 className="font-condensed text-2xl font-bold">Bases de medición y pago</h1>
        <p className="mt-1 text-sm text-ink-2">Cómo se mide y se paga cada partida.</p>
        {resumen.error ? (
          <div className="mt-4">
            <Aviso>{mensajeDeError(resumen.error)}</Aviso>
          </div>
        ) : !resumen.datos ? (
          <Cargando texto="Cargando partidas…" />
        ) : resumen.datos.length === 0 ? (
          <p className="mt-4 text-ink-2">El proyecto aún no tiene partidas.</p>
        ) : (
          <ul className="mt-4 flex flex-col gap-1">
            {resumen.datos.map((p) => (
              <li key={p.partida_id}>
                <a
                  href={href(`/bmp/${p.partida_id}`)}
                  aria-current={p.partida_id === elegida?.partida_id ? 'page' : undefined}
                  className={`flex items-start gap-2 rounded-md border px-3 py-2 text-sm ${foco} ${
                    p.partida_id === elegida?.partida_id
                      ? 'border-primary bg-primary-soft'
                      : 'border-transparent hover:border-line hover:bg-surface'
                  }`}
                >
                  <span className="font-mono text-ink">{p.codigo}</span>
                  <span className="flex-1 text-ink-2">{p.descripcion}</span>
                  {p.version === null ? <Chip tono="alerta">Sin BMP</Chip> : <Chip>v{p.version}</Chip>}
                </a>
              </li>
            ))}
          </ul>
        )}
      </nav>
      <div className="min-w-0 flex-1">
        {elegida && (
          <DetalleBmp
            key={elegida.partida_id}
            me={me}
            proyectoId={proyectoId}
            partida={elegida}
            onGuardado={resumen.recargar}
          />
        )}
      </div>
    </div>
  )
}

function DetalleBmp({
  me,
  proyectoId,
  partida,
  onGuardado,
}: {
  me: Me
  proyectoId: number
  partida: PartidaConBmp
  onGuardado: () => void
}) {
  const editable = puede(me, 'bmp', 'editar')
  const versiones = useDatos<Bmp[]>(`/partidas/${partida.partida_id}/bmp/versiones`)
  const plantillas = useDatos<Plantilla[]>(editable ? `/proyectos/${proyectoId}/plantillas-bmp` : null)
  const [verVersion, setVerVersion] = useState<number | null>(null)
  // El formulario se vuelve a montar con la versión nueva; el aviso de éxito vive aquí para no perderse.
  const [exito, setExito] = useState<string | null>(null)
  const idHistorial = useId()

  if (versiones.error) return <Aviso>{mensajeDeError(versiones.error)}</Aviso>
  if (!versiones.datos) return <Cargando texto="Cargando la BMP…" />

  const ultima = versiones.datos[0] ?? null
  const mostrada = versiones.datos.find((v) => v.version === verVersion) ?? ultima
  const esHistorica = mostrada !== null && mostrada !== ultima

  return (
    <section aria-labelledby="titulo-bmp" className="flex flex-col gap-4">
      <header className="flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1">
          <h2 id="titulo-bmp" className="font-condensed text-xl font-semibold">
            <span className="font-mono">{partida.codigo}</span> · {partida.descripcion}
          </h2>
          <p className="mt-1 text-sm text-ink-2">
            {ultima
              ? `Versión ${ultima.version}, vigente desde el ${formatear(ultima.vigente_desde, 'fecha')}.`
              : 'Esta partida aún no tiene BMP.'}
            {!editable && ' Solo lectura para tu rol.'}
          </p>
        </div>
        {versiones.datos.length > 1 && (
          <div className="flex flex-col gap-1">
            <label htmlFor={idHistorial} className="flex items-center gap-1 text-sm font-medium">
              <History aria-hidden className="size-4" /> Historial
            </label>
            <select
              id={idHistorial}
              value={mostrada?.version ?? ''}
              onChange={(e) => {
                setExito(null)
                setVerVersion(Number(e.target.value))
              }}
              className={entrada}
            >
              {versiones.datos.map((v) => (
                <option key={v.version} value={v.version}>
                  Versión {v.version} · desde {formatear(v.vigente_desde, 'fecha')}
                  {v === ultima ? ' (actual)' : ''}
                </option>
              ))}
            </select>
          </div>
        )}
      </header>

      {exito && <Aviso tipo="exito">{exito}</Aviso>}

      {esHistorica && (
        <Aviso tipo="info">
          Estás viendo la versión {mostrada.version}. Los EDP calculados con ella la conservan aunque la BMP
          cambie.
        </Aviso>
      )}

      {(!editable || esHistorica) && mostrada && <VistaBmp partida={partida} bmp={mostrada} />}
      {editable && !esHistorica && (
        <FormularioBmp
          key={`${mostrada?.id ?? 'nueva'}`}
          partida={partida}
          base={mostrada}
          ultima={ultima}
          plantillas={plantillas.datos ?? []}
          onGuardado={(mensaje) => {
            setExito(mensaje)
            setVerVersion(null)
            versiones.recargar()
            onGuardado()
          }}
        />
      )}
    </section>
  )
}

function FormularioBmp({
  partida,
  base,
  ultima,
  plantillas,
  onGuardado,
}: {
  partida: PartidaConBmp
  base: Bmp | null
  ultima: Bmp | null
  plantillas: Plantilla[]
  onGuardado: (mensaje: string) => void
}) {
  const [criterio, setCriterio] = useState(base?.criterio_medicion ?? '')
  const [unidad, setUnidad] = useState(base?.unidad ?? partida.unidad)
  const [vigente, setVigente] = useState(() => {
    const minimo = ultima?.vigente_desde ?? ''
    const fecha = hoy()
    return fecha < minimo ? minimo : fecha
  })
  const [filas, setFilas] = useState<Fila[]>(() =>
    base ? base.sub_etapas.map(aFila) : [filaVacia()],
  )
  const [errores, setErrores] = useState<Record<string, string>>({})
  const [aviso, setAviso] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)
  const [plantilla, setPlantilla] = useState('')
  const idPlantilla = useId()

  const sumaPago = useMemo(() => filas.reduce((s, f) => s + numero(f.pct_pago), 0), [filas])
  const sumaFisico = useMemo(() => filas.reduce((s, f) => s + numero(f.pct_fisico), 0), [filas])
  const redondear = (n: number) => Math.round(n * 100) / 100
  const falta = redondear(100 - sumaPago)
  const pagoCompleto = falta === 0

  function cambiar(clave: number, cambios: Partial<Fila>) {
    setFilas((actual) => actual.map((f) => (f.clave === clave ? { ...f, ...cambios } : f)))
  }

  async function guardar(e: FormEvent) {
    e.preventDefault()
    if (!pagoCompleto) return
    setOcupado(true)
    setErrores({})
    setAviso(null)
    const cuerpo = {
      criterio_medicion: criterio,
      unidad,
      vigente_desde: vigente || null,
      sub_etapas: filas.map((f) => ({
        nombre: f.nombre,
        criterio: f.criterio.trim() || null,
        pct_fisico: numero(f.pct_fisico),
        pct_pago: numero(f.pct_pago),
        evidencia: f.evidencia,
        evidencia_detalle: f.evidencia_detalle.trim() || null,
        documento_exigido: f.documento_exigido.trim() || null,
        pct_pago_sin_documento:
          f.documento_exigido.trim() && f.pct_pago_sin_documento.trim()
            ? numero(f.pct_pago_sin_documento)
            : null,
      })),
    }
    try {
      const nueva = await api<Bmp>('PUT', `/partidas/${partida.partida_id}/bmp`, cuerpo)
      onGuardado(`Se guardó la versión ${nueva.version}.`)
    } catch (error) {
      const porCampo = erroresPorCampo(error)
      setErrores(porCampo)
      setAviso(Object.keys(porCampo).length ? 'Revisa los campos marcados.' : mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  async function aplicarPlantilla() {
    if (!plantilla) return
    setOcupado(true)
    setAviso(null)
    try {
      const nueva = await api<Bmp>('POST', `/partidas/${partida.partida_id}/bmp/plantilla`, {
        plantilla_id: Number(plantilla),
        vigente_desde: vigente || null,
      })
      onGuardado(`Se aplicó la plantilla como versión ${nueva.version}. Ajústala si hace falta.`)
    } catch (error) {
      setAviso(erroresPorCampo(error).vigente_desde ?? mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  const celda = `${entrada} min-w-0`
  const errorFila = (i: number, campo: string) => errores[`sub_etapas.${i}.${campo}`]

  return (
    <form onSubmit={guardar} noValidate className="flex flex-col gap-4">
      {aviso && <Aviso>{aviso}</Aviso>}

      <div className="grid gap-4 rounded-md border border-line-strong bg-surface p-4 md:grid-cols-[1fr_8rem_11rem]">
        <Campo etiqueta="Criterio de medición" obligatorio error={errores.criterio_medicion}>
          {(props) => (
            <textarea
              {...props}
              rows={2}
              value={criterio}
              onChange={(e) => setCriterio(e.target.value)}
              className={`${entrada} h-auto py-2`}
            />
          )}
        </Campo>
        <Campo etiqueta="Unidad" obligatorio error={errores.unidad}>
          {(props) => (
            <input
              {...props}
              value={unidad}
              onChange={(e) => setUnidad(e.target.value)}
              className={entrada}
            />
          )}
        </Campo>
        <Campo
          etiqueta="Vigente desde"
          error={errores.vigente_desde}
          ayuda={ultima ? `Desde el ${formatear(ultima.vigente_desde, 'fecha')} en adelante` : undefined}
        >
          {(props) => (
            <input
              {...props}
              type="date"
              min={ultima?.vigente_desde}
              value={vigente}
              onChange={(e) => setVigente(e.target.value)}
              className={entrada}
            />
          )}
        </Campo>
      </div>

      <div className="overflow-x-auto rounded-md border border-line-strong bg-surface">
        <table className="w-full min-w-[960px] border-collapse text-left text-sm">
          <caption className="sr-only">Sub-etapas de la partida {partida.codigo}</caption>
          <thead className="bg-canvas font-condensed text-ink-2">
            <tr>
              <th scope="col" className="w-8 border-b border-line-strong px-2 py-2 font-medium">
                #
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 font-medium">
                Sub-etapa
              </th>
              <th scope="col" className="w-24 border-b border-line-strong px-2 py-2 text-right font-medium">
                % físico
              </th>
              <th scope="col" className="w-24 border-b border-line-strong px-2 py-2 text-right font-medium">
                % de pago
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 font-medium">
                Evidencia exigida
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 font-medium">
                Documento que condiciona el pago
              </th>
              <th scope="col" className="w-28 border-b border-line-strong px-2 py-2 text-right font-medium">
                % sin documento
              </th>
              <th scope="col" className="w-12 border-b border-line-strong px-2 py-2">
                <span className="sr-only">Quitar</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {filas.map((f, i) => (
              <tr key={f.clave} className="border-b border-line-soft align-top last:border-b-0">
                <td className="px-2 py-2 font-mono text-ink-3">{i + 1}</td>
                <td className="px-2 py-2">
                  <input
                    aria-label={`Nombre de la sub-etapa ${i + 1}`}
                    aria-invalid={errorFila(i, 'nombre') ? true : undefined}
                    value={f.nombre}
                          onChange={(e) => cambiar(f.clave, { nombre: e.target.value })}
                    className={celda}
                  />
                  <input
                    aria-label={`Cómo se reconoce la sub-etapa ${i + 1} (opcional)`}
                    placeholder="Cómo se reconoce en terreno (opcional)"
                    value={f.criterio}
                          onChange={(e) => cambiar(f.clave, { criterio: e.target.value })}
                    className={`${celda} mt-1 text-sm`}
                  />
                  {errorFila(i, 'nombre') && <p className="mt-1 text-danger">{errorFila(i, 'nombre')}</p>}
                </td>
                {(['pct_fisico', 'pct_pago'] as const).map((campo) => (
                  <td key={campo} className="px-2 py-2">
                    <input
                      aria-label={`${campo === 'pct_pago' ? '% de pago' : '% físico'} de la sub-etapa ${i + 1}`}
                      aria-invalid={errorFila(i, campo) ? true : undefined}
                      inputMode="decimal"
                      value={f[campo]}
                              onChange={(e) => cambiar(f.clave, { [campo]: e.target.value })}
                      className={`${celda} text-right tabular-nums`}
                    />
                    {errorFila(i, campo) && <p className="mt-1 text-danger">{errorFila(i, campo)}</p>}
                  </td>
                ))}
                <td className="px-2 py-2">
                  <fieldset className="flex flex-wrap gap-x-3 gap-y-1">
                    <legend className="sr-only">Evidencia exigida en la sub-etapa {i + 1}</legend>
                    {EVIDENCIAS.map((ev) => (
                      <label key={ev.valor} className="flex min-h-9 items-center gap-1">
                        <input
                          type="checkbox"
                          checked={f.evidencia.includes(ev.valor)}
                                      onChange={(e) =>
                            cambiar(f.clave, {
                              evidencia: e.target.checked
                                ? [...f.evidencia, ev.valor]
                                : f.evidencia.filter((x) => x !== ev.valor),
                            })
                          }
                          className={`size-4 accent-primary ${foco}`}
                        />
                        {ev.texto}
                      </label>
                    ))}
                  </fieldset>
                  <input
                    aria-label={`Detalle de la evidencia de la sub-etapa ${i + 1}`}
                    placeholder="Detalle, por ejemplo: foto de marcas"
                    value={f.evidencia_detalle}
                          onChange={(e) => cambiar(f.clave, { evidencia_detalle: e.target.value })}
                    className={`${celda} mt-1 text-sm`}
                  />
                </td>
                <td className="px-2 py-2">
                  <input
                    aria-label={`Documento que condiciona el pago de la sub-etapa ${i + 1}`}
                    placeholder="Ninguno"
                    value={f.documento_exigido}
                          onChange={(e) => cambiar(f.clave, { documento_exigido: e.target.value })}
                    className={celda}
                  />
                </td>
                <td className="px-2 py-2">
                  <input
                    aria-label={`% de la sub-etapa ${i + 1} que se paga sin el documento`}
                    aria-invalid={errorFila(i, 'pct_pago_sin_documento') ? true : undefined}
                    inputMode="decimal"
                    placeholder={f.documento_exigido.trim() ? '0' : '—'}
                    value={f.documento_exigido.trim() ? f.pct_pago_sin_documento : ''}
                    disabled={!f.documento_exigido.trim()}
                    onChange={(e) => cambiar(f.clave, { pct_pago_sin_documento: e.target.value })}
                    className={`${celda} text-right tabular-nums`}
                  />
                  {errorFila(i, 'pct_pago_sin_documento') && (
                    <p className="mt-1 text-danger">{errorFila(i, 'pct_pago_sin_documento')}</p>
                  )}
                </td>
                <td className="px-2 py-2">
                  <button
                    type="button"
                    aria-label={`Quitar la sub-etapa ${i + 1}`}
                    disabled={filas.length === 1}
                    onClick={() => setFilas((actual) => actual.filter((x) => x.clave !== f.clave))}
                    className={`flex size-11 items-center justify-center rounded-md text-ink-2 hover:bg-danger-soft hover:text-danger disabled:text-ink-disabled sm:size-9 ${foco}`}
                  >
                    <Trash2 aria-hidden className="size-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t border-line-strong bg-canvas font-medium">
              <th scope="row" colSpan={2} className="px-2 py-2 text-right">
                Suma
              </th>
              <td className="px-2 py-2 text-right tabular-nums">{formatoPorcentaje(redondear(sumaFisico))}</td>
              <td className={`px-2 py-2 text-right tabular-nums ${pagoCompleto ? 'text-success' : 'text-danger'}`}>
                {formatoPorcentaje(redondear(sumaPago))}
              </td>
              <td colSpan={4} />
            </tr>
          </tfoot>
        </table>
      </div>

      <p
        role="status"
        className={`flex items-center gap-2 font-medium ${pagoCompleto ? 'text-success' : 'text-danger'}`}
      >
        {pagoCompleto ? (
          <CircleCheck aria-hidden className="size-4" />
        ) : (
          <CircleAlert aria-hidden className="size-4" />
        )}
        {pagoCompleto
          ? 'Los % de pago suman 100 %.'
          : falta > 0
            ? `Los % de pago suman ${formatoPorcentaje(redondear(sumaPago))}: faltan ${formatoPorcentaje(falta)} para 100 %.`
            : `Los % de pago suman ${formatoPorcentaje(redondear(sumaPago))}: sobran ${formatoPorcentaje(-falta)}.`}
        {errores.sub_etapas && <span>{errores.sub_etapas}</span>}
      </p>

      <div className="flex flex-wrap items-end gap-3">
        <button
          type="button"
          onClick={() => setFilas((actual) => [...actual, filaVacia()])}
          className={botonSecundario}
        >
          <Plus aria-hidden className="size-4" />
          Agregar sub-etapa
        </button>
        <button type="submit" disabled={!pagoCompleto || ocupado} className={botonPrimario}>
          {ocupado ? 'Guardando…' : `Guardar como versión ${(ultima?.version ?? 0) + 1}`}
        </button>
        {plantillas.length > 0 && (
          <div className="ml-auto flex items-end gap-2">
            <div className="flex flex-col gap-1">
              <label htmlFor={idPlantilla} className="text-sm font-medium">
                Partir de una plantilla
              </label>
              <select
                id={idPlantilla}
                value={plantilla}
                onChange={(e) => setPlantilla(e.target.value)}
                className={entrada}
              >
                <option value="">Elegir plantilla</option>
                {plantillas.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.nombre} ({p.unidad})
                  </option>
                ))}
              </select>
            </div>
            <button
              type="button"
              disabled={!plantilla || ocupado}
              onClick={aplicarPlantilla}
              className={botonSecundario}
            >
              Aplicar plantilla
            </button>
          </div>
        )}
      </div>
      {!pagoCompleto && (
        <p className="text-sm text-ink-3">El botón Guardar se activa cuando los % de pago suman 100 %.</p>
      )}
    </form>
  )
}

/** BMP en solo lectura: texto legible en vez de campos deshabilitados (mandante, gerencia, versiones antiguas). */
function VistaBmp({ partida, bmp }: { partida: PartidaConBmp; bmp: Bmp }) {
  const suma = (clave: 'pct_fisico' | 'pct_pago') =>
    Math.round(bmp.sub_etapas.reduce((s, e) => s + e[clave], 0) * 100) / 100
  const celda = 'px-2 py-2'
  const numero = `${celda} text-right font-condensed tabular-nums`
  return (
    <div className="flex flex-col gap-4">
      <dl className="grid gap-4 rounded-md border border-line-strong bg-surface p-4 md:grid-cols-4">
        <div className="md:col-span-3">
          <dt className="text-sm text-ink-3">Criterio de medición</dt>
          <dd className="mt-1 text-ink">{bmp.criterio_medicion}</dd>
        </div>
        <div>
          <dt className="text-sm text-ink-3">Unidad</dt>
          <dd className="mt-1 font-mono text-ink">{bmp.unidad}</dd>
        </div>
      </dl>
      <div className="overflow-x-auto rounded-md border border-line-strong bg-surface">
        <table className="w-full border-collapse text-left text-sm">
          <caption className="sr-only">Sub-etapas de la partida {partida.codigo}</caption>
          <thead className="bg-canvas font-condensed text-ink-2">
            <tr>
              <th scope="col" className="w-8 border-b border-line-strong px-2 py-2 font-semibold">
                #
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 font-semibold">
                Sub-etapa
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 text-right font-semibold">
                % físico
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 text-right font-semibold">
                % de pago
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 font-semibold">
                Evidencia exigida
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 font-semibold">
                Documento que condiciona el pago
              </th>
              <th scope="col" className="border-b border-line-strong px-2 py-2 text-right font-semibold">
                % sin documento
              </th>
            </tr>
          </thead>
          <tbody>
            {bmp.sub_etapas.map((e, i) => (
              <tr key={`${e.orden ?? i}-${e.nombre}`} className="border-b border-line-soft align-top last:border-b-0">
                <td className={`${celda} font-mono text-ink-3`}>{i + 1}</td>
                <td className={celda}>
                  <p className="font-medium text-ink">{e.nombre}</p>
                  {e.criterio && <p className="mt-1 text-ink-2">{e.criterio}</p>}
                </td>
                <td className={numero}>{formatoPorcentaje(e.pct_fisico)}</td>
                <td className={numero}>{formatoPorcentaje(e.pct_pago)}</td>
                <td className={celda}>
                  <ul className="flex flex-wrap gap-x-3 gap-y-1">
                    {EVIDENCIAS.filter((ev) => e.evidencia.includes(ev.valor)).map((ev) => (
                      <li key={ev.valor} className="flex items-center gap-1 text-ink">
                        <Check aria-hidden className="size-4 text-success" />
                        {ev.texto}
                      </li>
                    ))}
                  </ul>
                  {e.evidencia_detalle && <p className="mt-1 text-ink-2">{e.evidencia_detalle}</p>}
                </td>
                <td className={`${celda} text-ink`}>{e.documento_exigido ?? 'Ninguno'}</td>
                <td className={numero}>
                  {e.documento_exigido ? formatoPorcentaje(e.pct_pago_sin_documento ?? 0) : '—'}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t border-line-strong bg-canvas font-medium">
              <th scope="row" colSpan={2} className="px-2 py-2 text-right">
                Suma
              </th>
              <td className={numero}>{formatoPorcentaje(suma('pct_fisico'))}</td>
              <td className={numero}>{formatoPorcentaje(suma('pct_pago'))}</td>
              <td colSpan={3} />
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  )
}
