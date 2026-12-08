import { useEffect, useMemo, useState } from 'react'
import { ChevronRight, Info, Layers, RefreshCw } from 'lucide-react'
import { api, type GraphData } from '../api'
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
    lead: '按「门类 → 项目 → 传承人」三层展开。先选门类，再选项目，最后看到是谁在做——只显示当前这条线，不再一屏堆满。',
    loading: '正在读取图谱',
    error: '图谱加载失败',
    category: '门类',
    heritage: '项目',
    inheritor: '传承人',
    pickCategory: '点左侧门类展开',
    pickHeritage: '点中间项目查看传承人',
    noInheritor: '该项目暂无登记传承人',
    noProjectWithInheritor: '该门类下暂无登记传承人的项目',
    reset: '全部门类',
    detail: '当前选中',
    open: '查看名录详情',
    countProjects: '个项目',
    countInheritors: '位传承人',
    note: '关系仅来自官方档案：传承人—项目、项目—门类。',
    refresh: '刷新',
    back: '返回',
  },
  en: {
    eyebrow: 'CULTURAL GENE MAP',
    title: 'Cultural Gene Map',
    lead: 'Three layers: category → project → inheritor. Pick a category, then a project, then see who carries it.',
    loading: 'Loading graph',
    error: 'Failed to load graph',
    category: 'Category',
    heritage: 'Project',
    inheritor: 'Inheritor',
    pickCategory: 'Pick a category on the left',
    pickHeritage: 'Pick a project to see inheritors',
    noInheritor: 'No registered inheritor for this project',
    noProjectWithInheritor: 'No project with a registered inheritor in this category',
    reset: 'All categories',
    detail: 'Selected',
    open: 'Open record',
    countProjects: 'projects',
    countInheritors: 'inheritors',
    note: 'Relations come only from official records.',
    refresh: 'Refresh',
    back: 'Back',
  },
} as const

const COL = { category: 190, heritage: 520, inheritor: 850 }
const WIDTH = 1000
const ROW = 34
const TOP = 56

interface LayerNode {
  id: string
  label: string
  sub?: string
  y: number
  meta?: string
}

export default function GeneGraph({ language, onToast, onOpenHeritage }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [data, setData] = useState<GraphData | null>(null)
  const [error, setError] = useState('')
  const [category, setCategory] = useState('')
  const [heritageSlug, setHeritageSlug] = useState('')

  useEffect(() => {
    let cancelled = false
    api.graph({ limit: 200 })
      .then((result) => { if (!cancelled) setData(result) })
      .catch(() => { if (!cancelled) { setError(t.error); onToast(t.error) } })
    return () => { cancelled = true }
  }, [t.error, onToast])

  const model = useMemo(() => {
    if (!data) return null
    const categories = data.nodes.filter((node) => node.type === 'category')
    const heritage = data.nodes.filter((node) => node.type === 'heritage')

    const heritageByCategory = new Map<string, typeof heritage>()
    for (const node of heritage) {
      const key = node.category ?? ''
      const list = heritageByCategory.get(key) ?? []
      list.push(node)
      heritageByCategory.set(key, list)
    }

    const inheritorsByHeritage = new Map<string, { id: string; label: string; project?: string }[]>()
    const nodeById = new Map(data.nodes.map((node) => [node.id, node]))
    for (const edge of data.edges) {
      if (edge.type !== 'inherits') continue
      const inheritor = nodeById.get(edge.source)
      const target = nodeById.get(edge.target)
      if (!inheritor || !target) continue
      const list = inheritorsByHeritage.get(target.slug ?? target.id) ?? []
      list.push({ id: inheritor.id, label: inheritor.label, project: inheritor.project })
      inheritorsByHeritage.set(target.slug ?? target.id, list)
    }

    const withInheritors = new Set<string>()
    for (const [slug, list] of inheritorsByHeritage) {
      if (list.length > 0) withInheritors.add(slug)
    }
    const categoryCounts = new Map<string, number>()
    for (const node of heritage) {
      if (!withInheritors.has(node.slug ?? node.id)) continue
      const key = node.category ?? ''
      categoryCounts.set(key, (categoryCounts.get(key) ?? 0) + 1)
    }

    return { categories, heritageByCategory, inheritorsByHeritage, categoryCounts }
  }, [data])

  const visibleHeritage = useMemo(() => {
    if (!model || !category) return []
    const list = model.heritageByCategory.get(category) ?? []
    // 只显示有登记传承人的项目，避免点进去是空列表
    return list.filter((node) => (model.inheritorsByHeritage.get(node.slug ?? node.id) ?? []).length > 0)
  }, [model, category])

  const visibleInheritors = useMemo(() => {
    if (!model || !heritageSlug) return []
    return model.inheritorsByHeritage.get(heritageSlug) ?? []
  }, [model, heritageSlug])

  const selectedHeritage = useMemo(
    () => (data ? data.nodes.find((node) => node.slug === heritageSlug && node.type === 'heritage') ?? null : null),
    [data, heritageSlug]
  )

  const rows = Math.max(model?.categories.length ?? 0, visibleHeritage.length, visibleInheritors.length, 6)
  const height = TOP * 2 + rows * ROW

  const categories: LayerNode[] = (model?.categories ?? []).map((node, index) => ({
    id: node.id,
    label: node.label,
    sub: `${model?.categoryCounts.get(node.label) ?? 0} ${t.countProjects}`,
    y: TOP + index * ROW,
  }))

  const heritage: LayerNode[] = visibleHeritage.map((node, index) => ({
    id: node.id,
    label: node.label,
    sub: node.city,
    meta: node.slug,
    y: TOP + index * ROW,
  }))

  const inheritors: LayerNode[] = visibleInheritors.map((node, index) => ({
    id: node.id,
    label: node.label,
    sub: node.project,
    y: TOP + index * ROW,
  }))

  if (error) return <div className="gene-error">{error}</div>
  if (!data || !model) return <div className="gene-loading">{t.loading}…</div>

  const categoryY = new Map(categories.map((node) => [node.id, node.y]))
  const heritageY = new Map(heritage.map((node) => [node.id, node.y]))
  const activeCategoryY = categoryY.get(`c:${category}`) ?? null
  const activeHeritageY = heritageY.get(`h:${heritageSlug}`) ?? null

  return (
    <section className="gene-graph">
      <header className="gene-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="gene-lead">{t.lead}</p>
        </div>
        <div className="gene-stats">
          <span><Layers size={14} />{data.stats.categories} {t.category}</span>
          <span>{data.stats.heritage} {t.heritage}</span>
          <span>{data.stats.inheritors} {t.inheritor}</span>
          <button className="gene-refresh" onClick={() => { setData(null); setError('') }} aria-label={t.refresh}>
            <RefreshCw size={14} />
          </button>
        </div>
      </header>

      <div className="gene-crumbs">
        <button className={!category ? 'active' : ''} onClick={() => { setCategory(''); setHeritageSlug('') }}>{t.reset}</button>
        {category && (
          <>
            <ChevronRight size={13} />
            <button className={!heritageSlug ? 'active' : ''} onClick={() => setHeritageSlug('')}>{category}</button>
          </>
        )}
        {selectedHeritage && (
          <>
            <ChevronRight size={13} />
            <span className="gene-crumb-current">{selectedHeritage.label}</span>
          </>
        )}
      </div>

      <div className="gene-body">
        <div className="gene-layered">
          <div className="gene-col-head" style={{ left: `${(COL.category / WIDTH) * 100}%` }}>{t.category}</div>
          <div className="gene-col-head" style={{ left: `${(COL.heritage / WIDTH) * 100}%` }}>{t.heritage}</div>
          <div className="gene-col-head" style={{ left: `${(COL.inheritor / WIDTH) * 100}%` }}>{t.inheritor}</div>

          <svg viewBox={`0 0 ${WIDTH} ${height}`} className="gene-layered-svg" role="img" aria-label={t.title}>
            {/* 门类 → 项目 */}
            {category && activeCategoryY !== null && heritage.map((node) => (
              <path
                key={`link-${node.id}`}
                className="gene-link"
                d={`M ${COL.category + 120} ${activeCategoryY} C ${COL.category + 240} ${activeCategoryY}, ${COL.heritage - 120} ${node.y}, ${COL.heritage - 8} ${node.y}`}
              />
            ))}
            {/* 项目 → 传承人 */}
            {heritageSlug && activeHeritageY !== null && inheritors.map((node) => (
              <path
                key={`link2-${node.id}`}
                className="gene-link inherits"
                d={`M ${COL.heritage + 150} ${activeHeritageY} C ${COL.heritage + 250} ${activeHeritageY}, ${COL.inheritor - 110} ${node.y}, ${COL.inheritor - 8} ${node.y}`}
              />
            ))}

            {/* 门类列 */}
            {categories.map((node) => (
              <g
                key={node.id}
                className={`gene-lnode category ${`c:${category}` === node.id ? 'active' : ''}`}
                transform={`translate(${COL.category}, ${node.y})`}
                onClick={() => { setCategory(node.label); setHeritageSlug('') }}
              >
                <rect className="gene-hit" x={-14} y={-16} width={286} height={32} />
                <circle r={9} />
                <text x={16} y={4} className="gene-lnode-label">{node.label}</text>
                <text x={16} y={18} className="gene-lnode-sub">{node.sub}</text>
              </g>
            ))}

            {/* 项目列 */}
            {heritage.map((node) => (
              <g
                key={node.id}
                className={`gene-lnode heritage ${node.meta === heritageSlug ? 'active' : ''}`}
                transform={`translate(${COL.heritage}, ${node.y})`}
                onClick={() => setHeritageSlug(node.meta ?? '')}
              >
                <rect className="gene-hit" x={-12} y={-16} width={352} height={32} />
                <circle r={7} />
                <text x={14} y={4} className="gene-lnode-label">{node.label}</text>
                {node.sub && <text x={14} y={17} className="gene-lnode-sub">{node.sub}</text>}
              </g>
            ))}

            {/* 传承人列 */}
            {inheritors.map((node) => (
              <g key={node.id} className="gene-lnode inheritor" transform={`translate(${COL.inheritor}, ${node.y})`}>
                <rect className="gene-hit" x={-12} y={-16} width={160} height={32} />
                <circle r={6} />
                <text x={14} y={4} className="gene-lnode-label">{node.label}</text>
                {node.sub && <text x={14} y={17} className="gene-lnode-sub">{node.sub}</text>}
              </g>
            ))}

            {/* 空状态提示 */}
            {!category && (
              <text x={COL.heritage} y={TOP + 40} className="gene-empty-hint">{t.pickCategory}</text>
            )}
            {category && visibleHeritage.length === 0 && (
              <text x={COL.heritage} y={TOP + 40} className="gene-empty-hint">{t.noProjectWithInheritor}</text>
            )}
            {category && !heritageSlug && (
              <text x={COL.inheritor} y={TOP + 40} className="gene-empty-hint">{t.pickHeritage}</text>
            )}
            {category && heritageSlug && inheritors.length === 0 && (
              <text x={COL.inheritor} y={TOP + 40} className="gene-empty-hint">{t.noInheritor}</text>
            )}
          </svg>
        </div>

        <aside className="gene-side">
          <h3>{t.detail}</h3>
          {!selectedHeritage && <p className="gene-hint">{category ? t.pickHeritage : t.pickCategory}</p>}
          {selectedHeritage && (
            <>
              <div className="gene-card heritage">
                <span>{t.heritage}</span>
                <strong>{selectedHeritage.label}</strong>
                {selectedHeritage.category && <small>{selectedHeritage.category}</small>}
                {selectedHeritage.city && <small>{selectedHeritage.city}</small>}
                <small>{inheritors.length} {t.countInheritors}</small>
              </div>
              {selectedHeritage.slug && onOpenHeritage && (
                <button className="gene-open" onClick={() => onOpenHeritage(selectedHeritage.slug as string)}>{t.open}</button>
              )}
              <ul className="gene-neighbors">
                {inheritors.map((node) => (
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
