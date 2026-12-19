// Reportes que "ya hicieron" los capataces antes de hoy: fotos de terreno de ejemplo (renders 3D sintéticos,
// sin personas reconocibles) con el sello de fecha, IWP y cuadrilla que pone la app de cámara de obra.
import columnas from '../../../samples/terreno/columnas-eje-a-terminadas.jpg'
import vigas from '../../../samples/terreno/vigas-eje-b-montaje.jpg'
import prearmado from '../../../samples/terreno/prearmado-arriostramientos-eje-c.jpg'
import chancador from '../../../samples/terreno/chancador-ch201-montaje-base.jpg'
import correa from '../../../samples/terreno/correa-cv101-polines.jpg'
import bombas from '../../../samples/terreno/bombas-pulpa-bp01-bp04.jpg'
import piping from '../../../samples/terreno/piping-agua-proceso-rack.jpg'
import bandejas from '../../../samples/terreno/bandejas-electricas-chancado.jpg'
import grating from '../../../samples/terreno/grating-barandas-plataforma.jpg'
import protocoloTorque from '../../../samples/terreno/protocolo-torque-ejes-1-3.jpg'

// chat: cuadrilla-turno; step: tarea; de/a: avance antes y después; estado: validada o pendiente (queda en la bandeja de OT)
// escenario: solo aparece en esa demo; sinVincular: el capataz mandó un documento que nadie asoció a su tarea
export const REPORTES = [
  { chat: 'C1-D', fecha: '2026-10-26', hora: '16:40', foto: columnas, step: 'IWP-111-S3', de: 0.8, a: 1, enChat: false,
    texto: 'Columnas eje A montadas, las 8. Quedan con aplomado provisorio para topografía.' },
  { chat: 'C2-D', fecha: '2026-12-15', hora: '12:30', foto: grating, step: 'IWP-212-S3', de: 0.85, a: 1,
    texto: 'Plataforma de molienda montada completa, grating y barandas puestas. Mañana entra topografía.',
    respuesta: 'Excelente Pedro. **Izaje y montaje** de la plataforma queda en 100%. Lo que sigue es **alineamiento y nivelación**: pide el protocolo topográfico apenas termine topografía.' },
  { chat: 'C3-D', fecha: '2026-12-16', hora: '15:18', foto: bombas, step: 'IWP-221-S1', de: 0.5, a: 0.7,
    texto: 'Bombas BP-01 a BP-04 sobre su fundación. Falta calzar la BP-04.',
    respuesta: 'Bien Luis, **posicionamiento** de las bombas queda en 70%. Cuando calces la BP-04 mándame foto y la cierro.' },
  { chat: 'C3-D', fecha: '2026-12-17', hora: '10:21', foto: chancador, step: 'IWP-121-S2', de: 0.6, a: 0.8,
    texto: 'Base del chancador CH-201 lista, pernos de anclaje instalados. Grout el lunes.',
    respuesta: 'Anotado: **montaje de base y grout** en 80%. Para cerrarlo pide el **protocolo de grout** firmado por calidad.' },
  { chat: 'C3-D', fecha: '2026-12-18', hora: '09:37', foto: correa, step: 'IWP-122-S2', de: 0.8, a: 1,
    texto: 'Terminamos polines y poleas del tramo 1 de la CV-101.',
    respuesta: '¡Buena! **Polines y poleas** queda en 100%. Lo que sigue es **instalación de cinta y vulcanizado**, que pide registro de vulcanizado.' },
  { chat: 'C1-D', fecha: '2026-12-18', hora: '11:42', foto: vigas, step: 'IWP-112-S3', de: 0.45, a: 0.6,
    texto: 'Vigas del eje B nivel +6,0 izadas, faltan las 2 del vano 3 que vienen en el próximo camión.',
    respuesta: 'Bien Juan, **izaje y montaje** del eje B queda en 60%. Le avisé a bodega que las 2 vigas del vano 3 son críticas para tu trisemanal.' },
  { chat: 'C4-D', fecha: '2026-12-18', hora: '14:02', foto: bandejas, step: 'IWP-131-S1', de: 0.2, a: 0.35,
    texto: 'Soportes de bandeja instalados en el chancado, eje 1 al 4.',
    respuesta: 'Anotado Ana: **soportación** de bandejas en 35%.' },
  // Un reporte pendiente del supervisor por escenario, del capataz de esa demo: si oficina técnica lo rechaza,
  // el motivo le llega a su chat en el teléfono
  { chat: 'C4-D', fecha: '2026-12-18', hora: '16:05', foto: piping, step: 'IWP-224-S1', de: 0, a: 0.15, estado: 'pendiente', confianza: 0.72, escenario: 'fisico',
    razon: 'La foto muestra spools en el taller, pero no se leen los números de spool de las líneas 200 a 260.',
    texto: 'Partimos la prefabricación de spools de la línea de pulpa.',
    respuesta: 'Recibido. No alcanzo a leer los números de spool, así que lo dejé **pendiente del supervisor**. Si me mandas una foto de cerca de las marcas lo cierro al tiro.' },
  { chat: 'C2-D', fecha: '2026-12-18', hora: '16:05', foto: prearmado, step: 'IWP-213-S1', de: 0, a: 0.3, estado: 'pendiente', confianza: 0.72, escenario: 'documentos',
    razon: 'La foto muestra piezas en el patio, pero falta la guía de despacho y no se leen las marcas del pipe rack PR-01.',
    texto: 'Llegaron las piezas del pipe rack PR-01, las dejamos ordenadas en el patio.',
    respuesta: 'Recibido. Me falta la guía de despacho y no alcanzo a leer las marcas, así que lo dejé **pendiente del supervisor**. Mándame una foto de la guía y lo cierro.' },
  { chat: 'C4-D', fecha: '2026-12-18', hora: '16:46', foto: piping, step: 'IWP-223-S3', de: 0.35, a: 0.5,
    texto: 'Soldamos 6 juntas en el rack de agua de proceso. END mañana a primera hora.',
    respuesta: 'Bien Ana, **soldadura de terreno** queda en 50%. Para cerrarla se necesita el **reporte de END**; avísame cuando llegue el inspector.' },
  { chat: 'C2-D', fecha: '2026-12-18', hora: '17:10', foto: protocoloTorque, step: 'IWP-211-S5', de: 1, a: 1, escenario: 'documentos', sinVincular: true,
    texto: 'Te dejo la foto del papel del apriete de los ejes 1 a 3, ya lo firmó el supervisor.',
    respuesta: 'Gracias Pedro, la guardé. Se la paso a oficina técnica.' },
]
