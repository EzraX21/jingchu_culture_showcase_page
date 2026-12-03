import { useEffect, useState } from 'react'
import {
  AlertTriangle, BarChart3, BookOpen, MapPin, MessageSquare, ShieldCheck, Users,
} from 'lucide-react'
import { api, type AnalyticsSummary } from '../api'
import type { Language } from '../data'

const LABELS = {
  zh: {
    title: '内容运营看板',
    lead: '只读统计：内容覆盖、来源完整度、问答质量与待补缺口。数据来自当前 SQLite，不上传第三方。',
    content: '内容资产',
    quality: '数据完整度',
    questions: '问答质量',
    categories: '门类分布',
    gaps: '待补内容',
    heritage: '非遗项目',
    inheritors: '传承人',
    sites: '文化坐标',
    materials: '资料',
    asked: '累计提问',
    source: '官方来源',
    summary: '简介',
    unit: '保护单位',
    linked: '传承人关联',
    zero: '零引用回答',
    recent: '近 7 天提问',
    noStory: '缺档案摘录',
    empty: '暂无数据',
    note: '缺口只表示“尚未导入/匹配”，不代表该项目没有传承人。',
  },
  en: {
    title: 'Content operations',
    lead: 'Read-only view of coverage, source completeness, Q&A quality and content gaps, computed from the local SQLite database.',
    content: 'Content assets',
    quality: 'Data completeness',
    questions: 'Q&A quality',
    categories: 'Categories',
    gaps: 'Content gaps',
    heritage: 'ICH items',
    inheritors: 'Inheritors',
    sites: 'Sites',
    materials: 'Materials',
    asked: 'Questions',
    source: 'Official source',
    summary: 'Summary',
    unit: 'Protection unit',
    linked: 'Inheritor link',
    zero: 'Zero-citation answers',
    recent: 'Questions (7d)',
    noStory: 'Missing excerpt',
    empty: 'No data yet',
    note: 'A gap means “not imported/matched yet”, not that the project has no inheritor.',
  },
} as const

function pct(value: number) {
  return `${Math.round(value * 100)}%`
}

export default function OpsDashboard({ language }: { language: Language }) {
  const t = LABELS[language === 'zh' ? 'zh' : 'en']
  const [data, setData] = useState<AnalyticsSummary | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    api.analyticsSummary()
      .then((result) => { if (!cancelled) setData(result) })
      .catch(() => { if (!cancelled) setError(language === 'zh' ? '看板数据加载失败' : 'Could not load dashboard.') })
    return () => { cancelled = true }
  }, [language])

  if (error) return <div className="ops-error"><AlertTriangle size={18} />{error}</div>
  if (!data) return <div className="ops-loading"><i /><i /><i /><span>{language === 'zh' ? '正在汇总内容健康度' : 'Aggregating content health'}…</span></div>

  const quality = [
    { label: t.source, value: data.quality.sourcePct },
    { label: t.summary, value: data.quality.summaryPct },
    { label: t.unit, value: data.quality.protectionUnitPct },
    { label: t.linked, value: data.quality.inheritorLinkedPct },
  ]
  const maxCategory = Math.max(1, ...data.categories.map((item) => item.count))

  return (
    <>
      <div className="modal-eyebrow"><BarChart3 size={15} />CONTENT OPERATIONS · READ ONLY</div>
      <h2>{t.title}</h2>
      <p className="modal-lead">{t.lead}</p>

      <div className="ops-stat-grid">
        <div><BookOpen size={17} /><strong>{data.content.heritage}</strong><span>{t.heritage}</span></div>
        <div><Users size={17} /><strong>{data.content.inheritors}</strong><span>{t.inheritors}</span></div>
        <div><MapPin size={17} /><strong>{data.content.sites}</strong><span>{t.sites}</span></div>
        <div><MessageSquare size={17} /><strong>{data.content.questions}</strong><span>{t.asked}</span></div>
      </div>

      <div className="ops-columns">
        <section className="ops-block">
          <h3><ShieldCheck size={15} />{t.quality}</h3>
          {quality.map((row) => (
            <div className="ops-quality" key={row.label}>
              <div><span>{row.label}</span><strong>{pct(row.value)}</strong></div>
              <i><b style={{ width: `${Math.round(row.value * 100)}%` }} /></i>
            </div>
          ))}
          <p className="ops-note">{data.quality.noStory} {t.noStory}</p>
        </section>

        <section className="ops-block">
          <h3><MessageSquare size={15} />{t.questions}</h3>
          <div className="ops-question-stats">
            <div><strong>{data.questions.zeroCitation}</strong><span>{t.zero}</span></div>
            <div><strong>{data.questions.recent7d}</strong><span>{t.recent}</span></div>
          </div>
          <div className="ops-questions">
            {data.questions.top.length === 0 && <p className="ops-note">{t.empty}</p>}
            {data.questions.top.map((item) => (
              <div key={item.question}>
                <span>{item.question}</span>
                <b>{item.count}</b>
              </div>
            ))}
          </div>
        </section>
      </div>

      <div className="ops-columns">
        <section className="ops-block">
          <h3><BarChart3 size={15} />{t.categories}</h3>
          <div className="ops-categories">
            {data.categories.map((item) => (
              <div key={item.name}>
                <span>{item.name}</span>
                <i><b style={{ width: `${Math.round((item.count / maxCategory) * 100)}%` }} /></i>
                <strong>{item.count}</strong>
              </div>
            ))}
          </div>
        </section>

        <section className="ops-block">
          <h3><AlertTriangle size={15} />{t.gaps}</h3>
          <div className="ops-gaps">
            {data.gaps.noInheritor.length === 0 && <p className="ops-note">{t.empty}</p>}
            {data.gaps.noInheritor.map((item) => (
              <div key={item.slug}><span>{item.name}</span><small>{item.category}</small></div>
            ))}
          </div>
          <p className="ops-note">{t.note}</p>
        </section>
      </div>
    </>
  )
}
