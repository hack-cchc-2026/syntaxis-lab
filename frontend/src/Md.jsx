import React from 'react'

// Markdown mínimo y seguro (sin HTML): títulos, negritas, listas, tablas y párrafos.
function inline(text, key) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)
  return parts.map((p, i) => {
    if (p.startsWith('**') && p.endsWith('**') && p.length > 4) return <strong key={key + i}>{p.slice(2, -2)}</strong>
    if (p.startsWith('`') && p.endsWith('`') && p.length > 2) return <code key={key + i}>{p.slice(1, -1)}</code>
    return p
  })
}

export default function Md({ text }) {
  const lines = (text || '').replace(/\r/g, '').split('\n')
  const out = []
  let i = 0
  while (i < lines.length) {
    const l = lines[i]
    if (!l.trim()) { i++; continue }
    if (/^#{1,4}\s/.test(l)) { out.push(<h4 key={i}>{inline(l.replace(/^#+\s/, ''), i)}</h4>); i++; continue }
    if (/^\s*\|/.test(l)) {
      const rows = []
      while (i < lines.length && /^\s*\|/.test(lines[i])) { rows.push(lines[i]); i++ }
      const cells = rows.filter((r) => !/^\s*\|?\s*:?-{2,}/.test(r)).map((r) => r.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim()))
      if (cells.length) out.push(
        <div className="md-table" key={'t' + i}><table><thead><tr>{cells[0].map((c, j) => <th key={j}>{inline(c, j)}</th>)}</tr></thead>
          <tbody>{cells.slice(1).map((r, k) => <tr key={k}>{r.map((c, j) => <td key={j}>{inline(c, j)}</td>)}</tr>)}</tbody></table></div>)
      continue
    }
    if (/^\s*([-*•]|\d+[.)])\s/.test(l)) {
      const ordered = /^\s*\d/.test(l)
      const items = []
      while (i < lines.length && /^\s*([-*•]|\d+[.)])\s/.test(lines[i])) { items.push(lines[i].replace(/^\s*([-*•]|\d+[.)])\s/, '')); i++ }
      const L = ordered ? 'ol' : 'ul'
      out.push(<L key={'l' + i}>{items.map((t, k) => <li key={k}>{inline(t, k)}</li>)}</L>)
      continue
    }
    const para = []
    while (i < lines.length && lines[i].trim() && !/^(#{1,4}\s|\s*\||\s*([-*•]|\d+[.)])\s)/.test(lines[i])) { para.push(lines[i]); i++ }
    out.push(<p key={'p' + i}>{inline(para.join(' '), i)}</p>)
  }
  return <div className="md">{out}</div>
}
