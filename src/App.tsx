import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  ArrowDownToLine, ArrowRight, AudioLines, BarChart3, Bookmark, BookOpen, Box, Boxes,
  ChevronRight, CirclePause, Clapperboard, Download, Expand, FileJson, Moon, Sun,
  GraduationCap, Headphones, Maximize2, Pause, Play, Type,
  Route, RotateCcw, ScanLine, Search, Sparkles, WandSparkles, X, Zap,
} from 'lucide-react'
import Chat from './components/Chat'
import AcousticLab from './components/AcousticLab'
import AskPage from './components/AskPage'
import Catalogue from './components/Catalogue'
import Curator from './components/Curator'
import ExhibitionHalls from './components/ExhibitionHalls'
import LanguageMenu from './components/LanguageMenu'
import Library from './components/Library'
import Museum3D from './components/Museum3D'
import OpsDashboard from './components/OpsDashboard'
import Restore from './components/Restore'
import Spirit from './components/Spirit'
import TravelPouch from './components/TravelPouch'
import { useFavorites } from './hooks/useFavorites'
import { api, type FavoriteEntry, type Stats } from './api'
import {
  artisanImage, artifacts, languageOptions, museumImage, translations,
  type ArtifactId, type Language,
} from './data'

type ModalKind =
  | 'restore' | 'masters' | 'research' | 'archive' | 'postcard'
  | 'library' | 'pouch' | 'ops' | 'acoustics' | 'halls'
  | null
type Experience = 'ai' | 'restore' | 'vr' | 'master'
const TABS = ['explore', 'catalogue', 'ask', 'curate'] as const
type Tab = (typeof TABS)[number]

function readTab(): Tab {
  const raw = window.location.hash.replace('#', '')
  const alias = raw === 'culture-map' ? 'catalogue'
    : raw === 'heritage' || raw === 'inheritors' || raw === 'map' ? 'catalogue'
    : raw === 'halls' ? 'explore'
    : raw
  return (TABS as readonly string[]).includes(alias) ? alias as Tab : 'explore'
}

const masterChapters = [
  { number: '01', duration: '03:24', title: '一层漆，一天光阴', text: '天然大漆需要在阴湿的环境中慢慢干燥。每上一层漆，都要等待、打磨，再开始下一层。一件小小耳杯，往往要经历数十道工序。' },
  { number: '02', duration: '04:12', title: '朱与黑，楚人的色彩密码', text: '朱红来自矿物色料，黑色来自大漆氧化与调色。两种颜色相互映衬，配上流动的云气纹，形成浪漫而神秘的楚式美学。' },
  { number: '03', duration: '05:08', title: '让老手艺抵达年轻人', text: '传承人正在尝试把传统纹样转化为当代设计与数字互动，让年轻人先愿意靠近，再逐步理解每一道工序背后的时间与匠心。' },
]

const greetings = [
  '把荆楚的山水与匠心，寄给世界。',
  '一釉青绿，千年楚风；一眼相见，一心相知。',
  '愿你听见编钟回响，也听见文化传承的声音。',
]

/**
 * 二级视图：取代原来的模态弹窗。
 *
 * 判定标准（Material 的 full-screen dialog）：
 * - 复杂内容（知识库、运营看板、研究档案、明信片工坊、匠人展播、影像复原、行囊、展品档案）
 *   一律进入整块二级视图，带返回按钮，不再用居中小弹窗。
 * - 只有确认类短交互（删除确认、清空确认）仍用弹窗。
 */
function SubView({ children, onClose, className = '' }: { children: ReactNode; onClose: () => void; className?: string }) {
  return (
    <div className="subview-layer" role="dialog" aria-modal="true">
      <section className={`subview ${className}`}>
        <button className="subview-close" onClick={onClose} aria-label="关闭">
          <X size={20} />
        </button>
        {children}
      </section>
    </div>
  )
}

export default function App() {
  const [language, setLanguage] = useState<Language>('zh')
  const [artifactId, setArtifactId] = useState<ArtifactId>('porcelain')
  const [modal, setModal] = useState<ModalKind>(null)
  const [activeExperience, setActiveExperience] = useState<Experience>('vr')
  const [autoRotate, setAutoRotate] = useState(true)
  const [resetToken, setResetToken] = useState(0)
  const [narrating, setNarrating] = useState(false)
  const [toast, setToast] = useState('')
  const [backendOnline, setBackendOnline] = useState(false)
  const [masterChapter, setMasterChapter] = useState(0)
  const [greeting, setGreeting] = useState(greetings[0])
  const [greetingIndex, setGreetingIndex] = useState(0)
  const [postcardTheme, setPostcardTheme] = useState<'jade' | 'gold' | 'lacquer'>('jade')
  const [platformStats, setPlatformStats] = useState<Stats | null>(null)
  const [mapCity] = useState('')
  const [catalogueView] = useState<'heritage' | 'inheritors' | 'map' | 'graph'>('heritage')
  const [activeTab, setActiveTab] = useState<Tab>(() => (typeof window === 'undefined' ? 'explore' : readTab()))
  const [presentation, setPresentation] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false
    const stored = window.localStorage.getItem('jingchu-presentation')
    if (stored !== null) return stored === '1'
    return window.innerWidth >= 1440
  })
  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    if (typeof window === 'undefined') return 'dark'
    const stored = window.localStorage.getItem('jingchu-theme')
    return stored === 'light' ? 'light' : 'dark'
  })
  const favorites = useFavorites()
  const museumRef = useRef<HTMLElement>(null)
  const t = translations[language]

  // 云游页的二级入口：复杂内容一律进二级视图，不在首页堆叠
  const hubTiles = [
    { id: 'acoustics', icon: AudioLines, title: language === 'zh' ? '一钟双音实验室' : 'Bell acoustics', subtitle: language === 'zh' ? '听两千四百年前的双音' : 'Hear the two-tone bell', action: () => setModal('acoustics') },
    { id: 'halls', icon: Boxes, title: language === 'zh' ? 'UE 数字展厅' : 'UE halls', subtitle: language === 'zh' ? '按需下载 · 画质分级' : 'On-demand download', action: () => setModal('halls') },
    { id: 'restore', icon: ScanLine, title: language === 'zh' ? '影像复原' : 'Image restoration', subtitle: language === 'zh' ? '滑块对比复原效果' : 'Before / after compare', action: () => setModal('restore') },
    { id: 'masters', icon: Clapperboard, title: language === 'zh' ? '匠人展播' : 'Craft documentary', subtitle: language === 'zh' ? '从工序进入文化' : 'From craft to culture', action: () => setModal('masters') },
    { id: 'postcard', icon: WandSparkles, title: language === 'zh' ? '明信片工坊' : 'Postcard studio', subtitle: language === 'zh' ? '生成可保存的 SVG' : 'Export an SVG postcard', action: () => setModal('postcard') },
    { id: 'research', icon: GraduationCap, title: language === 'zh' ? '研究档案' : 'Research archive', subtitle: language === 'zh' ? '结构化可导出' : 'Structured, exportable', action: () => setModal('research') },
    { id: 'library', icon: BookOpen, title: language === 'zh' ? '知识库' : 'Knowledge base', subtitle: language === 'zh' ? '145 条官方资料' : '145 official records', action: () => setModal('library') },
    { id: 'ops', icon: BarChart3, title: language === 'zh' ? '运营看板' : 'Operations', subtitle: language === 'zh' ? '来源完整度与缺口' : 'Coverage & gaps', action: () => setModal('ops') },
  ]
  const artifact = artifacts.find((item) => item.id === artifactId) ?? artifacts[0]

  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(''), 2600)
    return () => window.clearTimeout(timer)
  }, [toast])

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setModal(null)
    }
    window.addEventListener('keydown', onKeyDown)
    document.body.style.overflow = modal ? 'hidden' : ''
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = ''
    }
  }, [modal])

  useEffect(() => () => window.speechSynthesis?.cancel(), [])

  useEffect(() => {
    let cancelled = false
    const check = () => {
      api.health()
        .then((result) => {
          if (cancelled) return
          setBackendOnline(result.ok)
          setPlatformStats(result.stats)
        })
        .catch(() => { if (!cancelled) setBackendOnline(false) })
    }
    check()
    const timer = window.setInterval(check, 30000)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [])

  const speakText = (text: string, volume = 0.85, speechLanguage = language) => {
    if (!('speechSynthesis' in window)) {
      setToast(language === 'zh' ? '当前浏览器不支持语音讲解' : 'Speech narration is not supported in this browser.')
      return
    }
    if (narrating) {
      window.speechSynthesis.cancel()
      setNarrating(false)
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    const option = languageOptions.find((item) => item.id === speechLanguage)
    utterance.lang = option?.speech ?? 'zh-CN'
    utterance.rate = 0.9
    utterance.pitch = 1.02
    utterance.volume = volume
    utterance.onend = () => setNarrating(false)
    utterance.onerror = () => setNarrating(false)
    setNarrating(true)
    window.speechSynthesis.speak(utterance)
  }

  const narrateArtifact = (volume?: number) => {
    setActiveExperience('ai')
    speakText(`${artifact.name[language]}。${artifact.description[language]}`, volume)
  }

  // 统一的语言切换入口：切换前先停掉正在进行的语音讲解，避免语言与语音错位
  const changeLanguage = (next: Language) => {
    window.speechSynthesis?.cancel()
    setNarrating(false)
    setLanguage(next)
  }

  const selectArtifact = (id: ArtifactId) => {
    window.speechSynthesis?.cancel()
    setNarrating(false)
    setArtifactId(id)
    setResetToken((value) => value + 1)
  }

  const changeTab = (tab: Tab) => {
    setModal(null)
    setActiveTab(tab)
    window.history.replaceState(null, '', `#${tab}`)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  useEffect(() => {
    window.localStorage.setItem('jingchu-presentation', presentation ? '1' : '0')
  }, [presentation])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem('jingchu-theme', theme)
  }, [theme])

  useEffect(() => {
    const onHashChange = () => setActiveTab(readTab())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const toggleFavorite = (entry: FavoriteEntry) => {
    const saved = favorites.has(entry.kind, entry.id)
    favorites.toggle(entry)
    setToast(saved
      ? (language === 'zh' ? '已从行囊移除' : 'Removed from pouch.')
      : (language === 'zh' ? '已加入行囊' : 'Saved to pouch.'))
  }

  const openExperience = (experience: Experience) => {
    setActiveExperience(experience)
    if (experience === 'ai') narrateArtifact()
    if (experience === 'restore') setModal('restore')
    if (experience === 'master') setModal('masters')
    if (experience === 'vr') {
      setAutoRotate(true)
      museumRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      setToast(language === 'zh' ? '已进入 3D 博物馆，拖动文物即可旋转查看' : '3D Museum ready. Drag the object to rotate.')
    }
  }

  const enterFullscreen = async () => {
    try {
      await museumRef.current?.requestFullscreen()
    } catch {
      setToast(language === 'zh' ? '当前浏览器暂不支持全屏模式' : 'Fullscreen is unavailable in this browser.')
    }
  }

  const downloadResearch = () => {
    const record = {
      archiveId: `JC-${artifact.index}-2026`,
      status: 'Digital craft interpretation / 数字工艺演绎',
      name: artifact.name,
      era: artifact.era,
      material: artifact.material,
      dimensions: artifact.size,
      archive: artifact.collection,
      description: artifact.description,
      culturalMeaning: artifact.meaning,
      exportedAt: new Date().toISOString(),
    }
    const url = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], { type: 'application/json;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `JC-${artifact.index}-research-record.json`
    link.click()
    URL.revokeObjectURL(url)
    setToast(language === 'zh' ? '研究资料卡已导出' : 'Research record exported.')
  }

  const downloadPostcard = () => {
    const palette = postcardTheme === 'jade'
      ? { background: '#082d2a', accent: '#7de4c8', secondary: '#d9be7c' }
      : postcardTheme === 'gold'
        ? { background: '#28261b', accent: '#efce86', secondary: '#80c7af' }
        : { background: '#321713', accent: '#e99a78', secondary: '#e4c583' }
    const escaped = greeting.replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' })[char] ?? char)
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="${palette.background}"/><stop offset="1" stop-color="#061817"/></linearGradient></defs><rect width="1200" height="800" fill="url(#g)"/><rect x="36" y="36" width="1128" height="728" rx="8" fill="none" stroke="${palette.accent}" stroke-opacity=".5"/><path d="M70 650 Q250 450 430 650 T790 650 T1150 650 M60 690 Q250 490 440 690 T820 690 T1160 690" fill="none" stroke="${palette.accent}" stroke-opacity=".16" stroke-width="2"/><circle cx="970" cy="185" r="92" fill="none" stroke="${palette.secondary}" stroke-opacity=".45"/><circle cx="970" cy="185" r="72" fill="none" stroke="${palette.secondary}" stroke-opacity=".25"/><text x="90" y="140" fill="${palette.secondary}" font-family="serif" font-size="26" letter-spacing="8">JINGCHU HERITAGE</text><text x="85" y="275" fill="${palette.accent}" font-family="serif" font-weight="600" font-size="76">荆楚非遗</text><text x="90" y="400" fill="#f2eee2" font-family="serif" font-size="34">${escaped}</text><text x="90" y="465" fill="${palette.accent}" opacity=".7" font-family="sans-serif" font-size="20">以科技为舟 · 以文化为舵</text><text x="90" y="705" fill="${palette.secondary}" font-family="sans-serif" font-size="18">AI CULTURAL JOURNEY · 2026</text></svg>`
    const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `jingchu-postcard-${Date.now()}.svg`
    link.click()
    URL.revokeObjectURL(url)
    setToast(language === 'zh' ? '专属非遗明信片已保存' : 'Your heritage postcard has been saved.')
  }

  const features = [
    { id: 'ai' as Experience, title: t.featureAI, subtitle: t.featureAISub, icon: AudioLines, className: 'feature-ai' },
    { id: 'restore' as Experience, title: t.featureRestore, subtitle: t.featureRestoreSub, icon: ScanLine, className: 'feature-restore' },
    { id: 'vr' as Experience, title: t.featureVR, subtitle: t.featureVRSub, icon: Boxes, className: 'feature-vr' },
    { id: 'master' as Experience, title: t.featureMaster, subtitle: t.featureMasterSub, icon: Clapperboard, className: 'feature-master' },
  ]

  return (
    <div className={`app-shell ${presentation ? 'presentation' : ''}`}>
      <div className="ambient ambient-one" /><div className="ambient ambient-two" />
      <div className="cloud-pattern cloud-left" /><div className="cloud-pattern cloud-right" />
      <header className="site-header">
        <a className="brand" href="#top" aria-label="荆楚非遗首页">
          <span className="brand-seal">楚<i /></span>
          <span><strong>荆楚非遗</strong><small>JINGCHU HERITAGE</small></span>
        </a>

        <div className="header-actions">
          <span className={`connection ${backendOnline ? '' : 'offline'}`}><i />{backendOnline ? t.online : (language === 'zh' ? '后端离线' : 'OFFLINE')}</span>
          <button className="icon-button search-button" onClick={() => changeTab('catalogue')} aria-label={language === 'zh' ? '搜索非遗名录' : 'Search catalogue'}><Search size={18} /></button>
          <button className="icon-button knowledge-button" onClick={() => setModal('library')} aria-label={language === 'zh' ? '知识库' : 'Knowledge base'} title={language === 'zh' ? '知识库' : 'Knowledge base'}><BookOpen size={17} /></button>
          <button className="icon-button pouch-button" onClick={() => setModal('pouch')} aria-label={language === 'zh' ? '我的行囊' : 'My pouch'}>
            <Bookmark size={17} />
            {favorites.count > 0 && <b>{favorites.count}</b>}
          </button>
          <button className={`presentation-toggle ${presentation ? 'active' : ''}`} onClick={() => setPresentation((value) => !value)} aria-pressed={presentation} title={language === 'zh' ? '大屏演示字号' : 'Large-screen presentation text'}>
            <Type size={15} /><span>{language === 'zh' ? '演示' : 'PRESENT'}</span>
          </button>
          <button
            type="button"
            className="theme-toggle"
            onClick={() => setTheme((value) => (value === 'dark' ? 'light' : 'dark'))}
            aria-label={theme === 'dark' ? '切换到浅色主题' : '切换到深色主题'}
            title={theme === 'dark' ? '浅色主题' : '深色主题'}
          >
            {theme === 'dark' ? <Sun size={19} /> : <Moon size={19} />}
          </button>
          <LanguageMenu language={language} onChange={changeLanguage} />
        </div>
      </header>

      <main id="top">
        {activeTab === 'explore' && (
        <section className="hub-head">
          <div className="hub-title">
            <h1>{t.heroTitle}<em>{language === 'zh' ? 'AI 文化旅游平台' : 'AI Cultural Tourism Platform'}</em></h1>
            <p className="hub-tagline">{t.heroTagline}</p>
          </div>
          <div className="hub-metrics">
            <div><strong>03</strong><span>{language === 'zh' ? '数字展品' : 'Objects'}</span></div>
            <div><strong>{platformStats?.heritage ?? 145}</strong><span>{language === 'zh' ? '非遗名录' : 'Records'}</span></div>
            <div><strong>{platformStats?.inheritors ?? 141}</strong><span>{language === 'zh' ? '传承人' : 'Inheritors'}</span></div>
            <div><strong>{platformStats?.sites ?? 12}</strong><span>{language === 'zh' ? '文化坐标' : 'Sites'}</span></div>
          </div>
        </section>
        )}

        <div className="discovery-tabs" role="tablist" aria-label="内容分区">
          <button role="tab" aria-selected={activeTab === 'explore'} className={activeTab === 'explore' ? 'active' : ''} onClick={() => changeTab('explore')}>
            <Boxes size={17} /><span>{language === 'zh' ? '云游' : 'EXPLORE'}</span><b>3D</b>
          </button>
          <button role="tab" aria-selected={activeTab === 'catalogue'} className={activeTab === 'catalogue' ? 'active' : ''} onClick={() => changeTab('catalogue')}>
            <BookOpen size={17} /><span>{language === 'zh' ? '图鉴' : 'CATALOGUE'}</span><b>{platformStats?.heritage ?? 145}</b>
          </button>
          <button role="tab" aria-selected={activeTab === 'ask'} className={activeTab === 'ask' ? 'active' : ''} onClick={() => changeTab('ask')}>
            <Sparkles size={17} /><span>{language === 'zh' ? '问答' : 'ASK'}</span><b>AI</b>
          </button>
          <button role="tab" aria-selected={activeTab === 'curate'} className={activeTab === 'curate' ? 'active' : ''} onClick={() => changeTab('curate')}>
            <Route size={17} /><span>{language === 'zh' ? '策展' : 'CURATE'}</span><b>NEW</b>
          </button>
        </div>

        {activeTab === 'explore' && (
        <section className="explore-tab">
        <section className="experience-dashboard">
          <Chat language={language} />

          <section className="experience-panel tech-panel">
            <div className="panel-heading"><span className="diamond-icon" /><div><h2>{t.choose}</h2><p>{t.chooseHint}</p></div><Zap size={15} /></div>
            <div className="feature-grid">
              {features.map((feature, index) => {
                const Icon = feature.icon
                return (
                  <button className={`feature-card ${feature.className} ${activeExperience === feature.id ? 'selected' : ''}`} key={feature.id} onClick={() => openExperience(feature.id)}>
                    <span className="feature-index">0{index + 1}</span>
                    <span className="feature-icon"><Icon size={27} strokeWidth={1.4} /></span>
                    <span className="feature-copy"><strong>{feature.title}</strong><small>{feature.subtitle}</small></span>
                    <span className="feature-arrow"><ArrowRight size={13} /></span>
                    <span className="feature-visual" aria-hidden="true">{feature.id === 'ai' ? <><i /><i /><i /><i /><i /></> : feature.id === 'restore' ? <ScanLine size={57} /> : feature.id === 'vr' ? <Box size={59} /> : <Play size={48} />}</span>
                  </button>
                )
              })}
            </div>
            <div className="exhibit-switcher">
              <span>{language === 'zh' ? '切换数字展品' : 'EXHIBITS'}</span>
              <div>{artifacts.map((item) => <button key={item.id} className={artifactId === item.id ? 'active' : ''} onClick={() => selectArtifact(item.id)} title={item.name[language]}><i style={{ background: item.accent }} />{item.index}</button>)}</div>
            </div>
            <div className="experience-foot"><Sparkles size={13} /><span>{language === 'zh' ? '从“看见”到“读懂”，让文化真正抵达' : 'From seeing to understanding'}</span></div>
          </section>

          <section className="museum-panel tech-panel" ref={museumRef}>
            <div className="museum-topbar">
              <span><ChevronRight size={14} />{t.currentView}</span>
              <div><i />LIVE 3D<span>·</span><button onClick={enterFullscreen} aria-label={t.fullscreen}><Expand size={15} /></button></div>
            </div>
            <div className="museum-stage" style={{ backgroundImage: `linear-gradient(180deg, rgba(3,24,22,.08), rgba(3,24,22,.25) 55%, rgba(3,24,22,.94)), url(${museumImage})` }}>
              <Museum3D artifactId={artifactId} autoRotate={autoRotate} resetToken={resetToken} />
              <div className="museum-vignette" />
              <div className="artifact-serial"><span>OBJECT / {artifact.index}</span><i /></div>
              <button className="hotspot hotspot-one" onClick={() => setModal('research')} aria-label={t.viewResearch}><span>+</span><em>{t.cultureMeaning}</em></button>
              <button className="hotspot hotspot-two" onClick={() => narrateArtifact()} aria-label={t.listen}><span>+</span><em>{t.listen}</em></button>
              <div className="viewer-tools">
                <button className={autoRotate ? 'active' : ''} onClick={() => setAutoRotate(!autoRotate)} aria-label={autoRotate ? '暂停自动旋转' : '开启自动旋转'}>{autoRotate ? <Pause size={15} /> : <Play size={15} />}</button>
                <button onClick={() => setResetToken((value) => value + 1)} aria-label={t.reset}><RotateCcw size={15} /></button>
                <button onClick={enterFullscreen} aria-label={t.fullscreen}><Maximize2 size={15} /></button>
              </div>
              <div className="stage-caption">
                <span className="digital-badge"><Box size={12} />{t.digitalTwin}</span>
                <h2>{artifact.name[language]}</h2>
                <p>{artifact.subtitle[language]}</p>
              </div>
              <span className="drag-hint"><RotateCcw size={12} />{t.dragHint}</span>
            </div>
            <div className="artifact-narrative">
              <div className="narrative-heading"><span><BookOpen size={14} />{t.cultureMeaning}</span><i>CULTURAL CONTEXT</i></div>
              <p>{artifact.description[language]}</p>
              <div className="narrative-footer">
                <button className={`listen-button ${narrating ? 'playing' : ''}`} onClick={() => narrateArtifact()}>{narrating ? <CirclePause size={16} /> : <Headphones size={16} />}<span>{narrating ? t.stop : t.listen}</span><i /><i /><i /></button>
                <button className="text-button" onClick={() => setModal('research')}>{t.viewResearch}<ArrowRight size={14} /></button>
              </div>
            </div>
            <div className="museum-bottom-bar">
              <div className="museum-language"><LanguageMenu language={language} onChange={changeLanguage} variant="inline" /></div>
              <div className="creation-actions"><button onClick={() => setModal('postcard')}><WandSparkles size={15} />{t.postcard}</button><button onClick={() => setModal('masters')}><Clapperboard size={15} />{t.masters}</button></div>
            </div>
          </section>
        </section>

        <div className="hub-tiles" role="navigation" aria-label={language === 'zh' ? '功能入口' : 'Shortcuts'}>
          {hubTiles.map((tile) => {
            const Icon = tile.icon
            return (
              <button key={tile.id} className="hub-tile" onClick={tile.action}>
                <span className="hub-tile-icon"><Icon size={20} /></span>
                <span className="hub-tile-text">
                  <strong>{tile.title}</strong>
                  <small>{tile.subtitle}</small>
                </span>
                <ArrowRight size={15} />
              </button>
            )
          })}
        </div>
        </section>
        )}

        {activeTab === 'catalogue' && (
          <Catalogue
            language={language}
            isFavorite={favorites.has}
            onToggleFavorite={toggleFavorite}
            onToast={setToast}
            focusCity={mapCity}
            initialView={catalogueView}
          />
        )}

        {activeTab === 'ask' && <AskPage language={language} onToast={setToast} />}

        {activeTab === 'curate' && <Curator language={language} onToast={setToast} />}
      </main>

      <footer className="site-footer"><span>荆楚非遗 AI 文化旅游平台</span><p>让非遗被看见，更被理解、被研究、被传承。</p><button className="footer-ops" onClick={() => setModal('ops')}><BarChart3 size={13} />{language === 'zh' ? '运营看板' : 'OPERATIONS'}</button><span>DIGITAL CRAFT STUDY · 2026</span></footer>
      <Spirit language={language} narrating={narrating} onNarrate={narrateArtifact} />
      {toast && <div className="toast"><Sparkles size={15} />{toast}</div>}

      {modal === 'library' && (
        <SubView onClose={() => setModal(null)} className="library-modal">
          <Library language={language} onClose={() => setModal(null)} onToast={setToast} />
        </SubView>
      )}

      {modal === 'acoustics' && (
        <SubView onClose={() => setModal(null)} className="acoustics-modal">
          <AcousticLab language={language} onToast={setToast} />
        </SubView>
      )}

      {modal === 'halls' && (
        <SubView onClose={() => setModal(null)} className="halls-modal">
          <ExhibitionHalls language={language} onToast={setToast} />
        </SubView>
      )}

      {modal === 'restore' && <SubView onClose={() => setModal(null)} className="restore-modal"><Restore language={language} onClose={() => setModal(null)} embedded /></SubView>}

      {modal === 'archive' && (
        <SubView onClose={() => setModal(null)} className="archive-modal">
          <button className="modal-close" onClick={() => setModal(null)} aria-label={t.close}><X size={19} /></button>
          <div className="modal-eyebrow"><Boxes size={15} />DIGITAL HERITAGE ARCHIVE</div>
          <h2>{language === 'zh' ? '每一件器物，都是一部文化史' : 'Every object tells a cultural history'}</h2>
          <p className="modal-lead">{language === 'zh' ? '选择数字展品，旋转观察形制，深入阅读工艺与文化释义。' : 'Choose an object to explore its form, craft and cultural context.'}</p>
          <div className="archive-grid">{artifacts.map((item) => (
            <button className={`archive-card ${artifactId === item.id ? 'selected' : ''}`} key={item.id} onClick={() => { selectArtifact(item.id); setModal(null); museumRef.current?.scrollIntoView({ behavior: 'smooth' }) }}>
              <div className="archive-object" style={{ '--object-accent': item.accent } as React.CSSProperties}><Box size={68} strokeWidth={0.8} /><span>{item.index}</span><i /></div>
              <span className="archive-era">{item.era}</span><h3>{item.name[language]}</h3><p>{item.subtitle[language]}</p><span className="archive-link">{language === 'zh' ? '进入数字展厅' : 'Enter gallery'}<ArrowRight size={15} /></span>
            </button>
          ))}</div>
        </SubView>
      )}

      {modal === 'research' && (
        <SubView onClose={() => setModal(null)} className="research-modal">
          <button className="modal-close" onClick={() => setModal(null)} aria-label={t.close}><X size={19} /></button>
          <div className="modal-eyebrow"><GraduationCap size={15} />RESEARCH ARCHIVE · OPEN DATA</div>
          <h2>{t.artifactInfo}</h2>
          <p className="modal-lead">{language === 'zh' ? '为研究者整理可追溯的结构化信息，数字演绎与实物馆藏明确区分。' : 'Structured records for deeper study, clearly marked as digital interpretations.'}</p>
          <div className="research-tabs">{artifacts.map((item) => <button key={item.id} className={artifactId === item.id ? 'active' : ''} onClick={() => selectArtifact(item.id)}><span>{item.index}</span>{item.name[language]}</button>)}</div>
          <div className="research-content">
            <div className="research-record">
              <div className="record-id"><span>ARCHIVE ID</span><strong>JC-{artifact.index}-2026</strong><i>数字研究样本</i></div>
              <dl><div><dt>{language === 'zh' ? '名称' : 'Object'}</dt><dd>{artifact.name[language]}</dd></div><div><dt>{language === 'zh' ? '文化类型' : 'Context'}</dt><dd>{artifact.era}</dd></div><div><dt>{t.craft}</dt><dd>{artifact.material}</dd></div><div><dt>{language === 'zh' ? '参考尺寸' : 'Dimensions'}</dt><dd>{artifact.size}</dd></div><div><dt>{t.collection}</dt><dd>{artifact.collection}</dd></div></dl>
            </div>
            <div className="research-interpretation"><span>{t.cultureMeaning}</span><h3>{artifact.subtitle[language]}</h3><p>{artifact.description[language]}</p><blockquote>{artifact.meaning[language]}</blockquote><div className="research-note"><FileJson size={17} /><span>{language === 'zh' ? '导出包含五语名称、文化解读、工艺与尺寸等字段，可用于进一步整理。' : 'Export multilingual names, context, craft and dimensions as structured data.'}</span></div></div>
          </div>
          <div className="modal-footer"><span><i />{language === 'zh' ? '开放研究资料 · 数字演绎已标注' : 'Open study data · Interpretations labeled'}</span><button className="button primary" onClick={downloadResearch}><ArrowDownToLine size={17} />{language === 'zh' ? '导出研究资料卡' : 'Export research record'}</button></div>
        </SubView>
      )}

      {modal === 'masters' && (
        <SubView onClose={() => setModal(null)} className="masters-modal">
          <button className="modal-close" onClick={() => setModal(null)} aria-label={t.close}><X size={19} /></button>
          <div className="modal-eyebrow"><Clapperboard size={15} />MASTERS · CRAFT DOCUMENTARY</div>
          <h2>{language === 'zh' ? '手艺有温度，传承有回声' : 'Craft has a human touch'}</h2>
          <div className="masters-layout">
            <div className="master-film">
              <img src={artisanImage} alt="楚式漆器传承人工作场景 AI 复原图" />
              <div className="film-overlay"><span>AI 复原场景 · 数字展播</span><button onClick={() => speakText(`${masterChapters[masterChapter].title}。${masterChapters[masterChapter].text}`, 0.85, 'zh')} aria-label={narrating ? '暂停展播讲解' : '播放展播讲解'}>{narrating ? <Pause size={26} /> : <Play size={26} fill="currentColor" />}</button><strong>{masterChapters[masterChapter].title}</strong><small>{masterChapters[masterChapter].duration} · 中文讲解</small></div>
            </div>
            <div className="master-chapters"><span className="setting-kicker">CHAPTER SELECT</span><h3>楚式漆艺 · 时间的层叠</h3>{masterChapters.map((chapter, index) => <button key={chapter.number} className={masterChapter === index ? 'active' : ''} onClick={() => { window.speechSynthesis?.cancel(); setNarrating(false); setMasterChapter(index) }}><span>{chapter.number}</span><div><strong>{chapter.title}</strong><small>{chapter.duration}</small></div><Play size={14} /></button>)}<p>{masterChapters[masterChapter].text}</p></div>
          </div>
          <div className="master-caption"><Sparkles size={15} />{language === 'zh' ? '从工序进入文化，从匠人的一天理解传承的一生。' : 'Understand heritage through the people who keep it alive.'}</div>
        </SubView>
      )}

      {modal === 'ops' && (
        <SubView onClose={() => setModal(null)} className="ops-modal">
          <button className="modal-close" onClick={() => setModal(null)} aria-label={t.close}><X size={19} /></button>
          <OpsDashboard language={language} />
        </SubView>
      )}

      {modal === 'pouch' && (
        <SubView onClose={() => setModal(null)} className="pouch-modal">
          <button className="modal-close" onClick={() => setModal(null)} aria-label={t.close}><X size={19} /></button>
          <TravelPouch
            items={favorites.items}
            language={language}
            onRemove={favorites.remove}
            onClear={favorites.clear}
            onExplore={() => { setModal(null); changeTab('catalogue') }}
            onToast={setToast}
          />
        </SubView>
      )}

      {modal === 'postcard' && (
        <SubView onClose={() => setModal(null)} className="postcard-modal">
          <button className="modal-close" onClick={() => setModal(null)} aria-label={t.close}><X size={19} /></button>
          <div className="modal-eyebrow"><WandSparkles size={15} />AI POSTCARD STUDIO</div>
          <h2>{language === 'zh' ? '把荆楚文化，寄给更远的地方' : 'Send Jingchu culture further'}</h2>
          <p className="modal-lead">{language === 'zh' ? '选择东方色彩，生成一句文化祝福，制作你的专属非遗明信片。' : 'Choose a palette and create your own heritage postcard.'}</p>
          <div className="postcard-layout">
            <div className={`postcard-preview theme-${postcardTheme}`}>
              <div className="postcard-border" /><span className="postcard-en">JINGCHU HERITAGE</span><div className="postcard-moon"><i /></div><div className="postcard-clouds" /><h3>荆楚非遗</h3><p>{greeting}</p><span className="postcard-slogan">以科技为舟 · 以文化为舵</span><small>AI CULTURAL JOURNEY · 2026</small><b>楚</b>
            </div>
            <div className="postcard-controls">
              <label>{language === 'zh' ? '01 选择东方色彩' : '01 Choose a palette'}</label><div className="theme-options"><button className={postcardTheme === 'jade' ? 'active' : ''} onClick={() => setPostcardTheme('jade')}><i className="jade" />青瓷绿</button><button className={postcardTheme === 'gold' ? 'active' : ''} onClick={() => setPostcardTheme('gold')}><i className="gold" />编钟金</button><button className={postcardTheme === 'lacquer' ? 'active' : ''} onClick={() => setPostcardTheme('lacquer')}><i className="lacquer" />楚漆朱</button></div>
              <label htmlFor="greeting">{language === 'zh' ? '02 写下你的祝福' : '02 Your message'}</label><textarea id="greeting" maxLength={46} value={greeting} onChange={(event) => setGreeting(event.target.value)} /><span className="character-count">{greeting.length} / 46</span>
              <button className="inspiration-button" onClick={() => { const next = (greetingIndex + 1) % greetings.length; setGreetingIndex(next); setGreeting(greetings[next]) }}><Sparkles size={15} />{language === 'zh' ? '给我一句 AI 文案灵感' : 'Inspire me'}</button>
            </div>
          </div>
          <div className="modal-footer"><span>{language === 'zh' ? 'SVG 高清格式 · 可保存与分享' : 'High-resolution SVG · Ready to share'}</span><button className="button primary" onClick={downloadPostcard}><Download size={17} />{language === 'zh' ? '保存我的明信片' : 'Save postcard'}</button></div>
        </SubView>
      )}
    </div>
  )
}
