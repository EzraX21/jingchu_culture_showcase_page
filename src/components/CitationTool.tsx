import { useEffect, useState } from 'react'
import { Check, Copy, ExternalLink, FileText, Quote, Search, ShieldCheck } from 'lucide-react'
import { api, type CitationExport, type HeritageSummary } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'CITATION TOOL · VERIFIED SOURCES',
    title: '引用工具',
    lead: '写论文、做策展方案时需要引用非遗条目。这里按官方档案生成 APA / Chicago / BibTeX / RIS，附核验日期与访问日期。',
    search: '搜索项目名、门类或地区',
    results: '检索结果',
    empty: '输入关键词开始检索',
    noResult: '没有匹配的条目',
    pick: '选择左侧条目查看引用',
    style: '引用格式',
    copy: '复制',
    copied: '已复制',
    source: '官方来源',
    verified: '核验日期',
    accessed: '访问日期',
    note: '引用字段全部来自官方档案，不虚构作者或出版信息。',
  },
  en: {
    eyebrow: 'CITATION TOOL · VERIFIED SOURCES',
    title: 'Citation Tool',
    lead: 'Generate APA / Chicago / BibTeX / RIS from official records, with verification and access dates.',
    search: 'Search by name, category or region',
    results: 'Results',
    empty: 'Type a keyword to search',
    noResult: 'No matching records',
    pick: 'Pick a record to see its citation',
    style: 'Style',
    copy: 'Copy',
    copied: 'Copied',
    source: 'Official source',
    verified: 'Verified',
    accessed: 'Accessed',
    note: 'All fields come from the official record; no invented authors or publishers.',
  },
} as const

const STYLES = ['apa', 'chicago', 'bibtex', 'ris'] as const

export default function CitationTool({ language, onToast }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<HeritageSummary[]>([])
  const [selected, setSelected] = useState<HeritageSummary | null>(null)
  const [style, setStyle] = useState<(typeof STYLES)[number]>('apa')
  const [citation, setCitation] = useState<CitationExport | null>(null)
  const [copied, setCopied] = useState(false)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let cancelled = false
    if (!query.trim()) {
      setResults([])
      return
    }
    setLoading(true)
    const timer = window.setTimeout(() => {
      api.heritage({ q: query.trim(), limit: 12 })
        .then((result) => { if (!cancelled) setResults(result.items) })
        .catch(() => { if (!cancelled) onToast(t.noResult) })
        .finally(() => { if (!cancelled) setLoading(false) })
    }, 260)
    return () => { cancelled = true; window.clearTimeout(timer) }
  }, [query, onToast, t.noResult])

  useEffect(() => {
    let cancelled = false
    if (!selected) {
      setCitation(null)
      return
    }
    api.citation(selected.slug, style)
      .then((result) => { if (!cancelled) setCitation(result) })
      .catch(() => { if (!cancelled) setCitation(null) })
    return () => { cancelled = true }
  }, [selected, style])

  const copy = async () => {
    if (!citation) return
    try {
      await navigator.clipboard.writeText(citation.text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      onToast(t.noResult)
    }
  }

  return (
    <section className="citation-tool">
      <header className="citation-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="citation-lead">{t.lead}</p>
        </div>
      </header>

      <div className="citation-body">
        <div className="citation-list-panel">
          <label className="citation-search">
            <Search size={15} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={t.search}
              aria-label={t.search}
            />
          </label>

          <div className="citation-results">
            {!query.trim() && <p className="citation-hint">{t.empty}</p>}
            {query.trim() && !loading && results.length === 0 && <p className="citation-hint">{t.noResult}</p>}
            {results.map((item) => (
              <button
                key={item.slug}
                className={`citation-item ${selected?.slug === item.slug ? 'active' : ''}`}
                onClick={() => setSelected(item)}
              >
                <strong>{item.name}</strong>
                <small>{item.category} · {item.region}</small>
                <em>{item.code}</em>
              </button>
            ))}
          </div>
        </div>

        <div className="citation-panel">
          {!selected && <p className="citation-hint">{t.pick}</p>}

          {selected && (
            <>
              <div className="citation-record">
                <span className="citation-record-eyebrow"><ShieldCheck size={13} />{t.source}</span>
                <strong>{selected.name}</strong>
                <dl>
                  <div><dt>{language === 'zh' ? '门类' : 'Category'}</dt><dd>{selected.category}</dd></div>
                  <div><dt>{language === 'zh' ? '地区' : 'Region'}</dt><dd>{selected.region}</dd></div>
                  <div><dt>{language === 'zh' ? '批次' : 'Batch'}</dt><dd>{selected.batch}</dd></div>
                  <div><dt>{language === 'zh' ? '编号' : 'Code'}</dt><dd>{selected.code}</dd></div>
                </dl>
                {selected.sourceUrl && (
                  <a href={selected.sourceUrl} target="_blank" rel="noreferrer">
                    <FileText size={12} />{t.source}<ExternalLink size={11} />
                  </a>
                )}
              </div>

              <div className="citation-styles">
                <span>{t.style}</span>
                {STYLES.map((item) => (
                  <button key={item} className={style === item ? 'active' : ''} onClick={() => setStyle(item)}>
                    {item.toUpperCase()}
                  </button>
                ))}
              </div>

              <div className="citation-output">
                <Quote size={14} />
                <pre>{citation?.text ?? ''}</pre>
                <button className="citation-copy" onClick={() => void copy()}>
                  {copied ? <Check size={14} /> : <Copy size={14} />}
                  {copied ? t.copied : t.copy}
                </button>
              </div>

              {citation && (
                <p className="citation-meta">
                  {t.verified}：{citation.verifiedAt ?? '—'} · {t.accessed}：{citation.accessedAt}
                </p>
              )}
            </>
          )}

          <p className="citation-note">{t.note}</p>
        </div>
      </div>
    </section>
  )
}
