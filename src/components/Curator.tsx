import { useEffect, useMemo, useState } from 'react'
import {
  ArrowRight, CalendarClock, Check, Clock, Copy, Download, MapPin, Route, Sparkles, Wand2,
} from 'lucide-react'
import { api, type CuratorPlan, type GraphData, type SiteListResult } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'AI CURATOR · PLAN YOUR VISIT',
    title: 'AI 策展人',
    lead: '告诉我有多少时间、想看什么，我给你排一条能直接照着走的路线：先看哪件、停多久、讲什么。',
    minutes: '参观时长',
    interests: '兴趣门类',
    city: '城市',
    anyCity: '不限',
    generate: '生成路线',
    regenerate: '重新生成',
    summary: '路线概览',
    stops: '行程',
    total: '总计',
    minutesUnit: '分钟',
    empty: '还没有路线，点「生成路线」开始。',
    loading: '正在排路线',
    error: '生成失败，请确认后端已启动',
    copy: '复制行程',
    copied: '已复制',
    export: '导出 JSON',
    narration: '讲解',
    map: '在地图中打开',
    exhibit: '展品',
    site: '文化坐标',
    note: '说明',
    dwell: '停留',
  },
  en: {
    eyebrow: 'AI CURATOR · PLAN YOUR VISIT',
    title: 'AI Curator',
    lead: 'Tell me your time budget and interests; I will order a route you can actually follow.',
    minutes: 'Time budget',
    interests: 'Interests',
    city: 'City',
    anyCity: 'Any',
    generate: 'Plan route',
    regenerate: 'Re-plan',
    summary: 'Overview',
    stops: 'Itinerary',
    total: 'Total',
    minutesUnit: 'min',
    empty: 'No route yet — tap “Plan route”.',
    loading: 'Planning',
    error: 'Planning failed. Check the backend.',
    copy: 'Copy itinerary',
    copied: 'Copied',
    export: 'Export JSON',
    narration: 'Narration',
    map: 'Open in map',
    exhibit: 'Exhibit',
    site: 'Site',
    note: 'Note',
    dwell: 'Dwell',
  },
} as const

const BUDGETS = [60, 120, 240]

export default function Curator({ language, onToast }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [minutes, setMinutes] = useState(120)
  const [interests, setInterests] = useState<string[]>([])
  const [city, setCity] = useState('')
  const [plan, setPlan] = useState<CuratorPlan | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [categories, setCategories] = useState<string[]>([])
  const [cities, setCities] = useState<string[]>([])

  useEffect(() => {
    let cancelled = false
    Promise.all([api.graph({ limit: 60 }), api.sites()])
      .then(([graph, sites]: [GraphData, SiteListResult]) => {
        if (cancelled) return
        setCategories(graph.nodes.filter((node) => node.type === 'category').map((node) => node.label))
        const unique = [...new Set(sites.items.map((site) => site.city).filter(Boolean))]
        setCities(unique as string[])
      })
      .catch(() => { /* 选项加载失败不阻塞主流程 */ })
    return () => { cancelled = true }
  }, [])

  const toggleInterest = (name: string) => {
    setInterests((current) => (current.includes(name) ? current.filter((item) => item !== name) : [...current, name]))
  }

  const generate = async () => {
    setLoading(true)
    setError('')
    try {
      const result = await api.curatorPlan({
        minutes,
        interests,
        city,
        language,
        includeSites: true,
      })
      setPlan(result)
      onToast(`${t.summary}：${result.stops.length} 站 · ${result.totalMinutes} ${t.minutesUnit}`)
    } catch {
      setError(t.error)
    } finally {
      setLoading(false)
    }
  }

  const itineraryText = useMemo(() => {
    if (!plan) return ''
    const lines = [`${plan.summary}`]
    plan.stops.forEach((stop) => {
      lines.push(`${stop.order}. ${stop.title}（${stop.minutes} ${t.minutesUnit}）${stop.narration ? ' — ' + stop.narration : ''}`)
    })
    return lines.join('\n')
  }, [plan, t.minutesUnit])

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(itineraryText)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      onToast(t.error)
    }
  }

  const exportJson = () => {
    if (!plan) return
    const blob = new Blob([JSON.stringify(plan, null, 2)], { type: 'application/json;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `jingchu-itinerary-${plan.minutes}min.json`
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <section className="curator">
      <header className="curator-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="curator-lead">{t.lead}</p>
        </div>
      </header>

      <div className="curator-controls">
        <div className="curator-field">
          <label><Clock size={14} />{t.minutes}</label>
          <div className="curator-budgets">
            {BUDGETS.map((value) => (
              <button key={value} className={minutes === value ? 'active' : ''} onClick={() => setMinutes(value)}>
                {value} {t.minutesUnit}
              </button>
            ))}
          </div>
        </div>

        <div className="curator-field">
          <label><MapPin size={14} />{t.city}</label>
          <select value={city} onChange={(event) => setCity(event.target.value)}>
            <option value="">{t.anyCity}</option>
            {cities.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
        </div>

        <div className="curator-field wide">
          <label><Sparkles size={14} />{t.interests}</label>
          <div className="curator-chips">
            {categories.map((name) => (
              <button key={name} className={interests.includes(name) ? 'active' : ''} onClick={() => toggleInterest(name)}>
                {name}
              </button>
            ))}
          </div>
        </div>

        <button className="curator-generate" onClick={() => void generate()} disabled={loading}>
          {loading ? <><CalendarClock size={16} />{t.loading}…</> : <><Wand2 size={16} />{plan ? t.regenerate : t.generate}</>}
        </button>
      </div>

      {error && <div className="curator-error">{error}</div>}

      {!plan && !loading && <p className="curator-empty">{t.empty}</p>}

      {plan && (
        <div className="curator-result">
          <div className="curator-summary">
            <div>
              <span>{t.summary}</span>
              <strong>{plan.summary}</strong>
            </div>
            <div className="curator-actions">
              <button onClick={() => void copy()}>{copied ? <Check size={14} /> : <Copy size={14} />}{copied ? t.copied : t.copy}</button>
              <button onClick={exportJson}><Download size={14} />{t.export}</button>
            </div>
          </div>

          <ol className="curator-timeline">
            {plan.stops.map((stop) => (
              <li key={`${stop.kind}-${stop.order}`} className={stop.kind}>
                <span className="curator-order">{String(stop.order).padStart(2, '0')}</span>
                <div className="curator-stop">
                  <div className="curator-stop-head">
                    <strong>{stop.title}</strong>
                    <em>{stop.kind === 'site' ? t.site : t.exhibit}</em>
                    <small><Clock size={11} />{stop.minutes} {t.minutesUnit}</small>
                  </div>
                  {stop.hallName && <p className="curator-hall">{stop.hallName}{stop.category ? ` · ${stop.category}` : ''}</p>}
                  {stop.narration && <p className="curator-narration"><Route size={12} />{stop.narration}</p>}
                  {stop.kind === 'site' && stop.lat != null && stop.lng != null && (
                    <a
                      className="curator-map"
                      href={`https://uri.amap.com/marker?position=${stop.lng},${stop.lat}&name=${encodeURIComponent(stop.title)}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <MapPin size={12} />{t.map}<ArrowRight size={12} />
                    </a>
                  )}
                </div>
              </li>
            ))}
          </ol>

          <footer className="curator-foot">
            <span>{t.total}：{plan.totalMinutes} {t.minutesUnit}</span>
            <p>{plan.note}</p>
          </footer>
        </div>
      )}
    </section>
  )
}
