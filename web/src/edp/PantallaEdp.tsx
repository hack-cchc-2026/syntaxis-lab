import type { Me } from "@syntaxis/shared";
import {
  Check,
  CircleAlert,
  CircleCheck,
  ImageOff,
  ListChecks,
  LoaderCircle,
  RefreshCw,
  Send,
} from "lucide-react";
import {
  type FormEvent,
  type ReactNode,
  useId,
  useMemo,
  useState,
} from "react";

import { api, erroresPorCampo, mensajeDeError } from "../lib/api";
import { useDatos } from "../lib/datos";
import { formatear, formatoMonto, formatoPorcentaje } from "../lib/formato";
import { puede } from "../lib/permisos";
import { botonPrimario, botonSecundario, entrada, foco } from "../ui/clases";
import {
  Aviso,
  Campo,
  Cargando,
  Chip,
  Confirmar,
  PanelLateral,
} from "../ui/componentes";

// Estado de pago: vista del EDP y bandeja de revisión de oficina técnica (add-edp-review 3.1;
// RF-EDP-02, RF-EDP-03, RF-EDP-05). Los montos los calcula el backend; aquí solo se muestran.

interface Detalle {
  iwp: string;
  sub_etapa: number;
  nombre: string;
  avance: string;
  ganado: string;
  anterior: string;
  periodo: string;
  pendiente_documento: string;
  documento_faltante: string | null;
  pendiente_validacion: string;
  avance_id?: number;
  fecha?: string;
  estado?: string;
  confianza?: string | null;
  explicacion?: string | null;
  comentario?: string | null;
}

interface Linea {
  id: number;
  partida_id: number;
  codigo: string;
  descripcion: string;
  unidad: string;
  precio_unitario: number;
  cantidad_contrato: number;
  cantidad_anterior: number;
  cantidad_periodo: number;
  cantidad_acumulada: number;
  monto_periodo: number;
  monto_acumulado: number;
  pct_acumulado: number;
  pendiente_documento: number;
  sobre_contrato: boolean;
  detalle: Detalle[];
  requiere_revision: boolean;
  motivo_revision: string | null;
  decision_mandante: string;
}

interface EdpResumen {
  id: number;
  contrato_id: number;
  numero: number;
  revision: number;
  periodo_desde: string | null;
  corte: string;
  estado: string;
  moneda: string;
  uf_corte: number | null;
  bruto: number;
  reajuste: number;
  retencion: number;
  amortizacion: number;
  descuentos: number;
  neto: number;
  neto_clp: number | null;
}

interface EdpDelProyecto extends EdpResumen {
  contrato_codigo: string;
  contrato_nombre: string;
  por_revisar: number;
}

interface Edp extends EdpResumen {
  lineas: Linea[];
}

const ESTADO_EDP: Record<string, string> = {
  en_revision: "En revisión",
  enviado: "Enviado al mandante",
  aprobado: "Aprobado",
  observado: "Observado",
};

const ESTADO_AVANCE: Record<string, string> = {
  propuesto: "Propuesto por el agente",
  validado: "Validado",
  validado_parcial: "Validado parcial",
  respaldo_pedido: "Respaldo pedido",
  observado: "Observado",
};

const PENDIENTES = ["propuesto", "respaldo_pedido", "observado"];

const cantidad = new Intl.NumberFormat("es-CL", { maximumFractionDigits: 3 });
// La UF va con sus 2 decimales: con ese valor se calcula el reajuste.
const valorUf = new Intl.NumberFormat("es-CL", {
  style: "currency",
  currency: "CLP",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function pct(fraccion: string | number | null | undefined): string {
  if (fraccion === null || fraccion === undefined) return "—";
  return formatoPorcentaje(Math.round(Number(fraccion) * 1000) / 10);
}

export function PantallaEdp({
  me,
  proyectoId,
}: {
  me: Me;
  proyectoId: number;
}) {
  const lista = useDatos<EdpDelProyecto[]>(`/proyectos/${proyectoId}/edp`);
  const [elegido, setElegido] = useState<number | null>(null);
  const idSelector = useId();

  if (lista.error) return <Aviso>{mensajeDeError(lista.error)}</Aviso>;
  if (!lista.datos) return <Cargando texto="Cargando los estados de pago…" />;
  if (lista.datos.length === 0) {
    return (
      <section className="flex flex-col gap-4">
        <h1 className="font-condensed text-2xl font-semibold">
          Estado de pago
        </h1>
        <Aviso tipo="info">
          Aún no hay estados de pago. Se arman solos al día de corte del
          contrato.
        </Aviso>
      </section>
    );
  }
  const actual = lista.datos.find((e) => e.id === elegido) ?? lista.datos[0];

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
            onChange={(e) => setElegido(Number(e.target.value))}
            className={entrada}
          >
            {lista.datos.map((e) => (
              <option key={e.id} value={e.id}>
                EDP {e.numero}
                {e.revision ? ` rev. ${e.revision}` : ""} · corte{" "}
                {formatear(e.corte, "fecha")} ·{" "}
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
        onCambio={lista.recargar}
      />
    </section>
  );
}

type Ocupado = "lote" | "armar" | "enviar" | "decidir" | null;
type ErrorDecision = { campo: string | null; mensaje: string };

function Girando({
  activo,
  children,
}: {
  activo: boolean;
  children: ReactNode;
}) {
  return activo ? (
    <LoaderCircle aria-hidden className="size-4 animate-spin" />
  ) : (
    children
  );
}

function DetalleEdp({
  me,
  edpId,
  onCambio,
}: {
  me: Me;
  edpId: number;
  onCambio: () => void;
}) {
  const cargado = useDatos<Edp>(`/edp/${edpId}`);
  // Tras una decisión la API devuelve el EDP vuelto a armar; ese reemplaza al cargado.
  const [actualizado, setEdp] = useState<Edp | null>(null);
  const edp = actualizado ?? cargado.datos;
  const [filtro, setFiltro] = useState<"revisar" | "todas" | null>(null);
  const [abierta, setAbierta] = useState<number | null>(null);
  const [aviso, setAviso] = useState<{
    tipo: "exito" | "error";
    texto: string;
  } | null>(null);
  const [ocupado, setOcupado] = useState<Ocupado>(null);
  const [confirmarEnvio, setConfirmarEnvio] = useState(false);

  // Lo interno de oficina técnica (bandeja, confianza del agente, comentarios) no lo ve el mandante.
  const interno = puede(me, "revision_edp", "ver");
  const enRevision = edp?.estado === "en_revision";
  const puedeRevisar = puede(me, "revision_edp", "editar") && enRevision;
  const puedeEnviar = puede(me, "revision_edp", "aprobar") && enRevision;
  const porRevisar = useMemo(
    () => edp?.lineas.filter((l) => l.requiere_revision) ?? [],
    [edp],
  );
  const enLote = useMemo(
    () =>
      edp?.lineas
        .filter((l) => !l.requiere_revision)
        .flatMap((l) => l.detalle)
        .filter((d) => d.estado === "propuesto").length ?? 0,
    [edp],
  );

  if (cargado.error) return <Aviso>{mensajeDeError(cargado.error)}</Aviso>;
  if (!edp) return <Cargando texto="Cargando el EDP…" />;

  const vista = interno
    ? (filtro ?? (porRevisar.length > 0 && puedeRevisar ? "revisar" : "todas"))
    : "todas";
  const filas = vista === "revisar" ? porRevisar : edp.lineas;
  const linea = edp.lineas.find((l) => l.partida_id === abierta) ?? null;

  /** Ejecuta la acción; si falla devuelve el error para mostrarlo donde corresponde. */
  async function accion(
    cual: Ocupado,
    texto: string,
    llamada: () => Promise<Edp>,
  ): Promise<unknown> {
    setOcupado(cual);
    setAviso(null);
    try {
      const nuevo = await llamada();
      setEdp(nuevo);
      setAviso({ tipo: "exito", texto });
      onCambio();
      return null;
    } catch (error) {
      return error;
    } finally {
      setOcupado(null);
    }
  }

  async function enPagina(
    cual: Ocupado,
    texto: string,
    llamada: () => Promise<Edp>,
  ) {
    const error = await accion(cual, texto, llamada);
    if (error) setAviso({ tipo: "error", texto: mensajeDeError(error) });
  }

  async function decidir(
    cuerpo: Cuerpo,
    texto: string,
  ): Promise<ErrorDecision | null> {
    if (!linea) return null;
    const error = await accion("decidir", texto, () =>
      api<Edp>("POST", `/edp/${edp!.id}/lineas/${linea.id}/decision`, cuerpo),
    );
    if (!error) {
      setAbierta(null);
      return null;
    }
    const [campo, mensaje] = Object.entries(erroresPorCampo(error))[0] ?? [
      null,
      mensajeDeError(error),
    ];
    return { campo, mensaje };
  }

  const acciones = (puedeRevisar || puedeEnviar) && (
    <div
      aria-busy={ocupado !== null}
      className="flex flex-wrap items-start gap-3 rounded-md border border-line-strong bg-surface p-3"
    >
      {puedeRevisar && (
        <button
          type="button"
          disabled={ocupado !== null || enLote === 0}
          onClick={() =>
            enPagina("lote", "Avances sobre el umbral validados.", async () => {
              const r = await api<{ validados: number; edp: Edp }>(
                "POST",
                `/edp/${edp.id}/validar-lote`,
              );
              return r.edp;
            })
          }
          className={botonSecundario}
        >
          <Girando activo={ocupado === "lote"}>
            <ListChecks aria-hidden className="size-4" />
          </Girando>
          {ocupado === "lote"
            ? "Validando…"
            : `Validar ${enLote} ${enLote === 1 ? "avance" : "avances"} sobre el umbral`}
        </button>
      )}
      {puedeRevisar && (
        <button
          type="button"
          disabled={ocupado !== null}
          onClick={() =>
            enPagina(
              "armar",
              "EDP armado de nuevo con los avances al día.",
              () =>
                api<Edp>("POST", `/contratos/${edp.contrato_id}/edp`, {
                  corte: edp.corte,
                }),
            )
          }
          className={botonSecundario}
        >
          <Girando activo={ocupado === "armar"}>
            <RefreshCw aria-hidden className="size-4" />
          </Girando>
          {ocupado === "armar" ? "Armando…" : "Volver a armar"}
        </button>
      )}
      {puedeEnviar && (
        <div className="flex flex-col gap-1 sm:ml-auto sm:items-end">
          <button
            type="button"
            disabled={ocupado !== null || porRevisar.length > 0}
            onClick={() => setConfirmarEnvio(true)}
            className={botonPrimario}
          >
            <Girando activo={ocupado === "enviar"}>
              <Send aria-hidden className="size-4" />
            </Girando>
            {ocupado === "enviar" ? "Enviando…" : "Enviar al mandante"}
          </button>
          {porRevisar.length > 0 && (
            <p className="text-sm text-ink-3">
              Revisa{" "}
              {porRevisar.length === 1
                ? "la partida marcada"
                : `las ${porRevisar.length} partidas marcadas`}{" "}
              para enviar.
            </p>
          )}
        </div>
      )}
    </div>
  );

  return (
    <div className="flex flex-col gap-5">
      <Resumen edp={edp} porRevisar={interno ? porRevisar.length : 0}>
        {acciones}
      </Resumen>

      {aviso && <Aviso tipo={aviso.tipo}>{aviso.texto}</Aviso>}

      {interno && (
        <div
          className="flex flex-wrap items-center gap-2"
          role="group"
          aria-label="Partidas a mostrar"
        >
          {(["revisar", "todas"] as const).map((v) => (
            <button
              key={v}
              type="button"
              aria-pressed={vista === v}
              onClick={() => setFiltro(v)}
              className={`inline-flex h-11 items-center gap-1 rounded-md border px-3 text-sm sm:h-9 ${foco} ${
                vista === v
                  ? "border-primary bg-primary-soft font-semibold text-ink"
                  : "border-line-strong bg-surface font-medium text-ink-2"
              }`}
            >
              {vista === v && <Check aria-hidden className="size-4" />}
              {v === "revisar"
                ? `Por revisar (${porRevisar.length})`
                : `Todas (${edp.lineas.length})`}
            </button>
          ))}
        </div>
      )}

      {puedeRevisar && porRevisar.length === 0 && (
        <Aviso tipo="exito">
          No quedan partidas por revisar. El EDP está listo para enviar.
        </Aviso>
      )}
      {filas.length > 0 && (
        <TablaLineas
          lineas={filas}
          moneda={edp.moneda}
          interno={interno}
          onAbrir={setAbierta}
        />
      )}

      {linea && (
        <PanelLinea
          linea={linea}
          moneda={edp.moneda}
          editable={puedeRevisar}
          interno={interno}
          ocupado={ocupado === "decidir"}
          onCerrar={() => setAbierta(null)}
          onDecidir={decidir}
        />
      )}
      {confirmarEnvio && (
        <Confirmar
          titulo={`Enviar EDP ${edp.numero} al mandante`}
          mensaje={`${
            enLote > 0
              ? `Se validarán a tu nombre ${enLote === 1 ? "el avance" : `los ${enLote} avances`} sobre el umbral y el`
              : "El"
          } EDP quedará cerrado. Para corregirlo habrá que crear una revisión.`}
          textoConfirmar={`Enviar EDP ${edp.numero}`}
          textoOcupado="Enviando…"
          ocupado={ocupado === "enviar"}
          onCancelar={() => setConfirmarEnvio(false)}
          onConfirmar={async () => {
            await enPagina(
              "enviar",
              `EDP ${edp.numero} enviado al mandante. Ya no se puede modificar.`,
              () => api<Edp>("POST", `/edp/${edp.id}/enviar`),
            );
            setConfirmarEnvio(false);
          }}
        />
      )}
      <p className="text-sm text-ink-3">
        Montos calculados por el sistema con la BMP vigente al corte: precio
        unitario por cantidad validada. El agente propone avances; nunca escribe
        un monto.
      </p>
    </div>
  );
}

function Resumen({
  edp,
  porRevisar,
  children,
}: {
  edp: Edp;
  porRevisar: number;
  children?: ReactNode;
}) {
  const monto = (v: number) => formatoMonto(v, edp.moneda);
  const filas: [string, number][] = [
    ["Bruto del período", edp.bruto],
    ["Reajuste UF", edp.reajuste],
    ["Retención", -edp.retencion],
    ["Amortización del anticipo", -edp.amortizacion],
  ];
  if (edp.descuentos) filas.push(["Descuentos", -edp.descuentos]);
  return (
    <div className="grid items-start gap-4 lg:grid-cols-[1fr_auto]">
      <div className="flex flex-col gap-4">
        <dl className="grid grid-cols-2 gap-4 rounded-md border border-line-strong bg-surface p-4 sm:grid-cols-4">
          <div>
            <dt className="text-sm text-ink-3">EDP</dt>
            <dd className="font-condensed text-xl font-semibold">
              N° {edp.numero}
              {edp.revision ? ` rev. ${edp.revision}` : ""}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-3">Período</dt>
            <dd className="text-ink">
              {edp.periodo_desde
                ? `${formatear(edp.periodo_desde, "fecha")} al `
                : "Hasta el "}
              <span className="whitespace-nowrap">
                {formatear(edp.corte, "fecha")}
              </span>
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-3">Estado</dt>
            <dd className="flex flex-wrap items-center gap-2 text-ink">
              {ESTADO_EDP[edp.estado] ?? edp.estado}
              {edp.estado === "en_revision" && porRevisar > 0 && (
                <Chip tono="alerta">{porRevisar} por revisar</Chip>
              )}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-3">UF al corte</dt>
            <dd className="font-condensed tabular-nums text-ink">
              {edp.uf_corte ? valorUf.format(edp.uf_corte) : "—"}
            </dd>
          </div>
        </dl>
        {children}
      </div>
      <dl className="min-w-72 rounded-md border border-line-strong bg-surface p-4 font-condensed tabular-nums">
        {filas.map(([etiqueta, valor]) => (
          <div key={etiqueta} className="flex justify-between gap-6 py-0.5">
            <dt className="font-sans text-sm text-ink-2">{etiqueta}</dt>
            <dd className="text-ink">
              {valor < 0 ? `− ${monto(-valor)}` : monto(valor)}
            </dd>
          </div>
        ))}
        <div className="mt-2 flex justify-between gap-6 border-t border-line-strong pt-2">
          <dt className="font-sans font-semibold">Líquido a pagar</dt>
          <dd className="text-xl font-semibold text-ink">{monto(edp.neto)}</dd>
        </div>
        {edp.neto_clp !== null && (
          <p className="text-right text-sm text-ink-3">
            {formatoMonto(edp.neto_clp, "CLP")}
          </p>
        )}
      </dl>
    </div>
  );
}

function TablaLineas({
  lineas,
  moneda,
  interno,
  onAbrir,
}: {
  lineas: Linea[];
  moneda: string;
  interno: boolean;
  onAbrir: (partidaId: number) => void;
}) {
  const total = lineas.reduce((s, l) => s + l.monto_periodo, 0);
  const numero = "px-3 py-2 text-right font-condensed tabular-nums";
  return (
    <div className="overflow-x-auto rounded-md border border-line-strong bg-surface">
      <table className="w-full border-collapse text-left text-sm">
        <caption className="sr-only">Partidas del estado de pago</caption>
        <thead className="bg-canvas font-condensed text-ink-2">
          <tr>
            <th
              scope="col"
              className="border-b border-line-strong px-3 py-2 font-semibold"
            >
              Partida
            </th>
            <th
              scope="col"
              className="border-b border-line-strong px-3 py-2 text-right font-semibold"
            >
              Cantidad del período
            </th>
            <th
              scope="col"
              className="border-b border-line-strong px-3 py-2 text-right font-semibold"
            >
              Avance acumulado
            </th>
            <th
              scope="col"
              className="border-b border-line-strong px-3 py-2 text-right font-semibold"
            >
              Monto del período
            </th>
            {interno && (
              <th
                scope="col"
                className="border-b border-line-strong px-3 py-2 font-semibold"
              >
                Revisión
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {lineas.map((l) => (
            <tr
              key={l.partida_id}
              className="border-b border-line-soft align-top last:border-b-0 hover:bg-canvas"
            >
              <td className="px-3 py-2">
                <button
                  type="button"
                  onClick={() => onAbrir(l.partida_id)}
                  className={`rounded-sm text-left ${foco}`}
                >
                  <span className="font-mono text-primary underline-offset-2 hover:underline">
                    {l.codigo}
                  </span>{" "}
                  <span className="text-ink">{l.descripcion}</span>
                </button>
              </td>
              <td className={numero}>
                {cantidad.format(l.cantidad_periodo)} {l.unidad}
              </td>
              <td className={numero}>{formatoPorcentaje(l.pct_acumulado)}</td>
              <td className={numero}>
                {formatoMonto(l.monto_periodo, moneda)}
              </td>
              {interno && (
                <td className="px-3 py-2">
                  {l.requiere_revision ? (
                    <span className="flex items-start gap-1 text-warning">
                      <CircleAlert
                        aria-hidden
                        className="mt-0.5 size-4 shrink-0"
                      />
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
            {interno && <td />}
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

type Cuerpo = { accion: string; porcentaje?: number; comentario?: string };
type Decision = "validar_parcial" | "pedir_respaldo" | "observar";

function PanelLinea({
  linea,
  moneda,
  editable,
  interno,
  ocupado,
  onCerrar,
  onDecidir,
}: {
  linea: Linea;
  moneda: string;
  editable: boolean;
  interno: boolean;
  ocupado: boolean;
  onCerrar: () => void;
  onDecidir: (cuerpo: Cuerpo, texto: string) => Promise<ErrorDecision | null>;
}) {
  const pendientes = linea.detalle.filter(
    (d) => d.estado && PENDIENTES.includes(d.estado),
  );
  const decide = editable && pendientes.length > 0;
  const [decision, setDecision] = useState<Decision>("validar_parcial");
  const [porcentaje, setPorcentaje] = useState("");
  const [comentario, setComentario] = useState("");
  const [error, setError] = useState<ErrorDecision | null>(null);
  const [guardando, setGuardando] = useState<"validar" | "otra" | null>(null);
  const idDecision = useId();
  const idFormulario = useId();

  async function decidir(
    cuerpo: Cuerpo,
    texto: string,
    cual: "validar" | "otra",
  ) {
    setError(null);
    setGuardando(cual);
    const fallo = await onDecidir(cuerpo, texto);
    setGuardando(null);
    setError(fallo);
  }

  function enviar(e: FormEvent) {
    e.preventDefault();
    const textos = {
      validar_parcial: `Validado el ${porcentaje} % del avance del período; el resto queda para el siguiente.`,
      pedir_respaldo:
        "Respaldo pedido al capataz. La partida sigue en la bandeja.",
      observar: "Observación guardada. La partida sigue en la bandeja.",
    };
    void decidir(
      {
        accion: decision,
        porcentaje:
          decision === "validar_parcial"
            ? Number(porcentaje.replace(",", "."))
            : undefined,
        comentario: comentario.trim() || undefined,
      },
      textos[decision],
      "otra",
    );
  }

  const errorDe = (campo: string) =>
    error?.campo === campo ? error.mensaje : undefined;
  const errorGeneral =
    error && error.campo !== "porcentaje" && error.campo !== "comentario"
      ? error.mensaje
      : null;

  const pie = decide && (
    <>
      <button
        type="button"
        disabled={ocupado}
        onClick={() =>
          void decidir({ accion: "validar" }, "Avance validado.", "validar")
        }
        className={botonPrimario}
      >
        <Girando activo={guardando === "validar"}>
          <CircleCheck aria-hidden className="size-4" />
        </Girando>
        {guardando === "validar" ? "Validando…" : "Validar el avance"}
      </button>
      <button
        type="submit"
        form={idFormulario}
        disabled={ocupado}
        className={botonSecundario}
      >
        <Girando activo={guardando === "otra"}>{null}</Girando>
        {guardando === "otra" ? "Guardando…" : "Guardar otra decisión"}
      </button>
    </>
  );

  return (
    <PanelLateral
      titulo={`${linea.codigo} · ${linea.descripcion}`}
      onCerrar={onCerrar}
      pie={pie || undefined}
    >
      <div className="flex flex-col gap-4">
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
              {cantidad.format(linea.cantidad_acumulada)} de{" "}
              {cantidad.format(linea.cantidad_contrato)} {linea.unidad}
            </dd>
          </div>
          <div>
            <dt className="font-sans text-sm text-ink-3">Precio unitario</dt>
            <dd>{formatoMonto(linea.precio_unitario, moneda)}</dd>
          </div>
        </dl>
        {interno && linea.motivo_revision && (
          <Aviso tipo="info">{linea.motivo_revision}</Aviso>
        )}

        <h3 className="font-condensed text-lg font-semibold">
          De dónde sale el monto
        </h3>
        <ul className="flex flex-col gap-3">
          {linea.detalle.map((d) => (
            <li
              key={`${d.iwp}-${d.sub_etapa}`}
              className="rounded-md border border-line p-3"
            >
              <p className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-sm">{d.iwp}</span>
                <span className="font-medium">{d.nombre}</span>
                {interno && d.estado && (
                  <Chip
                    tono={PENDIENTES.includes(d.estado) ? "alerta" : "neutro"}
                  >
                    {ESTADO_AVANCE[d.estado] ?? d.estado}
                  </Chip>
                )}
              </p>
              <p className="mt-1 text-sm text-ink-2">
                Avance {pct(d.avance)}
                {interno && d.confianza
                  ? ` · confianza del agente ${pct(d.confianza)}`
                  : ""}
                {d.fecha && (
                  <>
                    {" · "}
                    <span className="whitespace-nowrap">
                      {formatear(d.fecha, "fecha")}
                    </span>
                  </>
                )}
              </p>
              <p className="mt-1 font-condensed text-sm tabular-nums text-ink">
                Período {cantidad.format(Number(d.periodo))} {linea.unidad} · ya
                pagado {cantidad.format(Number(d.anterior))} {linea.unidad}
              </p>
              {d.documento_faltante && (
                <p className="mt-1 text-sm text-warning">
                  Falta {d.documento_faltante}: quedan{" "}
                  {cantidad.format(Number(d.pendiente_documento))}{" "}
                  {linea.unidad} por pagar cuando llegue.
                </p>
              )}
              {Number(d.pendiente_validacion) > 0 && (
                <p className="mt-1 text-sm text-ink-2">
                  {cantidad.format(Number(d.pendiente_validacion))}{" "}
                  {linea.unidad} quedan para el siguiente período.
                </p>
              )}
              {interno && d.explicacion && (
                <p className="mt-2 text-sm text-ink">Agente: {d.explicacion}</p>
              )}
              {interno && d.comentario && (
                <p className="mt-1 text-sm text-ink">
                  Oficina técnica: {d.comentario}
                </p>
              )}
              {d.avance_id !== undefined && (
                <p className="mt-2 flex items-center gap-1 text-sm text-ink-3">
                  <ImageOff aria-hidden className="size-4" />
                  Sin fotos en este reporte
                </p>
              )}
            </li>
          ))}
          {linea.detalle.length === 0 && (
            <li className="text-ink-2">Sin avance en este período.</li>
          )}
        </ul>

        {decide && (
          <form
            id={idFormulario}
            onSubmit={enviar}
            className="flex flex-col gap-3 border-t border-line pt-4"
          >
            <h3 className="font-condensed text-lg font-semibold">
              Tu decisión
            </h3>
            <p className="text-sm text-ink-2">
              Valida el avance con el botón de abajo o elige otra decisión y
              guárdala.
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
                  setDecision(e.target.value as Decision);
                  setError(null);
                }}
                className={entrada}
              >
                <option value="validar_parcial">Validar una parte</option>
                <option value="pedir_respaldo">
                  Pedir respaldo al capataz
                </option>
                <option value="observar">Observar</option>
              </select>
            </div>
            {decision === "validar_parcial" && (
              <Campo
                etiqueta="% del avance del período que se valida"
                obligatorio
                ayuda="Entre 1 y 99. El resto queda para el siguiente período."
                error={errorDe("porcentaje")}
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
              etiqueta={
                decision === "validar_parcial"
                  ? "Comentario"
                  : "Qué falta o qué se observa"
              }
              obligatorio={decision !== "validar_parcial"}
              error={errorDe("comentario")}
            >
              {(props) => (
                <textarea
                  {...props}
                  required={decision !== "validar_parcial"}
                  rows={2}
                  value={comentario}
                  onChange={(e) => setComentario(e.target.value)}
                  className={`${entrada} h-auto py-2`}
                />
              )}
            </Campo>
          </form>
        )}
      </div>
    </PanelLateral>
  );
}
