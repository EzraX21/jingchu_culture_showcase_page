import { useEffect, useMemo, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  ArrowRight, BookOpen, ExternalLink, Search, ShieldCheck, UserRound, X,
} from 'lucide-react'
import { api, type InheritorListResult, type InheritorSummary } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'REPRESENTATIVE INHERITORS · VERIFIED ARCHIVE',
    title: '荆楚非遗传承人',
    lead: '141 位国家级代表性传承人。不是“大师”标签的堆砌，而是可回到官方档案的姓名、项目、地区与生平。',
    search: '搜索姓名、项目、地区或生平',
    all: '全部',
    detail: '查看档案',
    load: '加载更多',
    empty: '没有匹配的传承人。试试更短的关键词。',
    source: '官方档案',
    sourceNote: '数据来自中国非物质文化遗产网国家级代表性传承人公布名单；出生年份与生平为官方公开信息摘录。',
    verified: '核验',
    project: '代表性项目',
    region: '申报地区',
    birth: '出生',
    nation: '民族',
    sex: '性别',
    close: '关闭',
    notDisclosed: '未公开',
  },
  en: {
    eyebrow: 'REPRESENTATIVE INHERITORS · VERIFIED ARCHIVE',
    title: 'Jingchu ICH Inheritors',
    lead: '141 national-level representative inheritors — names, projects, regions and biographies linked back to the official archive.',
    search: 'Search a name, project, region or biography',
    all: 'All',
    detail: 'View archive',
    load: 'Load more',
    empty: 'No matching inheritors. Try a shorter keyword.',
    source: 'Official archive',
    sourceNote: 'Data from the official national representative inheritor register; birth year and biography are public excerpts.',
    verified: 'Verified',
    project: 'Project',
    region: 'Region',
    birth: 'Born',
    nation: 'Ethnicity',
    sex: 'Gender',
    close: 'Close',
    notDisclosed: 'Not disclosed',
  },
} as const

export default function InheritorExplorer({ language, onToast }: Props) {
  const t = UI[language === 'zh' ? 'zh' : 'en']
  const [data, setData] = useState<InheritorListResult | null>(null)
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('')
  const [visible, setVisible] = useState(9)
  const [selected, setSelected] = useState<InheritorSummary | null>(null)

  useEffect(() => {
    let cancelled = false
    api.inheritors({ limit: 200 })
      .then((result) => { if (!cancelled) setData(result) })
      .catch(() => { if (!cancelled) onToast(language === 'zh' ? '传承人档案加载失败' : 'Could not load inheritor records.') })
    return () => { cancelled = true }
  }, [language, onToast])

  useEffect(() => { setVisible(9) }, [q, category])

  useEffect(() => {
    if (!selected) return
    const previous = document.body.style.overflow
    const onKeyDown = (event: KeyboardEvent) => { if (event.key === 'Escape') setSelected(null) }
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKeyDown)
    return () => {
      document.body.style.overflow = previous
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [selected])

  const filtered = useMemo(() => {
    if (!data) return []
    const query = q.trim().toLowerCase()
    return data.items.filter((item) => {
      if (category && item.category !== category) return false
      if (!query) return true
      return [item.name, item.project, item.region, item.category, item.bio]
        .join(' ')
        .toLowerCase()
        .includes(query)
    })
  }, [data, q, category])

  return (
    <section className="inheritors-section" id="inheritors">
      <div className="section-heading">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}<em>{data?.stats.total ?? 141}</em></h2>
          <p className="section-lead">{t.lead}</p>
        </div>
        <div className="section-stats" aria-label="传承人统计">
          <div><strong>{data?.stats.total ?? 141}</strong><span>{language === 'zh' ? '代表性传承人' : 'INHERITORS'}</span></div>
          <div><strong>{data?.stats.categories ?? 10}</strong><span>{language === 'zh' ? '门类覆盖' : 'CATEGORIES'}</span></div>
          <div><strong>{data?.stats.cities ?? 17}</strong><span>{language === 'zh' ? '市州覆盖' : 'CITIES'}</span></div>
        </div>
      </div>

      <div className="heritage-toolbar">
        <label className="heritage-search">
          <Search size={16} />
          <input value={q} onChange={(event) => setQ(event.target.value)} placeholder={t.search} aria-label={t.search} />
          {q && <button type="button" onClick={() => setQ('')} aria-label="clear"><X size={14} /></button>}
        </label>
      </div>

      <div className="category-strip" role="tablist" aria-label={t.title}>
        <button className={!category ? 'active' : ''} onClick={() => setCategory('')}>{t.all}<span>{data?.stats.total ?? 141}</span></button>
        {data?.facets.categories.map((item) => (
          <button className={category === item.name ? 'active' : ''} key={item.name} onClick={() => setCategory(item.name)}>
            {item.name}<span>{item.count}</span>
          </button>
        ))}
      </div>

      {!data && <div className="heritage-loading"><i /><i /><i /><span>{language === 'zh' ? '正在读取传承人档案' : 'Reading inheritor archive'}…</span></div>}
      {data && filtered.length === 0 && <div className="heritage-empty">{t.empty}</div>}

      <div className="inheritor-grid">
        {filtered.slice(0, visible).map((item, index) => (
          <article className="inheritor-card" key={item.slug}>
            <button className="inheritor-main" onClick={() => setSelected(item)}>
              <span className="inheritor-index">{String(index + 1).padStart(2, '0')}</span>
              <span className="inheritor-avatar"><UserRound size={22} /></span>
              <span className="inheritor-body">
                <strong>{item.name}</strong>
                <small>{item.sex}{item.birth ? ` · ${item.birth}` : ''}{item.nation ? ` · ${item.nation}` : ''}</small>
                <p>{item.project}</p>
                <em>{item.region}</em>
              </span>
              <ArrowRight size={15} className="inheritor-arrow" />
            </button>
          </article>
        ))}
      </div>

      {filtered.length > visible && (
        <div className="heritage-more">
          <button className="button secondary" onClick={() => setVisible((value) => value + 9)}>
            {t.load}<span>{filtered.length - visible}</span><ArrowRight size={15} />
          </button>
        </div>
      )}

      {selected && createPortal((
        <div className="heritage-detail-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setSelected(null) }}>
          <article className="heritage-detail inheritor-detail" role="dialog" aria-modal="true" aria-label={selected.name}>
            <button className="modal-close" onClick={() => setSelected(null)} aria-label={t.close}><X size={18} /></button>
            <div className="detail-accent" style={{ '--accent': '#d7bb7b' } as React.CSSProperties} />
            <div className="detail-eyebrow"><UserRound size={14} />{selected.category}<i />{language === 'zh' ? '国家级代表性传承人' : 'NATIONAL REPRESENTATIVE'}</div>
            <h3>{selected.name}</h3>
            <p className="detail-sub">{selected.region} · {selected.project} · {selected.batch}</p>

            <div className="detail-facts">
              <div><span>{t.sex}</span><strong>{selected.sex || '—'}</strong></div>
              <div><span>{t.birth}</span><strong>{selected.birth || t.notDisclosed}</strong></div>
              <div><span>{t.nation}</span><strong>{selected.nation || '—'}</strong></div>
              <div><span>{t.project}</span><strong>{selected.project}（{selected.projectNum}）</strong></div>
              <div><span>{t.region}</span><strong>{selected.region}</strong></div>
              <div><span>{language === 'zh' ? '批次' : 'Batch'}</span><strong>{selected.batch || '—'}</strong></div>
            </div>

            <div className="detail-section">
              <span><BookOpen size={13} />{language === 'zh' ? '生平与传承' : 'Biography'}</span>
              <p>{selected.bio || (language === 'zh' ? '官方档案暂未提供生平摘录。' : 'No biography excerpt available.')}</p>
            </div>

            <div className="detail-source">
              <ShieldCheck size={16} />
              <div>
                <strong>{t.source}</strong>
                <p>{t.sourceNote}</p>
                <a href={selected.sourceUrl} target="_blank" rel="noreferrer">{selected.sourceName}<ExternalLink size={13} /></a>
                <small>{t.verified} {selected.verifiedAt}</small>
              </div>
            </div>
          </article>
        </div>
      ), document.querySelector('.app-shell') ?? document.body)}
    </section>
  )
}
