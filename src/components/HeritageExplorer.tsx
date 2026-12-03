import { useEffect, useMemo, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  ArrowRight, ArrowUpRight, Bookmark, BookmarkCheck, Check, CirclePause, ExternalLink,
  Headphones, Landmark, MapPin, Search, ShieldCheck, Sparkles, UserRound, X,
} from 'lucide-react'
import { api, type FavoriteEntry, type HeritageDetail, type HeritageSummary, type HeritageListResult } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  isFavorite: (kind: FavoriteEntry['kind'], id: string) => boolean
  onToggleFavorite: (entry: FavoriteEntry) => void
  onToast: (message: string) => void
  onOpenMap: (city: string) => void
}

const UI = {
  zh: {
    eyebrow: 'ICH CATALOGUE · VERIFIED SOURCES',
    title: '荆楚非遗图鉴',
    lead: '145 项国家级非遗，按十大门类、批次与申报地区整理。每条记录附官方来源与核验日期，不再把“搜索结果”当“文化事实”。',
    search: '搜索项目、技艺、地区或保护单位',
    all: '全部',
    region: '全部地区',
    source: '官方来源',
    verified: '核验',
    detail: '查看详情',
    load: '加载更多',
    empty: '没有匹配的项目。试试更短的关键词，或切换门类。',
    loading: '正在读取名录',
    error: '名录加载失败，请确认后端已启动。',
    favorite: '加入行囊',
    favorited: '已进行囊',
    close: '关闭',
    brief: '名录简介',
    story: '档案摘录',
    protection: '保护单位',
    code: '名录编号',
    batch: '批次',
    regionLabel: '申报地区',
    sourceNote: '数据来自中国非物质文化遗产网国家级名录，简介为官方文本摘录；完整信息以官方页面为准。',
    map: '查看同城文化坐标',
    listen: '听简介',
    stopListen: '停止朗读',
  },
  en: {
    eyebrow: 'ICH CATALOGUE · VERIFIED SOURCES',
    title: 'Jingchu ICH Catalogue',
    lead: '145 national-level intangible cultural heritage entries, organised by category, batch and region — each with an official source and verification date.',
    search: 'Search an item, craft, region or protection unit',
    all: 'All',
    region: 'All regions',
    source: 'Official source',
    verified: 'Verified',
    detail: 'View record',
    load: 'Load more',
    empty: 'No matching records. Try a shorter keyword or another category.',
    loading: 'Reading the catalogue',
    error: 'Catalogue unavailable. Check that the backend is running.',
    favorite: 'Save to pouch',
    favorited: 'Saved',
    close: 'Close',
    brief: 'Summary',
    story: 'Archive excerpt',
    protection: 'Protection unit',
    code: 'Register no.',
    batch: 'Batch',
    regionLabel: 'Region',
    sourceNote: 'Data comes from the official national ICH register; summaries are excerpts. Refer to the official page for the full record.',
    map: 'See sites in this city',
    listen: 'Listen',
    stopListen: 'Stop',
  },
} as const

export default function HeritageExplorer({ language, isFavorite, onToggleFavorite, onToast, onOpenMap }: Props) {
  const t = UI[language === 'zh' ? 'zh' : 'en']
  const [data, setData] = useState<HeritageListResult | null>(null)
  const [error, setError] = useState('')
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('')
  const [region, setRegion] = useState('')
  const [visible, setVisible] = useState(9)
  const [selected, setSelected] = useState<HeritageSummary | null>(null)
  const [detail, setDetail] = useState<HeritageDetail | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [speaking, setSpeaking] = useState(false)

  useEffect(() => {
    let cancelled = false
    api.heritage({ limit: 200 })
      .then((result) => { if (!cancelled) { setData(result); setError('') } })
      .catch(() => { if (!cancelled) setError(t.error) })
    return () => { cancelled = true }
  }, [t.error])

  const filtered = useMemo(() => {
    if (!data) return []
    const query = q.trim().toLowerCase()
    return data.items.filter((item) => {
      if (category && item.category !== category) return false
      if (region && item.region !== region) return false
      if (!query) return true
      return [item.name, item.summary, item.region, item.protectionUnit, item.category, ...item.tags]
        .join(' ')
        .toLowerCase()
        .includes(query)
    })
  }, [data, q, category, region])

  useEffect(() => { setVisible(9) }, [q, category, region])

  useEffect(() => () => window.speechSynthesis?.cancel(), [])

  useEffect(() => {
    if (!selected) return
    const previous = document.body.style.overflow
    const onKeyDown = (event: KeyboardEvent) => { if (event.key === 'Escape') closeDetail() }
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKeyDown)
    return () => {
      document.body.style.overflow = previous
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [selected])

  const openDetail = async (item: HeritageSummary) => {
    window.speechSynthesis?.cancel()
    setSpeaking(false)
    setSelected(item)
    setDetail(null)
    setDetailLoading(true)
    try {
      setDetail(await api.heritageDetail(item.slug))
    } catch {
      onToast(language === 'zh' ? '详情加载失败，请稍后重试' : 'Could not load this record.')
    } finally {
      setDetailLoading(false)
    }
  }

  const closeDetail = () => {
    window.speechSynthesis?.cancel()
    setSpeaking(false)
    setSelected(null)
    setDetail(null)
  }

  const toggleSpeech = () => {
    if (!('speechSynthesis' in window)) {
      onToast(language === 'zh' ? '当前浏览器不支持语音朗读' : 'Speech is not supported in this browser.')
      return
    }
    if (speaking) {
      window.speechSynthesis.cancel()
      setSpeaking(false)
      return
    }
    if (!selected) return
    const utterance = new SpeechSynthesisUtterance(`${selected.name}。${summaryText}`)
    utterance.lang = 'zh-CN'
    utterance.rate = 0.9
    utterance.onend = () => setSpeaking(false)
    utterance.onerror = () => setSpeaking(false)
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(utterance)
    setSpeaking(true)
  }

  const summaryText = detail?.summary || selected?.summary || ''
  const storyText = detail?.story || ''
  const storyBase = summaryText.replace(/…$/, '').trim()
  const storyRest = storyText.startsWith(storyBase)
    ? storyText.slice(storyBase.length).replace(/^[，。；;、\s]+/, '')
    : storyText
  const showStory = storyRest.length > 20 && storyRest !== summaryText

  return (
    <section className="heritage-section" id="heritage">
      <div className="section-heading">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}<em>{data?.stats.total ?? 145}</em></h2>
          <p className="section-lead">{t.lead}</p>
        </div>
        <div className="section-stats" aria-label="名录统计">
          <div><strong>{data?.stats.total ?? 145}</strong><span>{language === 'zh' ? '国家级项目' : 'NATIONAL ITEMS'}</span></div>
          <div><strong>{data?.stats.categories ?? 10}</strong><span>{language === 'zh' ? '十大门类' : 'CATEGORIES'}</span></div>
          <div><strong>{data?.stats.cities ?? 17}</strong><span>{language === 'zh' ? '市州覆盖' : 'CITIES'}</span></div>
        </div>
      </div>

      <div className="heritage-toolbar">
        <label className="heritage-search">
          <Search size={16} />
          <input value={q} onChange={(event) => setQ(event.target.value)} placeholder={t.search} aria-label={t.search} />
          {q && <button type="button" onClick={() => setQ('')} aria-label="clear"><X size={14} /></button>}
        </label>
        <label className="heritage-region">
          <MapPin size={14} />
          <select value={region} onChange={(event) => setRegion(event.target.value)} aria-label={t.region}>
            <option value="">{t.region}</option>
            {data?.facets.cities.map((item) => <option value={item.name} key={item.name}>{item.name === '湖北省' ? '跨地区' : item.name}（{item.count}）</option>)}
          </select>
        </label>
      </div>

      <div className="category-strip" role="tablist" aria-label={t.title}>
        <button className={!category ? 'active' : ''} onClick={() => setCategory('')}>
          {t.all}<span>{data?.stats.total ?? 145}</span>
        </button>
        {data?.facets.categories.map((item) => (
          <button className={category === item.name ? 'active' : ''} key={item.name} onClick={() => setCategory(item.name)}>
            {item.name}<span>{item.count}</span>
          </button>
        ))}
      </div>

      {!data && !error && (
        <div className="heritage-loading"><i /><i /><i /><span>{t.loading}…</span></div>
      )}
      {error && <div className="heritage-error"><Sparkles size={17} />{error}</div>}

      {data && filtered.length === 0 && <div className="heritage-empty">{t.empty}</div>}

      <div className="heritage-grid">
        {filtered.slice(0, visible).map((item) => {
          const saved = isFavorite('heritage', item.slug)
          return (
            <article className="heritage-card" key={item.slug} style={{ '--accent': item.accent } as React.CSSProperties}>
              <button className="heritage-card-main" onClick={() => void openDetail(item)}>
                <span className="heritage-code">{item.code || '—'}</span>
                <span className="heritage-category">{item.category}</span>
                <h3>{item.name}</h3>
                <p className="heritage-meta">{item.region}<i />{item.batch}</p>
                <p className="heritage-summary">{item.summary}</p>
                <span className="heritage-card-foot"><span>{t.detail}</span><ArrowUpRight size={15} /></span>
              </button>
              <button
                className={`favorite-button ${saved ? 'saved' : ''}`}
                aria-pressed={saved}
                aria-label={saved ? t.favorited : t.favorite}
                onClick={() => onToggleFavorite({ kind: 'heritage', id: item.slug, name: item.name, meta: `${item.category} · ${item.region}`, sourceUrl: item.sourceUrl })}
              >
                {saved ? <BookmarkCheck size={17} /> : <Bookmark size={17} />}
              </button>
            </article>
          )
        })}
      </div>

      {filtered.length > visible && (
        <div className="heritage-more">
          <button className="button secondary" onClick={() => setVisible((value) => value + 9)}>
            {t.load}<span>{filtered.length - visible}</span><ArrowRight size={15} />
          </button>
        </div>
      )}

      {selected && createPortal((
        <div className="heritage-detail-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) closeDetail() }}>
          <article className="heritage-detail" role="dialog" aria-modal="true" aria-label={selected.name}>
            <button className="modal-close" onClick={closeDetail} aria-label={t.close}><X size={18} /></button>
            <div className="detail-accent" style={{ '--accent': selected.accent } as React.CSSProperties} />
            <div className="detail-eyebrow"><Landmark size={14} />{selected.category}<i />{selected.level}</div>
            <h3>{selected.name}</h3>
            <p className="detail-sub">{selected.region} · {selected.batch} · {selected.code}</p>
            <button className={`detail-listen ${speaking ? 'playing' : ''}`} onClick={toggleSpeech}>
              {speaking ? <CirclePause size={15} /> : <Headphones size={15} />}
              {speaking ? t.stopListen : t.listen}
              <i /><i /><i />
            </button>

            <div className="detail-facts">
              <div><span>{t.code}</span><strong>{selected.code || '—'}</strong></div>
              <div><span>{t.batch}</span><strong>{selected.batch || '—'}</strong></div>
              <div><span>{t.regionLabel}</span><strong>{selected.region || '—'}</strong></div>
              <div><span>{t.protection}</span><strong>{selected.protectionUnit || '—'}</strong></div>
            </div>

            {detailLoading && <div className="detail-loading"><i /><i /><i /></div>}
            {!detailLoading && (
              <>
                <div className="detail-section">
                  <span>{t.brief}</span>
                  <p>{detail?.summary || selected.summary}</p>
                </div>
                {showStory && (
                  <div className="detail-section">
                    <span>{t.story}</span>
                    <p>{storyRest.startsWith('…') ? storyRest : `…${storyRest}`}</p>
                  </div>
                )}
                {detail?.inheritorRecords && detail.inheritorRecords.length > 0 && (
                  <div className="detail-section">
                    <span><UserRound size={13} />{language === 'zh' ? '代表性传承人' : 'Representative inheritors'}</span>
                    <div className="detail-inheritors">
                      {detail.inheritorRecords.map((person) => (
                        <a key={person.slug} href={person.sourceUrl} target="_blank" rel="noreferrer">
                          <strong>{person.name}</strong>
                          <small>{person.sex}{person.birth ? ` · ${person.birth}` : ''}{person.nation ? ` · ${person.nation}` : ''}</small>
                          <ExternalLink size={12} />
                        </a>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}

            <div className="detail-source">
              <ShieldCheck size={16} />
              <div>
                <strong>{t.source}</strong>
                <p>{t.sourceNote}</p>
                <a href={selected.sourceUrl} target="_blank" rel="noreferrer">{selected.sourceName}<ExternalLink size={13} /></a>
                <small>{t.verified} {selected.verifiedAt}</small>
              </div>
            </div>

            <div className="detail-actions">
              <button
                className={`button ${isFavorite('heritage', selected.slug) ? 'secondary' : 'primary'}`}
                onClick={() => onToggleFavorite({ kind: 'heritage', id: selected.slug, name: selected.name, meta: `${selected.category} · ${selected.region}`, sourceUrl: selected.sourceUrl })}
              >
                {isFavorite('heritage', selected.slug) ? <Check size={16} /> : <Bookmark size={16} />}
                {isFavorite('heritage', selected.slug) ? t.favorited : t.favorite}
              </button>
              <button className="button secondary" onClick={() => { closeDetail(); onOpenMap(selected.city) }}>
                <MapPin size={16} />{t.map}
              </button>
            </div>
          </article>
        </div>
      ), document.querySelector('.app-shell') ?? document.body)}
    </section>
  )
}
