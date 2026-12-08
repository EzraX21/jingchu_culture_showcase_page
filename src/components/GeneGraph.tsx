import { useEffect, useMemo, useState } from 'react'
import { Info, Layers, Maximize2, RefreshCw } from 'lucide-react'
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
    lead: '默认展开全部门类、项目与传承人。点任一节点只看它这一条线，按 Esc 或「显示全部」回到全图。',
    loading: '正在读取图谱',
    error: '图谱加载失败',
    category: '门类',
    heritage: '项目',
    inheritor: '传承人',
    showAll: '显示全部',
    detail: '当前选中',
    open: '查看名录详情',
    countInheritors: '位传承人',
    note: '关系仅来自官方档案：传承人—项目、项目—门类。',
    refresh: '刷新',
    empty: '该项目暂无登记传承人',
    total: '全部',
  },
  en: {
    eyebrow: 'CULTURAL GENE MAP',
    title: 'Cultural Gene Map',
    lead: 'All categories, projects and inheritors are expanded by default. Click a node to isolate its line; press Esc or “Show all” to restore.',
    loading: 'Loading graph',
    error: 'Failed to load graph',
    category: 'Category',
    heritage: 'Project',
    inheritor: 'Inheritor',
    showAll: 'Show all',
    detail: 'Selected',
    open: 'Open record',
    countInheritors: 'inheritors',
    note: 'Relations come only from official records.',
    refresh: 'Refresh',
    empty: 'No registered inheritor',
    total: 'All',
  },
} as const

const COL = { category: 170, heritage: 520, inheritor: 860 }
const WIDTH = 1000
const ROW = 20
const TOP = 44

interface InheritorNode {
  id: string
  label: string
  project?: string
  heritageSlug: string
}

export default function GeneGraph({ language, onToast, onOpenHeritage }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [data, setData] = useState<GraphData | null>(null)
  const [error, setError] = useState('')
  const [category, setCategory] = useState('')
  const [heritageSlug, setHeritageSlug] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    setData(null)
    api.graph({ limit: 200 })
      .then((result) => { if (!cancelled) setData(result) })
      .catch(() => { if (!cancelled) { setError(t.error); onToast(t.error) } })
    return () => { cancelled = true }
  }, [t.error, onToast, reloadKey])

  // Esc 回到全图
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setCategory('')
        setHeritageSlug('')
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [])

  const model = useMemo(() => {
    if (!data) return null
    const categories = data.nodes.filter((node) => node.type === 'category')
    const heritage = data.nodes
      .filter((node) => node.type === 'heritage')
      .sort((a, b) => (a.category ?? '').localeCompare(b.category ?? '') || a.label.localeCompare(b.label))

    const nodeById = new Map(data.nodes.map((node) => [node.id, node]))
    const inheritors: InheritorNode[] = []
    for (const edge of data.edges) {
      if (edge.type !== 'inherits') continue
      const inheritor = nodeById.get(edge.source)
      const target = nodeById.get(edge.target)
      if (!inheritor || !target) continue
      inheritors.push({
        id: inheritor.id,
        label: inheritor.label,
        project: inheritor.project,
        heritageSlug: target.slug ?? target.id,
      })
    }
    inheritors.sort((a, b) => a.label.localeCompare(b.label))

    const heritageByCategory = new Map<string, GraphNode[]>()
    for (const node of heritage) {
      const key = node.category ?? ''
      const list = heritageByCategory.get(key) ?? []
      list.push(node)
      heritageByCategory.set(key, list)
    }

    return { categories, heritage, inheritors, heritageByCategory }
  }, [data])

  // 选择逻辑：点门类 -> 只留该门类分支；点项目 -> 只留该项目分支
  const selectedHeritage = useMemo(
    () => (model && heritageSlug ? model.heritage.find((node) => node.slug === heritageSlug) ?? null : null),
    [model, heritageSlug]
  )

  const visibleCategories = useMemo(() => {
    if (!model) return []
    if (selectedHeritage) return model.categories.filter((node) => node.label === selectedHeritage.category)
    if (category) return model.categories.filter((node) => node.label === category)
    return model.categories
  }, [model, category, selectedHeritage])

  const visibleHeritage = useMemo(() => {
    if (!model) return []
    if (selectedHeritage) return [selectedHeritage]
    if (category) return model.heritageByCategory.get(category) ?? []
    return model.heritage
  }, [model, category, selectedHeritage])

  const visibleInheritors = useMemo(() => {
    if (!model) return []
    if (heritageSlug) return model.inheritors.filter((node) => node.heritageSlug === heritageSlug)
    if (category) {
      const slugs = new Set((model.heritageByCategory.get(category) ?? []).map((node) => node.slug))
      return model.inheritors.filter((node) => slugs.has(node.heritageSlug))
    }
    return model.inheritors
  }, [model, category, heritageSlug])

  if (error) return <div className="gene-error">{error}</div>
  if (!data || !model) return <div className="gene-loading">{t.loading}…</div>

  const rows = Math.max(visibleCategories.length, visibleHeritage.length, visibleInheritors.length, 6)
  const height = TOP * 2 + rows * ROW

  const catY = new Map<string, number>()
  visibleCategories.forEach((node, index) => catY.set(node.label, TOP + index * ROW))
  const herY = new Map<string, number>()
  visibleHeritage.forEach((node, index) => herY.set(node.slug ?? node.id, TOP + index * ROW))
  const inhY = new Map<string, number>()
  visibleInheritors.forEach((node, index) => inhY.set(node.id, TOP + index * ROW))

  const isolated = Boolean(category || heritageSlug)

  return (
    <section className="gene-graph">
      <header className="gene-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="gene-lead">{t.lead}</p>
        </div>
        <div className="gene-stats">
          <span><Layers size={14} />{visibleCategories.length}/{data.stats.categories} {t.category}</span>
          <span>{visibleHeritage.length}/{data.stats.heritage} {t.heritage}</span>
          <span>{visibleInheritors.length}/{data.stats.inheritors} {t.inheritor}</span>
          <button className="gene-refresh" onClick={() => setReloadKey((value) => value + 1)} aria-label={t.refresh}>
            <RefreshCw size={14} />
          </button>
        </div>
      </header>

      <div className="gene-toolbar-row">
        <button
          className={`gene-showall ${isolated ? 'active' : ''}`}
          onClick={() => { setCategory(''); setHeritageSlug('') }}
        >
          <Maximize2 size={13} />{t.showAll}
        </button>
        {category && <span className="gene-current">{category}</span>}
        {selectedHeritage && <span className="gene-current">› {selectedHeritage.label}</span>}
        {!isolated && <span className="gene-hint-inline">{t.total} · {data.stats.nodes}</span>}
      </div>

      <div className="gene-body">
        <div className="gene-layered">
          <div className="gene-col-head" style={{ left: `${(COL.category / WIDTH) * 100}%` }}>{t.category}</div>
          <div className="gene-col-head" style={{ left: `${(COL.heritage / WIDTH) * 100}%` }}>{t.heritage}</div>
          <div className="gene-col-head" style={{ left: `${(COL.inheritor / WIDTH) * 100}%` }}>{t.inheritor}</div>

          <svg viewBox={`0 0 ${WIDTH} ${height}`} className="gene-layered-svg" role="img" aria-label={t.title}>
            {/* 门类 → 项目：终点落在项目节点左缘 */}
            {visibleHeritage.map((node) => {
              const from = catY.get(node.category ?? '')
              const to = herY.get(node.slug ?? node.id)
              if (from === undefined || to === undefined) return null
              return (
                <path
                  key={`c-${node.id}`}
                  className="gene-link"
                  d={`M ${COL.category + 10} ${from} C ${COL.category + 110} ${from}, ${COL.heritage - 110} ${to}, ${COL.heritage - 9} ${to}`}
                />
              )
            })}

            {/* 项目 → 传承人：起点从项目节点右缘出发，与上一段在节点处相接 */}
            {visibleInheritors.map((node) => {
              const from = herY.get(node.heritageSlug)
              const to = inhY.get(node.id)
              if (from === undefined || to === undefined) return null
              return (
                <path
                  key={`i-${node.id}`}
                  className="gene-link inherits"
                  d={`M ${COL.heritage + 9} ${from} C ${COL.heritage + 110} ${from}, ${COL.inheritor - 110} ${to}, ${COL.inheritor - 8} ${to}`}
                />
              )
            })}

            {visibleCategories.map((node) => (
              <g
                key={node.id}
                className={`gene-lnode category ${category === node.label ? 'active' : ''}`}
                transform={`translate(${COL.category}, ${catY.get(node.label)})`}
                onClick={() => { setCategory(node.label); setHeritageSlug('') }}
              >
                <rect className="gene-hit" x={-14} y={-10} width={276} height={20} />
                <circle r={6} />
                <text x={13} y={4} className="gene-lnode-label">{node.label}</text>
              </g>
            ))}

            {visibleHeritage.map((node) => (
              <g
                key={node.id}
                className={`gene-lnode heritage ${heritageSlug === node.slug ? 'active' : ''}`}
                transform={`translate(${COL.heritage}, ${herY.get(node.slug ?? node.id)})`}
                onClick={() => { setHeritageSlug(node.slug ?? ''); if (!category) setCategory(node.category ?? '') }}
              >
                <rect className="gene-hit" x={-12} y={-10} width={350} height={20} />
                <circle r={5} />
                <text x={12} y={4} className="gene-lnode-label">{node.label}</text>
                {node.city && <text x={236} y={4} className="gene-lnode-sub">{node.city}</text>}
              </g>
            ))}

            {visibleInheritors.map((node) => (
              <g key={node.id} className="gene-lnode inheritor" transform={`translate(${COL.inheritor}, ${inhY.get(node.id)})`}>
                <rect className="gene-hit" x={-12} y={-10} width={150} height={20} />
                <circle r={4} />
                <text x={11} y={4} className="gene-lnode-label">{node.label}</text>
              </g>
            ))}

            {visibleHeritage.length > 0 && visibleInheritors.length === 0 && (
              <text x={COL.inheritor} y={TOP + 20} className="gene-empty-hint">{t.empty}</text>
            )}
          </svg>
        </div>

        <aside className="gene-side">
          <h3>{t.detail}</h3>
          {!selectedHeritage && <p className="gene-hint">{isolated ? t.total : `${data.stats.heritage} ${t.heritage}`}</p>}
          {selectedHeritage && (
            <>
              <div className="gene-card heritage">
                <span>{t.heritage}</span>
                <strong>{selectedHeritage.label}</strong>
                {selectedHeritage.category && <small>{selectedHeritage.category}</small>}
                {selectedHeritage.city && <small>{selectedHeritage.city}</small>}
                <small>{visibleInheritors.length} {t.countInheritors}</small>
              </div>
              {selectedHeritage.slug && onOpenHeritage && (
                <button className="gene-open" onClick={() => onOpenHeritage(selectedHeritage.slug as string)}>{t.open}</button>
              )}
              <ul className="gene-neighbors">
                {visibleInheritors.map((node) => (
                  <li key={node.id}><span>{node.label}</span></li>
                ))}
              </ul>
            </>
          )}
          <div className="gene-note">
            <Info size={12} />
            <p>{t.note}</p>
          </div>
        </aside>
      </div>
    </section>
  )
}
