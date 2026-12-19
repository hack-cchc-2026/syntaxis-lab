import React, { useEffect, useRef, useState } from 'react'
import { avatar } from './avatar.js'

// Organigrama interactivo con BALKAN OrgChart JS.
// Ojo: la versión de prueba calcula el diseño en los servidores de BALKAN (envía nombres y cargos) y necesita internet.
// Con licencia el cálculo es local. Si no dibuja en unos segundos, se avisa y se usa la vista de lista.
function aplanar(n, pid = null, out = [], c = { i: 0 }) {
  const id = ++c.i
  out.push({ id, pid, name: n.nombre, title: n.cargo + (n.detalle ? ` · ${n.detalle}` : ''), img: avatar(n.nombre, n.cargo) })
  if (Array.isArray(n.hijos)) n.hijos.forEach((h) => aplanar(h, id, out, c))
  return out
}

export default function OrgBalkan({ raiz, onFail }) {
  const host = useRef(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let chart = null, dead = false, timer
    import('@balkangraph/orgchart.js').then(({ default: OrgChart }) => {
      if (dead) return
      chart = new OrgChart(host.current, {
        template: 'olivia',
        mouseScrool: OrgChart.action.ctrlZoom,
        nodeMouseClick: OrgChart.action.none,
        enableSearch: false,
        scaleInitial: OrgChart.match.boundary,
        layout: OrgChart.mixed,
        toolbar: { zoom: true, fit: true, expandAll: true },
        nodeBinding: { field_0: 'name', field_1: 'title', img_0: 'img' },
      })
      chart.load(aplanar(raiz))
      timer = setTimeout(() => { if (!dead && !host.current?.querySelector('[data-n-id]')) { setError('El organigrama gráfico (BALKAN, versión de prueba) necesita conexión a sus servidores para dibujar y aquí no la tuvo. Te muestro la lista.'); onFail?.() } }, 7000)
    }).catch(() => setError('No se pudo cargar el organigrama gráfico. Usa la vista de lista.'))
    return () => { dead = true; clearTimeout(timer); if (chart?.destroy) chart.destroy(); if (host.current) host.current.innerHTML = '' }
  }, [JSON.stringify(raiz)])
  return <>{error && <p className="banner">{error}</p>}<div ref={host} className="orgchart" hidden={!!error} /></>
}
