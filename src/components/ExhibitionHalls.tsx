import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  ArrowRight, Boxes, Check, ChevronRight, CircleDollarSign, CloudDownload, Cpu,
  Layers, Link2, MapPin, MonitorPlay, Navigation, Radio, Route, Sparkles, Gauge, X,
} from 'lucide-react'
import {
  api,
  type CoordinatePoint, type HallDetail, type HallSummary,
  type QualityTier, type SessionConfig, type SpiritRouteStep,
} from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'UE HALLS · STREAMED LEVELS',
    title: '数字展厅',
    lead: '按需下载、画质分级、模块化子关卡。点开一个展厅才拉取它的资源包，不预装全部场景。',
    device: '设备评分',
    tier: '画质档位',
    auto: '自动',
    halls: '展厅清单',
    notDownloaded: '未下载',
    downloaded: '已下载',
    download: '下载资源包',
    downloading: '下载中',
    enter: '进入展厅',
    leave: '离开',
    size: '体积',
    version: '版本',
    level: '子关卡',
    persistent: '持久主大堂',
    streaming: 'Level Streaming',
    quality: '画质',
    features: '渲染特性',
    tour: '游览模式',
    free: '自由漫游',
    spirit: '小精灵导览',
    autoTour: '自动精讲',
    scholar: '学者研读',
    stage: 'UE 渲染视口',
    stageHint: '点击展品锚点，UE 会把 anchorId 回传 APP',
    anchors: '展品锚点',
    narration: 'APP 端讲解',
    appCopy: '文案与资料保存在 APP 端，UE 不硬编码',
    coords: '坐标体系',
    virtual: '虚拟坐标',
    physical: '现实坐标',
    navVirtual: '虚拟精灵 · UE NavMesh',
    navPhysical: '实体精灵 · 自带感应避障',
    openArchive: '打开学术资料',
    noDetail: '该展品暂无关联资料',
    downloadingToast: '正在下载',
    doneToast: '资源包已下载',
    downloadFailed: '获取签名下载链接失败',
    signed: '签名链接',
    bridgeOn: '桥会话已建立',
    bridgeOff: '桥会话已关闭',
    error: '加载失败，请确认后端已启动',
  },
  en: {
    eyebrow: 'UE HALLS · STREAMED LEVELS',
    title: 'Digital Halls',
    lead: 'Download on demand, quality tiers and modular sublevels. A hall is only fetched when you open it.',
    device: 'Device score',
    tier: 'Quality',
    auto: 'Auto',
    halls: 'Hall catalogue',
    notDownloaded: 'Not downloaded',
    downloaded: 'Downloaded',
    download: 'Download package',
    downloading: 'Downloading',
    enter: 'Enter hall',
    leave: 'Leave',
    size: 'Size',
    version: 'Version',
    level: 'Sublevel',
    persistent: 'Persistent lobby',
    streaming: 'Level Streaming',
    quality: 'Quality',
    features: 'Features',
    tour: 'Tour mode',
    free: 'Free roam',
    spirit: 'Spirit guide',
    autoTour: 'Auto narration',
    scholar: 'Scholar study',
    stage: 'UE render viewport',
    stageHint: 'Click an exhibit anchor; UE sends the anchorId back to the app',
    anchors: 'Anchors',
    narration: 'App-side narration',
    appCopy: 'Copy and materials live in the app; UE holds no hardcoded text',
    coords: 'Coordinates',
    virtual: 'Virtual',
    physical: 'Physical',
    navVirtual: 'Virtual spirit · UE NavMesh',
    navPhysical: 'Physical spirit · onboard sensors',
    openArchive: 'Open archive',
    noDetail: 'No linked archive for this exhibit',
    downloadingToast: 'Downloading',
    doneToast: 'Package downloaded',
    downloadFailed: 'Could not get a signed download link',
    signed: 'Signed link',
    bridgeOn: 'Bridge session ready',
    bridgeOff: 'Bridge session closed',
    error: 'Failed to load. Check the backend is running.',
  },
} as const

const MODE_IDS = ['free', 'spirit', 'auto', 'scholar'] as const
type TourMode = (typeof MODE_IDS)[number]

const STORAGE_KEY = 'jingchu-hall-packages'

function loadDownloaded(): Record<string, string> {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as Record<string, string>) : {}
  } catch {
    return {}
  }
}

function saveDownloaded(state: Record<string, string>) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
  } catch {
    /* localStorage 不可用时保持内存态 */
  }
}

/** 设备性能评分：核心数与内存的粗估，用于默认画质档位（问题 3）。 */
function detectDeviceScore(): number {
  const cores = navigator.hardwareConcurrency || 4
  const memory = (navigator as { deviceMemory?: number }).deviceMemory || 4
  return Math.max(0, Math.min(100, Math.round(cores * 6 + memory * 7)))
}

function tierForScore(score: number, tiers: QualityTier[]): QualityTier['id'] {
  const sorted = [...tiers].sort((a, b) => b.recommendedDeviceScore - a.recommendedDeviceScore)
  const hit = sorted.find((tier) => score >= tier.recommendedDeviceScore)
  return hit?.id ?? 'low'
}

function formatSize(mb: number): string {
  return mb >= 1024 ? `${(mb / 1024).toFixed(2)} GB` : `${mb} MB`
}

export default function ExhibitionHalls({ language, onToast }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  const [halls, setHalls] = useState<HallSummary[]>([])
  const [tiers, setTiers] = useState<QualityTier[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedSlug, setSelectedSlug] = useState<string>('')
  const [detail, setDetail] = useState<HallDetail | null>(null)

  const deviceScore = useMemo(detectDeviceScore, [])
  const [quality, setQuality] = useState<QualityTier['id']>('low')
  const [qualityPinned, setQualityPinned] = useState(false)

  const [downloaded, setDownloaded] = useState<Record<string, string>>({})
  const [signedLink, setSignedLink] = useState<{ expiresAt: number; signature: string } | null>(null)
  const [progress, setProgress] = useState<Record<string, number>>({})
  const timersRef = useRef<Record<string, number>>({})

  const [session, setSession] = useState<SessionConfig | null>(null)
  const [focusedAnchor, setFocusedAnchor] = useState<string>('')
  const [focusedExhibit, setFocusedExhibit] = useState<{ name: string; slug: string; heritageSlug: string | null; detailRoute: string | null } | null>(null)
  const [eventLog, setEventLog] = useState<string[]>([])
  const [mode, setMode] = useState<TourMode>('free')
  const [route, setRoute] = useState<SpiritRouteStep[]>([])
  const [coords, setCoords] = useState<CoordinatePoint[]>([])
  const [showCoords, setShowCoords] = useState(false)

  // 首次加载：展厅清单与画质档位
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    Promise.all([api.halls(), api.qualityTiers()])
      .then(([hallResult, tierResult]) => {
        if (cancelled) return
        setHalls(hallResult.items)
        setTiers(tierResult.tiers)
        const autoTier = tierForScore(detectDeviceScore(), tierResult.tiers)
        setQuality(autoTier)
      })
      .catch(() => { if (!cancelled) setError(t.error) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [t.error])

  useEffect(() => {
    setDownloaded(loadDownloaded())
  }, [])

  // 切换展厅时加载详情、坐标与路线
  useEffect(() => {
    if (!selectedSlug) {
      setDetail(null)
      setSession(null)
      return
    }
    let cancelled = false
    setDetail(null)
    setSession(null)
    setSignedLink(null)
    setFocusedAnchor('')
    setFocusedExhibit(null)
    Promise.all([
      api.hallDetail(selectedSlug),
      api.hallCoordinates(selectedSlug),
    ])
      .then(([hallDetail, coordinate]) => {
        if (cancelled) return
        setDetail(hallDetail)
        setCoords(coordinate.points)
      })
      .catch(() => { if (!cancelled) setError(t.error) })
    return () => { cancelled = true }
  }, [selectedSlug, t.error])

  // 游览模式变化时同步路线（问题 6/8）
  useEffect(() => {
    if (!selectedSlug) return
    let cancelled = false
    api.spiritRoute(selectedSlug, mode === 'free' ? 'spirit' : mode)
      .then((result) => { if (!cancelled) setRoute(result.steps) })
      .catch(() => { if (!cancelled) setRoute([]) })
    return () => { cancelled = true }
  }, [selectedSlug, mode])

  useEffect(() => () => {
    Object.values(timersRef.current).forEach((timer) => window.clearInterval(timer))
    timersRef.current = {}
  }, [])

  const currentPackage = detail?.packages.find((pkg) => pkg.quality === quality) ?? null
  const downloadKey = detail && currentPackage ? `${detail.slug}:${currentPackage.quality}:${currentPackage.version}` : ''
  const isDownloaded = Boolean(downloadKey && downloaded[downloadKey])
  const downloading = downloadKey ? progress[downloadKey] : undefined

  const startDownload = useCallback(async () => {
    if (!detail || !currentPackage || !downloadKey) return
    if (downloaded[downloadKey] || progress[downloadKey] !== undefined) return

    // 最佳实践：先向服务端申请短时效签名链接，再交给平台下载器
    let signed: Awaited<ReturnType<typeof api.hallPackageDownload>>
    try {
      signed = await api.hallPackageDownload(detail.slug, currentPackage.quality)
    } catch {
      onToast(t.downloadFailed)
      return
    }
    setSignedLink({ expiresAt: signed.expiresAt, signature: signed.signature })

    const total = signed.sizeMb
    const steps = 40
    let step = 0
    setProgress((prev) => ({ ...prev, [downloadKey]: 0 }))
    const timer = window.setInterval(() => {
      step += 1
      const ratio = Math.min(1, step / steps)
      setProgress((prev) => ({ ...prev, [downloadKey]: ratio }))
      if (ratio >= 1) {
        window.clearInterval(timer)
        delete timersRef.current[downloadKey]
        setProgress((prev) => {
          const next = { ...prev }
          delete next[downloadKey]
          return next
        })
        setDownloaded((prev) => {
          const next = { ...prev, [downloadKey]: new Date().toISOString() }
          saveDownloaded(next)
          return next
        })
        onToast(`${t.doneToast} · ${formatSize(total)}`)
      }
    }, 60)
    timersRef.current[downloadKey] = timer
  }, [detail, currentPackage, downloadKey, downloaded, progress, onToast, t.doneToast, t.downloadFailed])

  // 进入展厅：建桥会话（问题 2）
  const enterHall = useCallback(async () => {
    if (!detail) return
    try {
      const created = await api.bridgeCreate({
        hallSlug: detail.slug,
        language,
        quality,
        deviceScore,
        mode,
      })
      setSession(created.config)
      setEventLog([])
      onToast(t.bridgeOn)
    } catch {
      onToast(t.error)
    }
  }, [detail, language, quality, deviceScore, mode, onToast, t.bridgeOn, t.error])

  const leaveHall = useCallback(async () => {
    if (!session) return
    try { await api.bridgeDrop(session.sessionId) } catch { /* 会话可能已过期 */ }
    setSession(null)
    setSignedLink(null)
    setFocusedAnchor('')
    setFocusedExhibit(null)
    onToast(t.bridgeOff)
  }, [session, onToast, t.bridgeOff])

  const switchMode = useCallback(async (next: TourMode) => {
    setMode(next)
    if (!session) return
    try { await api.bridgeCommand(session.sessionId, { type: 'set.mode', payload: { mode: next } }) } catch { /* 忽略 */ }
  }, [session])

  const switchQuality = useCallback(async (next: QualityTier['id']) => {
    setQuality(next)
    setQualityPinned(true)
    setSignedLink(null)
    if (!session) return
    try { await api.bridgeCommand(session.sessionId, { type: 'set.quality', payload: { quality: next } }) } catch { /* 忽略 */ }
  }, [session])

  // 点击展品锚点：模拟 UE 上行事件，APP 侧补齐文案（问题 2）
  const clickAnchor = useCallback(async (anchorId: string) => {
    if (!session) return
    setFocusedAnchor(anchorId)
    try {
      const response = await fetch(`/api/bridge/sessions/${session.sessionId}/events`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ type: 'exhibit.clicked', hallSlug: detail?.slug, anchorId, language }),
      })
      const payload = await response.json()
      setFocusedExhibit(payload?.event?.exhibit ?? null)
      setEventLog((prev) => [`exhibit.clicked · ${anchorId}`, ...prev].slice(0, 6))
    } catch {
      setFocusedExhibit(null)
    }
  }, [session, detail, language])

  return (
    <section className="hall-section">
      <header className="hall-hero">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="hall-lead">{t.lead}</p>
        </div>
        <div className="hall-device">
          <div className="hall-device-item"><Cpu size={15} /><span>{t.device}</span><strong>{deviceScore}</strong></div>
          <div className="hall-device-item"><Gauge size={15} /><span>{t.tier}</span><strong>{quality.toUpperCase()}</strong></div>
        </div>
      </header>

      {error && <div className="hall-error">{error}</div>}
      {loading && <div className="hall-loading"><i /><i /><i /><span>{t.halls}…</span></div>}

      <div className="hall-grid">
        {halls.map((hall) => {
          const isActive = hall.slug === selectedSlug
          const downloadedCount = Object.keys(downloaded).filter((key) => key.startsWith(`${hall.slug}:`)).length
          return (
            <button
              key={hall.slug}
              className={`hall-card ${isActive ? 'active' : ''}`}
              onClick={() => setSelectedSlug(hall.slug)}
            >
              <span className="hall-card-top">
                <Boxes size={17} />
                <em>{hall.category ?? '—'}</em>
              </span>
              <strong>{hall.name[language] ?? hall.name.zh ?? hall.slug}</strong>
              <small>{hall.city ?? ''}</small>
              <span className="hall-card-foot">
                <span className="hall-card-level">{hall.levelName.split('/').pop()}</span>
                <span className={`hall-card-state ${downloadedCount ? 'ok' : ''}`}>
                  {downloadedCount ? `${downloadedCount} × ${t.downloaded}` : t.notDownloaded}
                </span>
              </span>
              <ChevronRight size={14} className="hall-card-arrow" />
            </button>
          )
        })}
      </div>

      {detail && createPortal((
        <div className="dialog-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setSelectedSlug('') }}>
        <section className="dialog hall-dialog" role="dialog" aria-modal="true" aria-label={detail.name[language] ?? detail.name.zh}>
          <header className="dialog-bar">
            <button className="dialog-close" onClick={() => setSelectedSlug('')} aria-label={t.leave}><X size={19} /></button>
          </header>
          <div className="dialog-scroll">
          <div className="hall-detail-head">
            <div>
              <h3>{detail.name[language] ?? detail.name.zh}</h3>
              <p>{detail.summary[language] ?? detail.summary.zh}</p>
            </div>
            <div className="hall-detail-meta">
              <span><Layers size={13} />{t.level} <code>{detail.levelName}</code></span>
              <span><CircleDollarSign size={13} />{t.size} {formatSize(detail.totalSizeMb)}</span>
            </div>
          </div>

          <div className="hall-streaming">
            <span><Layers size={14} />{t.persistent}</span>
            <ArrowRight size={12} />
            <span className="hall-streaming-child">{detail.levelName.split('/').pop()}</span>
            <em>{t.streaming}</em>
          </div>

          <div className="hall-quality-row">
            <span className="hall-quality-label">{t.quality}</span>
            {tiers.map((tier) => {
              const pkg = detail.packages.find((item) => item.quality === tier.id)
              return (
                <button
                  key={tier.id}
                  className={`hall-quality-chip ${quality === tier.id ? 'active' : ''} ${pkg ? '' : 'disabled'}`}
                  onClick={() => pkg && switchQuality(tier.id)}
                  disabled={!pkg}
                >
                  <strong>{(tier.label as Record<string, string>)[language] ?? tier.id}</strong>
                  <small>{pkg ? formatSize(pkg.sizeMb) : '—'}</small>
                </button>
              )
            })}
            {!qualityPinned && <span className="hall-auto-tag">{t.auto} · {deviceScore} → {quality}</span>}
          </div>

          {currentPackage && (
            <div className="hall-package">
              <div className="hall-package-info">
                <span className="hall-package-features">
                  {currentPackage.features.map((feature) => <i key={feature}>{feature}</i>)}
                </span>
                <code className="hall-package-hash">{currentPackage.version} · {currentPackage.hash}</code>
              </div>
              {isDownloaded ? (
                <span className="hall-downloaded"><Check size={13} />{t.downloaded} · {formatSize(currentPackage.sizeMb)}</span>
              ) : downloading !== undefined ? (
                <span className="hall-progress">
                  <span className="hall-progress-bar"><b style={{ width: `${Math.round(downloading * 100)}%` }} /></span>
                  <small>{Math.round(downloading * 100)}%</small>
                </span>
              ) : (
                <button className="hall-download-btn" onClick={() => void startDownload()}>
                  <CloudDownload size={14} />{t.download} · {formatSize(currentPackage.sizeMb)}
                </button>
              )}
              {signedLink && (
                <small className="hall-signed-note">
                  {t.signed} · {new Date(signedLink.expiresAt * 1000).toLocaleTimeString()}
                </small>
              )}
            </div>
          )}

          <div className="hall-stage-wrap">
            <div className={`hall-stage ${session ? 'live' : ''}`}>
              <div className="hall-stage-bar">
                <span><MonitorPlay size={14} />{t.stage}{session ? ` · ${session.sessionId}` : ''}</span>
                <em>{session ? session.quality.toUpperCase() : t.stageHint}</em>
              </div>
              <div className="hall-stage-canvas">
                {detail.exhibits.map((exhibit) => (
                  <button
                    key={exhibit.anchorId}
                    className={`hall-anchor ${focusedAnchor === exhibit.anchorId ? 'active' : ''}`}
                    style={{
                      left: `${50 + (exhibit.virtual.x ?? 0) * 6}%`,
                      top: `${50 - (exhibit.virtual.z ?? 0) * 6}%`,
                    }}
                    onClick={() => (session ? void clickAnchor(exhibit.anchorId) : void enterHall())}
                  >
                    <Radio size={13} />
                    <span>{exhibit.name[language] ?? exhibit.name.zh}</span>
                    <em>{exhibit.anchorId}</em>
                  </button>
                ))}
                {!session && (
                  <div className="hall-stage-overlay">
                    <button onClick={() => void enterHall()}><MonitorPlay size={16} />{t.enter}</button>
                    <small>{t.stageHint}</small>
                  </div>
                )}
              </div>
            </div>

            <aside className="hall-side">
              <div className="hall-side-block">
                <h4>{t.tour}</h4>
                <div className="hall-modes">
                  {MODE_IDS.map((id) => (
                    <button
                      key={id}
                      className={mode === id ? 'active' : ''}
                      onClick={() => void switchMode(id)}
                    >
                      {id === 'free' ? t.free : id === 'spirit' ? t.spirit : id === 'auto' ? t.autoTour : t.scholar}
                    </button>
                  ))}
                </div>
              </div>

              <FocusedExhibit exhibit={focusedExhibit} t={t} language={language} />

              <div className="hall-side-block">
                <h4><Link2 size={13} />{t.anchors}</h4>
                <ul className="hall-anchor-list">
                  {coords.map((point) => (
                    <li key={point.anchorId}>
                      <span>{point.name[language] ?? point.name.zh}</span>
                      <code>{point.anchorId}</code>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="hall-side-block">
                <h4><Navigation size={13} />{t.coords}</h4>
                <button className="hall-ghost" onClick={() => setShowCoords((value) => !value)}>
                  {showCoords ? <X size={12} /> : <MapPin size={12} />}
                  {showCoords ? t.virtual : t.coords}
                </button>
                {showCoords && (
                  <div className="hall-coord-table">
                    {coords.map((point) => (
                      <div key={point.anchorId}>
                        <strong>{point.anchorId}</strong>
                        <span>{t.virtual} ({point.virtual.x ?? 0}, {point.virtual.z ?? 0})</span>
                        <span>{t.physical} {point.physical.zone ?? '—'}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {route.length > 0 && (
                <div className="hall-side-block">
                  <h4><Route size={13} />{mode === 'free' ? t.spirit : t.tour}</h4>
                  <ol className="hall-route">
                    {route.map((step) => (
                      <li key={step.anchorId}>
                        <strong>{step.name[language] ?? step.name.zh}</strong>
                        <small>{t.navVirtual}</small>
                        <small>{t.navPhysical}</small>
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {eventLog.length > 0 && (
                <div className="hall-side-block">
                  <h4><Radio size={13} />UE → APP</h4>
                  <ul className="hall-event-log">
                    {eventLog.map((line, index) => <li key={`${line}-${index}`}>{line}</li>)}
                  </ul>
                </div>
              )}

              {session && (
                <button className="hall-leave" onClick={() => void leaveHall()}><X size={13} />{t.leave}</button>
              )}
            </aside>
          </div>
          </div>
        </section>
        </div>
      ), document.body)}
    </section>
  )
}

/** 聚焦展品的 APP 侧文案（问题 2：文案在 APP，不在 UE）。 */
function FocusedExhibit({
  exhibit, t, language,
}: {
  exhibit: { name: string; slug: string; heritageSlug: string | null; detailRoute: string | null } | null
  t: typeof UI.zh | typeof UI.en
  language: Language
}) {
  if (!exhibit) return null
  return (
    <div className="hall-side-block hall-focus">
      <h4><Sparkles size={13} />{t.narration}</h4>
      <strong>{exhibit.name}</strong>
      <small>{t.appCopy}</small>
      {exhibit.detailRoute ? (
        <a href={exhibit.detailRoute} target="_blank" rel="noreferrer">
          <ArrowRight size={12} />{t.openArchive}
        </a>
      ) : (
        <small>{t.noDetail}</small>
      )}
      <em>{language.toUpperCase()}</em>
    </div>
  )
}
