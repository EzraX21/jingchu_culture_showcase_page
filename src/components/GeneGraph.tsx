import { useEffect, useMemo, useRef, useState } from 'react'
import { Info, Network, RefreshCw, Search } from 'lucide-react'
import { api, type GraphData, type GraphNode } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
  onOpenHeritage?: (slug: string) => void
}

const UI = {
  zh: {
    eyebrow: 'CULTURAL GENE MAP',
    title: '文化基因图谱',
    lead: '145 个项目、141 位传承人、12 个文化坐标之间的真实关系。点节点看它连着谁——不是算法猜的关联，是官方档案里写着的。',
    all: '全部门类',
    loading: '正在构建图谱',
    error: '图谱加载失败',
    nodeTypes: { heritage: '项目', inheritor: '传承人', category: '门类', city: '地域' },
    detail: '节点信息',
    pick: '点击任意节点查看关系',
    related: '直接关联',
    open: '查看名录详情',
    stats: '节点',
    edges: '关系',
    note: '说明',
    refresh: '刷新',
    search: '搜索节点',
  },
  en: {
    eyebrow: 'CULTURAL GENE MAP',
    title: 'Cultural Gene Map',
    lead: 'Real relations among 145 projects, 141 inheritors and 12 sites — documented links, not inferred ones.',
    all: 'All categories',
    loading: 'Building graph',
    error: 'Failed to load graph',
    nodeTypes: { heritage: 'Project', inheritor: 'Inheritor', category: 'Category', city: 'Region' },
    detail: 'Node',
    pick: 'Click any node to inspect its relations',
    related: 'Direct links',
    open: 'Open record',
    stats: 'nodes',
    edges: 'edges',
    note: 'Note',
    refresh: 'Refresh',
    search: 'Search nodes',
  },
} as const

const WIDTH = 900
const HEIGHT = 620

interface Positioned extends GraphNode {
  x: number
  y: number
  degree: number
}

/** 简单力导向布局：斥力 + 弹簧 + 向心，迭代若干次后静态渲染。 */
function layout(data: GraphData): Positioned[] {
  const nodes = data.nodes
  const index = new Map(nodes.map((node, i) => [node.id, i]))
  const degree = new Map<string, number>()
  data.edges.forEach((edge) => {
    degree.set(edge.source, (degree.get(edge.source) ?? 0) + 1)
    degree.set(edge.target, (degree.get(edge.target) ?? 0) + 1)
  })

  const positions = nodes.map((_node, i) => {
    const angle = (i / Math.max(nodes.length, 1)) * Math.PI * 2
    const radius = 120 + (i % 5) * 40
    return {
      x: WIDTH / 2 + Math.cos(angle) * radius,
      y: HEIGHT / 2 + Math.sin(angle) * radius,
    }
  })

  const repulsion = 2200
  const spring = 0.012
  const springLength = 70
  const gravity = 0.008

  for (let iter = 0; iter < 220; iter += 1) {
    const fx = new Float64Array(nodes.length)
    const fy = new Float64Array(nodes.length)

    for (let i = 0; i < nodes.length; i += 1) {
      for (let j = i + 1; j < nodes.length; j += 1) {
        const dx = positions[i].x - positions[j].x
        const dy = positions[i].y - positions[j].y
        const dist2 = dx * dx + dy * dy + 0.01
        const force = repulsion / dist2
        const dist = Math.sqrt(dist2)
        fx[i] += (dx / dist) * force
        fy[i] += (dy / dist) * force
        fx[j] -= (dx / dist) * force
        fy[j] -= (dy / dist) * force
      }
    }

    for (const edge of data.edges) {
      const a = index.get(edge.source)
      const b = index.get(edge.target)
      if (a === undefined || b === undefined) continue
      const dx = positions[b].x - positions[a].x
      const dy = positions[b].y - positions[a].y
      const dist = Math.sqrt(dx * dx + dy * dy) + 0.01
      const force = (dist - springLength) * spring
      fx[a] += (dx / dist) * force
      fy[a] += (dy / dist) * force
      fx[b] -= (dx / dist) * force
      fy[b] -= (dy / dist) * force
    }

    for (let i = 0; i < nodes.length; i += 1) {
      fx[i] += (WIDTH / 2 - positions[i].x) * gravity
      fy[i] += (HEIGHT / 2 - positions[i].y) * gravity
      positions[i].x += Math.max(-12, Math.min(12, fx[i]))
      positions[i].y += Math.max(-12, Math.min(12, fy[i]))
      positions[i].x = Math.max(24, Math.min(WIDTH - 24, positions[i].x))
      positions[i].y = Math.max(24, Math.min(HEIGHT - 24, positions[i].y))
    }
  }

  return nodes.map((node, i) => ({
    ...node,
    x: positions[i].x,
    y: positions[i].y,
    degree: degree.get(node.id) ?? 0,
  }))
}

const RADIUS: Record<GraphNode['type'], number> = {
  category: 15,
  heritage: 8,
  inheritor: 6,
  city: 10,
}

export default function GeneGraph({ language, onToast, onOpenHeritage }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [data, setData] = useState<GraphData | null>(null)
  const [error, setError] = useState('')
  const [category, setCategory] = useState('')
  const [selected, setSelected] = useState<Positioned | null>(null)
  const [query, setQuery] = useState('')
  const svgRef = useRef<SVGSVGElement>(null)

  const load = (nextCategory = category) => {
    setError('')
    api.graph({ category: nextCategory, limit: 80 })
      .then(setData)
      .catch(() => { setError(t.error); onToast(t.error) })
  }

  useEffect(() => {
    let cancelled = false
    api.graph({ category, limit: 80 })
      .then((result) => { if (!cancelled) setData(result) })
      .catch(() => { if (!cancelled) setError(t.error) })
    return () => { cancelled = true }
  }, [category, t.error])

  const positioned = useMemo(() => (data ? layout(data) : []), [data])
  const byId = useMemo(() => new Map(positioned.map((node) => [node.id, node])), [positioned])

  const categories = useMemo(
    () => (data ? data.nodes.filter((node) => node.type === 'category').map((node) => node.label) : []),
    [data],
  )

  const neighbors = useMemo(() => {
    if (!data || !selected) return []
    const ids = new Set<string>()
    data.edges.forEach((edge) => {
      if (edge.source === selected.id) ids.add(edge.target)
      if (edge.target === selected.id) ids.add(edge.source)
    })
    return [...ids].map((id) => byId.get(id)).filter((node): node is Positioned => Boolean(node))
  }, [data, selected, byId])

  const highlighted = useMemo(() => {
    if (!selected) return new Set<string>()
    return new Set([selected.id, ...neighbors.map((node) => node.id)])
  }, [selected, neighbors])

  const matched = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return new Set<string>()
    return new Set(positioned.filter((node) => node.label.toLowerCase().includes(q)).map((node) => node.id))
  }, [query, positioned])

  if (error) return <div className="gene-error">{error}</div>
  if (!data) return <div className="gene-loading">{t.loading}…</div>

  return (
    <section className="gene-graph">
      <header className="gene-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="gene-lead">{t.lead}</p>
        </div>
        <div className="gene-stats">
          <span><Network size={14} />{data.stats.nodes} {t.stats}</span>
          <span>{data.stats.edges} {t.edges}</span>
        </div>
      </header>

      <div className="gene-toolbar">
        <div className="gene-filters">
          <button className={category === '' ? 'active' : ''} onClick={() => setCategory('')}>{t.all}</button>
          {categories.map((name) => (
            <button key={name} className={category === name ? 'active' : ''} onClick={() => setCategory(name)}>{name}</button>
          ))}
        </div>
        <label className="gene-search">
          <Search size={14} />
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t.search} />
        </label>
        <button className="gene-refresh" onClick={() => load()} aria-label={t.refresh}><RefreshCw size={14} /></button>
      </div>

      <div className="gene-body">
        <svg ref={svgRef} className="gene-canvas" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={t.title}>
          <g className="gene-edges">
            {data.edges.map((edge, index) => {
              const a = byId.get(edge.source)
              const b = byId.get(edge.target)
              if (!a || !b) return null
              const dim = selected ? !(highlighted.has(edge.source) && highlighted.has(edge.target)) : false
              return (
                <line
                  key={`${edge.source}-${edge.target}-${index}`}
                  x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                  className={`gene-edge ${edge.type} ${dim ? 'dim' : ''}`}
                />
              )
            })}
          </g>
          <g className="gene-nodes">
            {positioned.map((node) => {
              const dim = selected ? !highlighted.has(node.id) : false
              const hit = matched.has(node.id)
              return (
                <g
                  key={node.id}
                  className={`gene-node ${node.type} ${selected?.id === node.id ? 'selected' : ''} ${dim ? 'dim' : ''} ${hit ? 'hit' : ''}`}
                  transform={`translate(${node.x}, ${node.y})`}
                  onClick={() => setSelected(node)}
                >
                  <circle r={RADIUS[node.type]} />
                  {(node.type === 'category' || node.type === 'city' || node.type === 'inheritor' || hit) && (
                    <text y={RADIUS[node.type] + 12} textAnchor="middle">{node.label}</text>
                  )}
                  <title>{node.label}</title>
                </g>
              )
            })}
          </g>
        </svg>

        <aside className="gene-side">
          <h3>{t.detail}</h3>
          {!selected && <p className="gene-hint">{t.pick}</p>}
          {selected && (
            <>
              <div className={`gene-card ${selected.type}`}>
                <span>{t.nodeTypes[selected.type]}</span>
                <strong>{selected.label}</strong>
                {selected.category && <small>{selected.category}</small>}
                {selected.city && <small>{selected.city}</small>}
                {selected.project && <small>{selected.project}</small>}
              </div>
              <h4>{t.related}（{neighbors.length}）</h4>
              <ul className="gene-neighbors">
                {neighbors.slice(0, 14).map((node) => (
                  <li key={node.id}>
                    <button onClick={() => setSelected(node)}>
                      <em>{t.nodeTypes[node.type]}</em>{node.label}
                    </button>
                  </li>
                ))}
              </ul>
              {selected.type === 'heritage' && selected.slug && onOpenHeritage && (
                <button className="gene-open" onClick={() => onOpenHeritage(selected.slug as string)}>{t.open}</button>
              )}
            </>
          )}
          <div className="gene-note">
            <Info size={12} />
            <p>{data.note}</p>
          </div>
        </aside>
      </div>
    </section>
  )
}
