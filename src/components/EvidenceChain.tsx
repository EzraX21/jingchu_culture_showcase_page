import { useState } from 'react'
import { Check, Copy, ExternalLink, FileText, ShieldCheck } from 'lucide-react'
import { api, type Citation } from '../api'
import type { Language } from '../data'

interface Props {
  citations: Citation[]
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    toggle: '证据链',
    source: '来源',
    region: '申报地区',
    verified: '核验',
    export: '导出引用',
    copied: '已复制',
    noLink: '该片段来自上传资料，暂无外部链接',
    style: '引用格式',
    fail: '引用导出失败',
  },
  en: {
    toggle: 'Evidence chain',
    source: 'Source',
    region: 'Region',
    verified: 'Verified',
    export: 'Export citation',
    copied: 'Copied',
    noLink: 'From an uploaded material; no external link',
    style: 'Citation style',
    fail: 'Could not export citation',
  },
} as const

const STYLES = ['apa', 'bibtex'] as const

export default function EvidenceChain({ citations, language, onToast }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [open, setOpen] = useState(false)
  const [style, setStyle] = useState<(typeof STYLES)[number]>('apa')
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)

  if (!citations.length) return null

  const exportCitation = async (citation: Citation) => {
    if (!citation.heritageId) {
      onToast(t.noLink)
      return
    }
    try {
      const result = await api.citation(citation.heritageId, style)
      await navigator.clipboard.writeText(result.text)
      setCopiedIndex(citation.index)
      window.setTimeout(() => setCopiedIndex(null), 1800)
    } catch {
      onToast(t.fail)
    }
  }

  return (
    <div className={`evidence ${open ? 'open' : ''}`}>
      <button type="button" className="evidence-toggle" onClick={() => setOpen((value) => !value)}>
        <ShieldCheck size={13} />
        {t.toggle}
        <b>{citations.length}</b>
      </button>

      {open && (
        <div className="evidence-panel">
          <div className="evidence-styles">
            <span>{t.style}</span>
            {STYLES.map((item) => (
              <button key={item} className={style === item ? 'active' : ''} onClick={() => setStyle(item)}>
                {item.toUpperCase()}
              </button>
            ))}
          </div>

          <ol className="evidence-list">
            {citations.map((citation) => (
              <li key={`${citation.materialId}-${citation.chunkIndex}-${citation.index}`}>
                <div className="evidence-head">
                  <span className="evidence-index">[{citation.index}]</span>
                  <strong>{citation.title}</strong>
                  {citation.startSec !== null && <em>{Math.round(citation.startSec)}s</em>}
                </div>
                <p className="evidence-snippet">{citation.snippet}</p>
                <div className="evidence-meta">
                  {citation.region && <span>{t.region}：{citation.region}</span>}
                  {citation.sourceUrl ? (
                    <a href={citation.sourceUrl} target="_blank" rel="noreferrer">
                      <FileText size={11} />{t.source}<ExternalLink size={10} />
                    </a>
                  ) : (
                    <span className="muted">{t.noLink}</span>
                  )}
                  {citation.heritageId && (
                    <button className="evidence-export" onClick={() => void exportCitation(citation)}>
                      {copiedIndex === citation.index ? <Check size={11} /> : <Copy size={11} />}
                      {copiedIndex === citation.index ? t.copied : t.export}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  )
}
