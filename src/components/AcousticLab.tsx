import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { AudioLines, Bell, Info, Pause, Play, Sparkles, Volume2 } from 'lucide-react'
import { api, type AcousticsData, type Bell as BellData } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'ACOUSTIC LAB · ONE BELL, TWO TONES',
    title: '一钟双音 · 声学实验室',
    lead: '曾侯乙编钟每件钟都能敲出两个音：敲鼓部正中是「正鼓音」，敲两侧是「侧鼓音」，两音相隔三度。戴上耳机，听两千四百年前的声音。',
    center: '正鼓音',
    side: '侧鼓音',
    interval: '音程',
    strikeCenter: '敲正鼓',
    strikeSide: '敲侧鼓',
    both: '双音对比',
    scale: '听一段音阶',
    stop: '停止',
    ring: '十二律',
    bellList: '编钟（示例 8 件）',
    loading: '正在读取声学数据',
    error: '声学数据加载失败，请确认后端已启动',
    source: '数据说明',
    noAudio: '当前浏览器不支持 Web Audio，无法播放声音',
    playing: '正在播放',
    octave: '八度',
    cents: '音分',
  },
  en: {
    eyebrow: 'ACOUSTIC LAB · ONE BELL, TWO TONES',
    title: 'One Bell, Two Tones',
    lead: 'Each Zenghouyi bell sounds two pitches: strike the centre for the main tone, the sides for the secondary tone, a third apart.',
    center: 'Main tone',
    side: 'Side tone',
    interval: 'Interval',
    strikeCenter: 'Strike centre',
    strikeSide: 'Strike side',
    both: 'Both tones',
    scale: 'Play a scale',
    stop: 'Stop',
    ring: 'Twelve lü',
    bellList: 'Bells (8 samples)',
    loading: 'Loading acoustic data',
    error: 'Failed to load acoustic data',
    source: 'Data note',
    noAudio: 'Web Audio is not supported in this browser',
    playing: 'Playing',
    octave: 'octave',
    cents: 'cents',
  },
} as const

// 音名与十二律的对应（黄钟≈C）
const PITCH_CLASS: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }

function pitchClassOf(note: string): number {
  const letter = note.charAt(0).toUpperCase()
  const base = PITCH_CLASS[letter] ?? 0
  const sharp = note.includes('#') ? 1 : 0
  return (base + sharp) % 12
}

/** 用加性合成模拟青铜钟的音色：非谐分音 + 指数衰减。 */
function strike(ctx: AudioContext, hz: number, gain = 0.35, when = 0) {
  const t0 = ctx.currentTime + when
  const partials: [number, number][] = [
    [1, 1], [2.0, 0.45], [2.76, 0.3], [5.4, 0.15], [8.93, 0.08],
  ]
  const master = ctx.createGain()
  master.gain.setValueAtTime(0.0001, t0)
  master.gain.linearRampToValueAtTime(gain, t0 + 0.006)
  master.gain.exponentialRampToValueAtTime(0.0001, t0 + 4)
  master.connect(ctx.destination)

  partials.forEach(([ratio, amp]) => {
    const osc = ctx.createOscillator()
    osc.type = 'sine'
    osc.frequency.setValueAtTime(hz * ratio, t0)
    const env = ctx.createGain()
    env.gain.setValueAtTime(0.0001, t0)
    env.gain.linearRampToValueAtTime(amp, t0 + 0.004)
    env.gain.exponentialRampToValueAtTime(0.0001, t0 + 3.2 / Math.sqrt(ratio))
    osc.connect(env)
    env.connect(master)
    osc.start(t0)
    osc.stop(t0 + 4.2)
  })
}

export default function AcousticLab({ language, onToast }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [data, setData] = useState<AcousticsData | null>(null)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(0)
  const [activeZone, setActiveZone] = useState<'center' | 'side' | null>(null)
  const [playing, setPlaying] = useState(false)
  const ctxRef = useRef<AudioContext | null>(null)
  const timersRef = useRef<number[]>([])

  useEffect(() => {
    let cancelled = false
    api.acousticsBells()
      .then((result) => { if (!cancelled) setData(result) })
      .catch(() => { if (!cancelled) setError(t.error) })
    return () => { cancelled = true }
  }, [t.error])

  useEffect(() => () => {
    timersRef.current.forEach((id) => window.clearTimeout(id))
    ctxRef.current?.close().catch(() => {})
  }, [])

  const bell: BellData | null = data?.bells[selected] ?? null

  const ensureCtx = useCallback((): AudioContext | null => {
    if (typeof window === 'undefined') return null
    const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!Ctor) {
      onToast(t.noAudio)
      return null
    }
    if (!ctxRef.current) ctxRef.current = new Ctor()
    if (ctxRef.current.state === 'suspended') void ctxRef.current.resume()
    return ctxRef.current
  }, [onToast, t.noAudio])

  const ring = useCallback((zone: 'center' | 'side') => {
    setActiveZone(zone)
    const id = window.setTimeout(() => setActiveZone(null), 900)
    timersRef.current.push(id)
  }, [])

  const playCenter = useCallback(() => {
    if (!bell) return
    const ctx = ensureCtx()
    if (!ctx) return
    strike(ctx, bell.center.hz)
    ring('center')
  }, [bell, ensureCtx, ring])

  const playSide = useCallback(() => {
    if (!bell) return
    const ctx = ensureCtx()
    if (!ctx) return
    strike(ctx, bell.side.hz)
    ring('side')
  }, [bell, ensureCtx, ring])

  const playBoth = useCallback(() => {
    if (!bell) return
    const ctx = ensureCtx()
    if (!ctx) return
    strike(ctx, bell.center.hz, 0.32, 0)
    strike(ctx, bell.side.hz, 0.28, 0.45)
    ring('center')
    const id = window.setTimeout(() => ring('side'), 450)
    timersRef.current.push(id)
  }, [bell, ensureCtx, ring])

  const playScale = useCallback(() => {
    if (!data) return
    const ctx = ensureCtx()
    if (!ctx) return
    setPlaying(true)
    const notes = data.bells.map((item) => item.center.hz).sort((a, b) => a - b)
    notes.forEach((hz, index) => strike(ctx, hz, 0.22, index * 0.55))
    const id = window.setTimeout(() => setPlaying(false), notes.length * 550 + 600)
    timersRef.current.push(id)
  }, [data, ensureCtx])

  const stopAll = useCallback(() => {
    timersRef.current.forEach((id) => window.clearTimeout(id))
    timersRef.current = []
    setPlaying(false)
    setActiveZone(null)
    ctxRef.current?.close().catch(() => {})
    ctxRef.current = null
  }, [])

  const luIndex = useMemo(() => (bell ? pitchClassOf(bell.center.note) : 0), [bell])

  if (error) return <div className="acoustic-error">{error}</div>
  if (!data || !bell) return <div className="acoustic-loading">{t.loading}…</div>

  return (
    <section className="acoustic-lab">
      <header className="acoustic-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="acoustic-lead">{t.lead}</p>
        </div>
        <div className="acoustic-facts">
          <span><Bell size={14} />{data.instrument.totalBells} 件</span>
          <span>{data.instrument.range.low} – {data.instrument.range.high}</span>
          <span>{data.instrument.inscriptionChars} 字铭文</span>
        </div>
      </header>

      <div className="acoustic-body">
        <aside className="acoustic-bells">
          <h3>{t.bellList}</h3>
          {data.bells.map((item, index) => (
            <button
              key={item.id}
              className={`acoustic-bell-item ${index === selected ? 'active' : ''}`}
              onClick={() => setSelected(index)}
            >
              <strong>{item.name}</strong>
              <small>{item.layer} · {item.group}</small>
              <em>{item.center.note} / {item.side.note}</em>
            </button>
          ))}
        </aside>

        <div className="acoustic-stage">
          <svg viewBox="0 0 240 240" className={`acoustic-bell-svg ${activeZone ?? ''}`} role="img" aria-label={bell.name}>
            <defs>
              <radialGradient id="bellBody" cx="45%" cy="35%" r="70%">
                <stop offset="0%" stopColor="var(--md-sys-color-primary)" stopOpacity="0.85" />
                <stop offset="65%" stopColor="var(--md-sys-color-primary-container)" stopOpacity="0.9" />
                <stop offset="100%" stopColor="var(--md-sys-color-surface-container-highest)" stopOpacity="1" />
              </radialGradient>
            </defs>
            {/* 钟体 */}
            <path
              d="M120 26c-14 0-24 10-24 24v10c0 10-4 18-10 26-7 10-12 22-12 38v26c0 6 5 10 11 10h70c6 0 11-4 11-10v-26c0-16-5-28-12-38-6-8-10-16-10-26V50c0-14-10-24-24-24z"
              fill="url(#bellBody)"
              stroke="var(--md-sys-color-outline)"
              strokeWidth="1.5"
            />
            {/* 枚（乳钉） */}
            {[0, 1, 2].map((row) => [0, 1, 2].map((col) => (
              <circle key={`${row}-${col}`} cx={104 + col * 16} cy={92 + row * 18} r="2.6" fill="var(--md-sys-color-tertiary)" opacity="0.75" />
            )))}
            {/* 敲击点 */}
            <circle cx="120" cy="150" r="13" className={`strike-zone center ${activeZone === 'center' ? 'hit' : ''}`} />
            <circle cx="96" cy="150" r="9" className={`strike-zone side ${activeZone === 'side' ? 'hit' : ''}`} />
            <circle cx="144" cy="150" r="9" className={`strike-zone side ${activeZone === 'side' ? 'hit' : ''}`} />
            <text x="120" y="154" textAnchor="middle" className="strike-label">正</text>
            <text x="96" y="153" textAnchor="middle" className="strike-label small">侧</text>
            <text x="144" y="153" textAnchor="middle" className="strike-label small">侧</text>
            {activeZone && <circle cx="120" cy="150" r="30" className="ripple" />}
          </svg>

          <div className="acoustic-controls">
            <button className="acoustic-btn primary" onClick={playCenter}>
              <Volume2 size={16} />{t.strikeCenter}
            </button>
            <button className="acoustic-btn" onClick={playSide}>
              <Volume2 size={16} />{t.strikeSide}
            </button>
            <button className="acoustic-btn" onClick={playBoth}>
              <Sparkles size={16} />{t.both}
            </button>
            <button className="acoustic-btn" onClick={playing ? stopAll : playScale}>
              {playing ? <><Pause size={16} />{t.stop}</> : <><Play size={16} />{t.scale}</>}
            </button>
          </div>
        </div>

        <aside className="acoustic-readout">
          <div className={`tone-card ${activeZone === 'center' ? 'hit' : ''}`}>
            <span>{t.center}</span>
            <strong>{bell.center.note}</strong>
            <small>{bell.center.hz} Hz</small>
          </div>
          <div className={`tone-card ${activeZone === 'side' ? 'hit' : ''}`}>
            <span>{t.side}</span>
            <strong>{bell.side.note}</strong>
            <small>{bell.side.hz} Hz</small>
          </div>
          <div className="tone-interval">
            <AudioLines size={15} />
            <span>{t.interval}</span>
            <strong>{bell.interval}</strong>
            <small>{bell.intervalCents} {t.cents}</small>
          </div>

          <div className="lu-ring">
            <h4>{t.ring}</h4>
            <div className="lu-ring-grid">
              {data.twelveLu.map((lu, index) => (
                <span key={lu} className={index === luIndex ? 'active' : ''}>{lu}</span>
              ))}
            </div>
          </div>
        </aside>
      </div>

      <footer className="acoustic-foot">
        <Info size={13} />
        <p>{data.note}</p>
        {data.sources.map((source) => (
          <a key={source.url} href={source.url} target="_blank" rel="noreferrer">{source.name}</a>
        ))}
      </footer>
    </section>
  )
}
