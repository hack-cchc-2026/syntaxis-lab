import type { Me } from '@syntaxis/shared'
import { Plus, Search, Trash2 } from 'lucide-react'
import { type FormEvent, useCallback, useId, useMemo, useState } from 'react'

import { api, erroresPorCampo, mensajeDeError } from '../lib/api'
import { useDatos, useVarias } from '../lib/datos'
import { formatear, formatoMonto, normalizar } from '../lib/formato'
import { puede } from '../lib/permisos'
import { botonPeligro, botonPrimario, botonSecundario, entrada, foco, lectura } from '../ui/clases'
import { Aviso, Campo, Cargando, Chip, Confirmar, PanelLateral, type PropsCampo } from '../ui/componentes'
import {
  type CampoForm,
  type ConfigMantenedor,
  FUENTES,
  type NombreFuente,
  type Registro,
} from './config'

interface Props {
  config: ConfigMantenedor
  me: Me
  proyectoId: number
}

type Panel = { modo: 'crear' } | { modo: 'editar'; registro: Registro } | null

/** Patrón único de mantenedor: tabla con búsqueda y filtro, panel lateral y confirmación. */
export function Mantenedor({ config, me, proyectoId }: Props) {
  const permisos = {
    crear: puede(me, 'mantenedores', 'crear'),
    editar: puede(me, 'mantenedores', 'editar'),
    eliminar: puede(me, 'mantenedores', 'eliminar'),
  }

  const nombresFuentes = useMemo(() => {
    const nombres = new Set<NombreFuente>()
    for (const c of config.columnas) if (c.fuente) nombres.add(c.fuente)
    for (const c of config.campos) if (c.fuente) nombres.add(c.fuente)
    if (config.padre) nombres.add(config.padre.fuente)
    return Object.fromEntries([...nombres].map((n) => [n, FUENTES[n].ruta(proyectoId)]))
  }, [config, proyectoId])
  const fuentes = useVarias<Registro[]>(nombresFuentes)

  const padres = config.padre ? (fuentes.datos[config.padre.fuente] ?? null) : null
  const [padreElegido, setPadreElegido] = useState<number | null>(null)
  const padre =
    padres?.find((p) => p.id === padreElegido) ?? padres?.find((p) => p.activo !== false) ?? null

  const [inactivos, setInactivos] = useState(false)
  const [busqueda, setBusqueda] = useState('')
  const idPadre = useId()
  const idBuscar = useId()
  const [panel, setPanel] = useState<Panel>(null)
  const [resultado, setResultado] = useState<string | null>(null)

  const base = config.padre
    ? padre && `/${config.padre.ruta}/${padre.id}/${config.ruta}`
    : `/proyectos/${proyectoId}/${config.ruta}`
  const lista = useDatos<Registro[]>(base ? `${base}${inactivos ? '?incluir_inactivos=true' : ''}` : null)

  const rutaItem = (id: number) =>
    config.global ? `/proyectos/${proyectoId}/${config.ruta}/${id}` : `/${config.ruta}/${id}`

  const moneda = typeof padre?.moneda === 'string' ? padre.moneda : undefined
  const tieneActivo = lista.datos?.some((r) => 'activo' in r) ?? false

  const filas = useMemo(() => {
    const registros = lista.datos ?? []
    const q = normalizar(busqueda.trim())
    if (!q) return registros
    return registros.filter((r) =>
      config.buscarEn.some((c) => normalizar(String(r[c] ?? '')).includes(q)),
    )
  }, [lista.datos, busqueda, config.buscarEn])

  const total = config.columnas.some((c) => c.clave === 'total')
    ? filas.reduce((suma, r) => suma + Number(r.total ?? 0), 0)
    : null

  function textoCelda(r: Registro, clave: string): string {
    const columna = config.columnas.find((c) => c.clave === clave)
    const valor = r[clave]
    if (!columna) return String(valor ?? '')
    if (columna.opciones) {
      return columna.opciones.find((o) => o.valor === valor)?.texto ?? formatear(valor)
    }
    if (columna.fuente) {
      const referido = fuentes.datos[columna.fuente]?.find((f) => f.id === valor)
      return referido ? FUENTES[columna.fuente].etiqueta(referido) : formatear(valor)
    }
    return formatear(valor, columna.formato, moneda)
  }

  const alGuardar = useCallback(
    (mensaje: string) => {
      setPanel(null)
      setResultado(mensaje)
      lista.recargar()
      fuentes.recargar()
    },
    [lista, fuentes],
  )
  const cerrarPanel = useCallback(() => setPanel(null), [])

  const numericas = new Set(['numero', 'monto', 'pct'])

  return (
    <section aria-labelledby={`titulo-${config.id}`} className="flex flex-col gap-4">
      <header className="flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1">
          <h1 id={`titulo-${config.id}`} className="font-condensed text-2xl font-bold">
            {config.titulo}
          </h1>
          <p className="mt-1 text-ink-2">{config.descripcion}</p>
        </div>
        {permisos.crear && (
          <button
            type="button"
            disabled={Boolean(config.padre && !padre)}
            onClick={() => {
              setResultado(null)
              setPanel({ modo: 'crear' })
            }}
            className={botonPrimario}
          >
            <Plus aria-hidden className="size-4" />
            {config.nuevo}
          </button>
        )}
      </header>

      <div className="flex flex-wrap items-end gap-4">
        {config.padre && (
          <div className="flex flex-col gap-1">
            <label htmlFor={idPadre} className="text-sm font-medium">
              {config.padre.titulo}
            </label>
            <select
              id={idPadre}
              value={padre?.id ?? ''}
              onChange={(e) => setPadreElegido(Number(e.target.value))}
              className={`${entrada} min-w-64`}
            >
              {(padres ?? []).map((p) => (
                <option key={p.id} value={p.id}>
                  {FUENTES[config.padre!.fuente].etiqueta(p)}
                  {p.activo === false ? ' (inactivo)' : ''}
                </option>
              ))}
            </select>
          </div>
        )}
        {config.buscarEn.length > 0 && (
          <div className="flex flex-col gap-1">
            <label htmlFor={idBuscar} className="text-sm font-medium">
              Buscar
            </label>
            <span className="relative">
              <Search aria-hidden className="absolute top-1/2 left-2 size-4 -translate-y-1/2 text-ink-3" />
              <input
                id={idBuscar}
                type="search"
                value={busqueda}
                onChange={(e) => setBusqueda(e.target.value)}
                className={`${entrada} min-w-56 pl-8`}
              />
            </span>
          </div>
        )}
        {tieneActivo && (
          <label className="flex h-11 items-center gap-2 text-sm sm:h-9">
            <input
              type="checkbox"
              checked={inactivos}
              onChange={(e) => setInactivos(e.target.checked)}
              className={`size-4 accent-primary ${foco}`}
            />
            Mostrar inactivos
          </label>
        )}
      </div>

      {resultado && <Aviso tipo="exito">{resultado}</Aviso>}

      {config.padre && padres && padres.length === 0 ? (
        <Aviso tipo="info">
          Primero crea un registro en {config.padre.titulo.toLowerCase()}s para cargar{' '}
          {config.titulo.toLowerCase()}.
        </Aviso>
      ) : lista.error ? (
        <Aviso
          accion={
            <button type="button" onClick={lista.recargar} className={botonSecundario}>
              Reintentar
            </button>
          }
        >
          {mensajeDeError(lista.error)}
        </Aviso>
      ) : lista.cargando || !lista.datos ? (
        <Cargando texto={`Cargando ${config.titulo.toLowerCase()}…`} />
      ) : filas.length === 0 ? (
        <p className="rounded-md border border-dashed border-line-strong bg-surface p-6 text-ink-2">
          {busqueda
            ? `Sin resultados para "${busqueda}".`
            : `Aún no hay ${config.titulo.toLowerCase()}.${permisos.crear ? ' Crea el primero con el botón de arriba.' : ''}`}
        </p>
      ) : (
        <div className="overflow-x-auto rounded-md border border-line-strong bg-surface">
          <table className="w-full border-collapse text-left">
            <thead className="bg-canvas text-sm text-ink-2">
              <tr>
                {config.columnas.map((c) => (
                  <th
                    key={c.clave}
                    scope="col"
                    className={`border-b border-line-strong px-3 py-2 font-medium ${numericas.has(c.formato ?? '') ? 'text-right' : ''}`}
                  >
                    {c.titulo}
                  </th>
                ))}
                {tieneActivo && (
                  <th scope="col" className="border-b border-line-strong px-3 py-2 font-medium">
                    <span className="sr-only">Estado</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {filas.map((r) => (
                <tr key={r.id} className="border-b border-line-soft last:border-b-0 hover:bg-canvas">
                  {config.columnas.map((c, i) => {
                    const texto = textoCelda(r, c.clave)
                    const clases = `px-3 py-2 ${numericas.has(c.formato ?? '') ? 'text-right font-condensed tabular-nums' : ''} ${c.formato === 'codigo' ? 'font-mono text-sm whitespace-nowrap' : ''}`
                    return (
                      <td key={c.clave} className={clases}>
                        {i === 0 ? (
                          <button
                            type="button"
                            onClick={() => {
                              setResultado(null)
                              setPanel({ modo: 'editar', registro: r })
                            }}
                            className={`rounded-sm text-left text-primary underline-offset-2 hover:underline ${foco}`}
                          >
                            {texto}
                          </button>
                        ) : (
                          texto
                        )}
                      </td>
                    )
                  })}
                  {tieneActivo && (
                    <td className="px-3 py-2">{r.activo === false && <Chip tono="alerta">Inactivo</Chip>}</td>
                  )}
                </tr>
              ))}
            </tbody>
            {total !== null && (
              <tfoot>
                <tr className="border-t border-line-strong bg-canvas font-medium">
                  <th scope="row" colSpan={config.columnas.length - 1} className="px-3 py-2 text-right">
                    Total {busqueda ? 'de lo filtrado' : `del ${config.padre?.titulo.toLowerCase() ?? 'listado'}`}
                  </th>
                  <td className="px-3 py-2 text-right tabular-nums">{formatoMonto(total, moneda)}</td>
                  {tieneActivo && <td />}
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      )}

      {panel && (
        <Formulario
          key={panel.modo === 'editar' ? panel.registro.id : 'nuevo'}
          config={config}
          panel={panel}
          fuentes={fuentes.datos}
          rutaLista={base ?? ''}
          rutaItem={rutaItem}
          permisos={permisos}
          onGuardado={alGuardar}
          onCerrar={cerrarPanel}
        />
      )}
    </section>
  )
}

function valorInicial(campo: CampoForm, registro?: Registro): string {
  if (!registro) return campo.defecto ?? ''
  const valor = registro[campo.nombre]
  if (valor === null || valor === undefined) return ''
  return campo.tipo === 'hora' ? String(valor).slice(0, 5) : String(valor)
}

function convertir(campo: CampoForm, texto: string): unknown {
  const limpio = texto.trim()
  if (limpio === '') return null
  if (campo.tipo === 'numero') {
    // Formato chileno: punto de miles y coma decimal ("1.850.000,5"); un número con punto
    // decimal y sin coma ("12.5") se deja tal cual.
    const chileno = limpio.includes(',') || /^\d{1,3}(\.\d{3})+$/.test(limpio)
    const normal = chileno ? limpio.replace(/\./g, '').replace(',', '.') : limpio
    const n = Number(normal)
    return Number.isNaN(n) ? limpio : n
  }
  if (campo.tipo === 'fuente') return Number(limpio)
  return limpio
}

function Formulario({
  config,
  panel,
  fuentes,
  rutaLista,
  rutaItem,
  permisos,
  onGuardado,
  onCerrar,
}: {
  config: ConfigMantenedor
  panel: Exclude<Panel, null>
  fuentes: Record<string, Registro[]>
  rutaLista: string
  rutaItem: (id: number) => string
  permisos: { crear: boolean; editar: boolean; eliminar: boolean }
  onGuardado: (mensaje: string) => void
  onCerrar: () => void
}) {
  const registro = panel.modo === 'editar' ? panel.registro : undefined
  const soloLectura = panel.modo === 'editar' ? !permisos.editar : !permisos.crear
  const [valores, setValores] = useState<Record<string, string>>(() =>
    Object.fromEntries(config.campos.map((c) => [c.nombre, valorInicial(c, registro)])),
  )
  const [activo, setActivo] = useState(registro?.activo !== false)
  const [errores, setErrores] = useState<Record<string, string>>({})
  const [errorGeneral, setErrorGeneral] = useState<string | null>(null)
  const [ocupado, setOcupado] = useState(false)
  const [confirmando, setConfirmando] = useState(false)

  const titulo = registro
    ? `${soloLectura ? 'Ver' : 'Editar'} ${config.singular}`
    : config.nuevo

  async function guardar(e: FormEvent) {
    e.preventDefault()
    setOcupado(true)
    setErrores({})
    setErrorGeneral(null)
    const cuerpo: Record<string, unknown> = {}
    for (const campo of config.campos) {
      const valor = convertir(campo, valores[campo.nombre] ?? '')
      if (valor !== null || registro) cuerpo[campo.nombre] = valor
    }
    if (registro && 'activo' in registro) cuerpo.activo = activo
    try {
      if (registro) await api('PATCH', rutaItem(registro.id), cuerpo)
      else await api('POST', rutaLista, cuerpo)
      onGuardado(registro ? 'Cambios guardados.' : `Se creó ${config.singular}.`)
    } catch (error) {
      const porCampo = erroresPorCampo(error)
      setErrores(porCampo)
      const conocidos = new Set(config.campos.map((c) => c.nombre))
      const sinCampo = Object.entries(porCampo).filter(([c]) => !conocidos.has(c))
      if (Object.keys(porCampo).length === 0) setErrorGeneral(mensajeDeError(error))
      else if (sinCampo.length > 0) setErrorGeneral(sinCampo.map(([, m]) => m).join('. '))
    } finally {
      setOcupado(false)
    }
  }

  async function eliminar() {
    if (!registro) return
    setOcupado(true)
    try {
      const { resultado } = await api<{ resultado: string }>('DELETE', rutaItem(registro.id))
      onGuardado(
        resultado === 'desactivado'
          ? 'El registro quedó inactivo porque tiene otros registros asociados. Se conserva su historia y ya no aparece para elegir en otros formularios.'
          : 'Se eliminó el registro.',
      )
    } catch (error) {
      setConfirmando(false)
      setErrorGeneral(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  const idFormulario = `form-${config.id}`
  return (
    <PanelLateral
      titulo={titulo}
      onCerrar={onCerrar}
      pie={
        <>
          {!soloLectura && (
            <button type="submit" form={idFormulario} disabled={ocupado} className={botonPrimario}>
              {ocupado ? 'Guardando…' : 'Guardar'}
            </button>
          )}
          <button type="button" onClick={onCerrar} className={botonSecundario}>
            {soloLectura ? 'Cerrar' : 'Cancelar'}
          </button>
          {registro && permisos.eliminar && (
            <button
              type="button"
              onClick={() => setConfirmando(true)}
              className={`${botonPeligro} ml-auto`}
            >
              <Trash2 aria-hidden className="size-4" />
              Eliminar
            </button>
          )}
        </>
      }
    >
      <form id={idFormulario} onSubmit={guardar} noValidate className="flex flex-col gap-4">
        {errorGeneral && <Aviso>{errorGeneral}</Aviso>}
        {!soloLectura && config.campos.some((c) => c.obligatorio) && (
          <p className="text-sm text-ink-3">Los campos con * son obligatorios.</p>
        )}
        {config.campos.map((campo) => (
          <Campo
            key={campo.nombre}
            etiqueta={campo.etiqueta}
            obligatorio={campo.obligatorio}
            ayuda={campo.ayuda}
            error={errores[campo.nombre]}
          >
            {(props) => (
              <Control
                campo={campo}
                valor={valores[campo.nombre] ?? ''}
                fuentes={fuentes}
                deshabilitado={soloLectura}
                onCambiar={(v) => setValores((actual) => ({ ...actual, [campo.nombre]: v }))}
                props={props}
              />
            )}
          </Campo>
        ))}
        {registro && 'activo' in registro && soloLectura && (
          <p className="text-ink">{activo ? 'Activo' : 'Inactivo'}</p>
        )}
        {registro && 'activo' in registro && !soloLectura && (
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={activo}
              onChange={(e) => setActivo(e.target.checked)}
              className={`size-4 accent-primary ${foco}`}
            />
            Activo (aparece al elegir {config.singular} en otros formularios)
          </label>
        )}
      </form>
      {confirmando && registro && (
        <Confirmar
          peligro
          textoOcupado="Eliminando…"
          titulo={`¿Eliminar ${config.singular}?`}
          mensaje="Si tiene registros asociados, como reportes o paquetes de trabajo, no se borra: queda inactivo y se conserva su historia."
          textoConfirmar="Eliminar"
          ocupado={ocupado}
          onConfirmar={eliminar}
          onCancelar={() => setConfirmando(false)}
        />
      )}
    </PanelLateral>
  )
}

function Control({
  campo,
  valor,
  fuentes,
  deshabilitado,
  onCambiar,
  props,
}: {
  campo: CampoForm
  valor: string
  fuentes: Record<string, Registro[]>
  deshabilitado: boolean
  onCambiar: (valor: string) => void
  props: PropsCampo
}) {
  if (campo.tipo === 'opciones' || campo.tipo === 'fuente') {
    const opciones =
      campo.tipo === 'opciones'
        ? (campo.opciones ?? [])
        : (fuentes[campo.fuente!] ?? [])
            .filter((r) => (r.activo !== false && (campo.filtro?.(r) ?? true)) || String(r.id) === valor)
            .map((r) => ({ valor: String(r.id), texto: FUENTES[campo.fuente!].etiqueta(r) }))
    if (deshabilitado) {
      const elegida = opciones.find((o) => o.valor === valor)
      return <LecturaCampo props={props} texto={elegida?.texto ?? 'Sin elegir'} />
    }
    return (
      <select
        {...props}
        value={valor}
        onChange={(e) => onCambiar(e.target.value)}
        className={entrada}
      >
        {(!campo.obligatorio || valor === '') && <option value="">Sin elegir</option>}
        {opciones.map((o) => (
          <option key={o.valor} value={o.valor}>
            {o.texto}
          </option>
        ))}
      </select>
    )
  }
  if (deshabilitado) {
    const texto = valor === '' ? '—' : campo.tipo === 'fecha' ? formatear(valor, 'fecha') : valor
    return <LecturaCampo props={props} texto={texto} />
  }
  // Los números van como texto con teclado decimal: así se puede escribir "1.850.000" o "12,5"
  // y la rueda del mouse no cambia un precio sin querer.
  const tipo = { texto: 'text', numero: 'text', fecha: 'date', hora: 'time' }[campo.tipo]
  return (
    <input
      {...props}
      type={tipo}
      inputMode={campo.tipo === 'numero' ? 'decimal' : undefined}
      value={valor}
      onChange={(e) => onCambiar(e.target.value)}
      className={`${entrada} ${campo.tipo === 'numero' ? 'tabular-nums' : ''}`}
    />
  )
}

/** Valor de un campo en modo solo lectura: texto legible que recibe foco y se puede seleccionar. */
function LecturaCampo({ props, texto }: { props: PropsCampo; texto: string }) {
  return (
    <output id={props.id} aria-describedby={props['aria-describedby']} tabIndex={0} className={lectura}>
      {texto}
    </output>
  )
}
