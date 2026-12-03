import { useEffect, useMemo, useState } from 'react'
import {
  Bookmark, BookmarkCheck, Compass, ExternalLink, MapPin, Navigation,
  Route, ShieldCheck,
} from 'lucide-react'
import { api, type FavoriteEntry, type SiteListResult, type SiteSummary } from '../api'
import type { Language } from '../data'
import { HUBEI_GEO, projectHubei } from '../hubeiGeo'

interface Props {
  language: Language
  focusCity?: string
  isFavorite: (kind: FavoriteEntry['kind'], id: string) => boolean
  onToggleFavorite: (entry: FavoriteEntry) => void
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'CULTURAL COORDINATES · JINGCHU',
    title: '把“看见”接到“去”',
    lead: '12 个博物馆、传习所与景区坐标，连到 145 项非遗名录。先在地图上找一个城市，再决定下一站。',
    all: '全部城市',
    hint: '点击地图标记查看坐标；坐标为近似定位，导航前请以高德地图搜索结果为准。',
    navigate: '高德导航',
    save: '加入行囊',
    saved: '已进行囊',
    related: '同城非遗',
    empty: '选择左侧城市或地图上的标记，查看文化坐标。',
    source: '公开资料整理',
    verified: '核验',
    sites: '文化坐标',
    cities: '覆盖市州',
    noCoord: '该坐标暂未提供精确位置，请用高德搜索名称。',
  },
  en: {
    eyebrow: 'CULTURAL COORDINATES · JINGCHU',
    title: 'From seeing to going',
    lead: '12 museums, inheritance studios and scenic sites, connected to 145 ICH records. Pick a city, then plan the next stop.',
    all: 'All cities',
    hint: 'Click a marker to inspect. Coordinates are approximate; confirm in Amap before navigating.',
    navigate: 'Amap route',
    save: 'Save to pouch',
    saved: 'Saved',
    related: 'ICH in this city',
    empty: 'Pick a city or a marker to inspect a cultural site.',
    source: 'Public sources',
    verified: 'Verified',
    sites: 'SITES',
    cities: 'CITIES',
    noCoord: 'No precise coordinate; search the name in Amap.',
  },
} as const

function amapMarker(site: SiteSummary) {
  if (site.lng == null || site.lat == null) return ''
  return `https://uri.amap.com/marker?position=${site.lng},${site.lat}&name=${encodeURIComponent(site.name)}&src=jingchu&coordinate=gaode&callnative=1`
}

function amapRoute(site: SiteSummary) {
  if (site.lng == null || site.lat == null) return ''
  return `https://uri.amap.com/navigation?to=${site.lng},${site.lat},${encodeURIComponent(site.name)}&mode=walk&src=jingchu&coordinate=gaode&callnative=1`
}

export default function CultureMap({ language, focusCity = '', isFavorite, onToggleFavorite, onToast }: Props) {
  const t = UI[language === 'zh' ? 'zh' : 'en']
  const [data, setData] = useState<SiteListResult | null>(null)
  const [city, setCity] = useState(focusCity)
  const [selectedSlug, setSelectedSlug] = useState('')

  useEffect(() => {
    let cancelled = false
    api.sites()
      .then((result) => {
        if (cancelled) return
        setData(result)
        setSelectedSlug((current) => current || result.items[0]?.slug || '')
      })
      .catch(() => { if (!cancelled) onToast(language === 'zh' ? '文化坐标加载失败' : 'Could not load cultural sites.') })
    return () => { cancelled = true }
  }, [language, onToast])

  useEffect(() => {
    if (!focusCity) return
    setCity(focusCity)
  }, [focusCity])

  useEffect(() => {
    if (!data) return
    const first = data.items.find((item) => item.city === city)
    setSelectedSlug(first?.slug || '')
  }, [city, data])

  const filtered = useMemo(() => {
    if (!data) return []
    return city ? data.items.filter((item) => item.city === city) : data.items
  }, [data, city])

  const selected = filtered.find((item) => item.slug === selectedSlug) ?? filtered[0] ?? null

  return (
    <section className="map-section" id="culture-map">
      <div className="section-heading map-heading">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="section-lead">{t.lead}</p>
        </div>
        <div className="map-legend">
          <span><i className="legend-dot" />{t.sites} {data?.total ?? 12}</span>
          <span><i className="legend-ring" />{t.cities} {data?.cities.length ?? 12}</span>
        </div>
      </div>

      <div className="map-shell">
        <div className="map-main">
          <div className="map-city-strip">
            <button className={!city ? 'active' : ''} onClick={() => setCity('')}>{t.all}<span>{data?.total ?? 12}</span></button>
            {data?.cities.map((item) => (
              <button className={city === item.name ? 'active' : ''} key={item.name} onClick={() => setCity(item.name)}>
                {item.name.replace('土家族苗族自治州', '州')}<span>{item.count}</span>
              </button>
            ))}
          </div>

          <div className="map-plot">
            <div className="map-grid" aria-hidden="true" />
            <svg className="hubei-map" viewBox={`0 0 ${HUBEI_GEO.width} ${HUBEI_GEO.height}`} role="img" aria-label="湖北文化坐标地图">
              <defs>
                <linearGradient id="hubeiFill" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0" stopColor="#1d5c4a" stopOpacity=".5" />
                  <stop offset="1" stopColor="#0a2a25" stopOpacity=".28" />
                </linearGradient>
                <filter id="hubeiGlow" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="2.5" result="blur" />
                  <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
                </filter>
              </defs>
              {HUBEI_GEO.paths.map((path) => (
                <path
                  key={path.adcode}
                  d={path.d}
                  className={`hubei-city ${selected?.city.includes(path.name.replace('市', '')) ? 'selected' : ''}`}
                  fill="url(#hubeiFill)"
                  stroke="rgba(130, 220, 188, .28)"
                  strokeWidth=".8"
                />
              ))}
              {HUBEI_GEO.cities.map((item) => (
                <text key={item.name} x={item.x} y={item.y} className="hubei-city-label">{item.name}</text>
              ))}
              <rect x="8" y="8" width={HUBEI_GEO.width - 16} height={HUBEI_GEO.height - 16} className="map-frame" />
            </svg>

            {filtered.map((site) => {
              if (site.lng == null || site.lat == null) return null
              const point = projectHubei(site.lng, site.lat)
              const active = selected?.slug === site.slug
              return (
                <button
                  key={site.slug}
                  className={`map-marker ${active ? 'active' : ''}`}
                  style={{ left: `${(point.x / HUBEI_GEO.width) * 100}%`, top: `${(point.y / HUBEI_GEO.height) * 100}%` }}
                  onClick={() => setSelectedSlug(site.slug)}
                  title={`${site.name} · ${site.city}`}
                  aria-label={`${site.name}，${site.city}`}
                >
                  <span className="marker-pulse" />
                  <span className="marker-dot" />
                  <span className="marker-label">{site.name}</span>
                </button>
              )
            })}

            <div className="map-compass"><Compass size={17} /><span>N</span></div>
            <p className="map-hint"><ShieldCheck size={12} />{t.hint}</p>
          </div>
        </div>

        <aside className="map-sidebar">
          {selected ? (
            <>
              <div className="map-sidebar-top">
                <span className="setting-kicker">CULTURAL COORDINATE · {selected.type}</span>
                <div className="map-title-row">
                  <h3>{selected.name}</h3>
                  <button
                    className={`favorite-button ${isFavorite('site', selected.slug) ? 'saved' : ''}`}
                    aria-pressed={isFavorite('site', selected.slug)}
                    aria-label={isFavorite('site', selected.slug) ? t.saved : t.save}
                    onClick={() => onToggleFavorite({
                      kind: 'site', id: selected.slug, name: selected.name,
                      meta: `${selected.type} · ${selected.city}`,
                      lat: selected.lat, lng: selected.lng,
                    })}
                  >
                    {isFavorite('site', selected.slug) ? <BookmarkCheck size={17} /> : <Bookmark size={17} />}
                  </button>
                </div>
                <p className="map-address"><MapPin size={13} />{selected.city} · {selected.address || '地址待核验'}</p>
              </div>

              <p className="map-description">{selected.description}</p>

              <div className="map-tags">
                {selected.tags.map((tag) => <span key={tag}>{tag}</span>)}
              </div>

              {selected.relatedHeritage.length > 0 && (
                <div className="map-related">
                  <span>{t.related}</span>
                  {selected.relatedHeritage.map((item) => <p key={item.slug}>{item.name}</p>)}
                </div>
              )}

              <div className="map-actions">
                {selected.lng != null && selected.lat != null ? (
                  <>
                    <a className="button primary" href={amapRoute(selected)} target="_blank" rel="noreferrer">
                      <Navigation size={16} />{t.navigate}
                    </a>
                    <a className="button secondary" href={amapMarker(selected)} target="_blank" rel="noreferrer">
                      <ExternalLink size={15} />{language === 'zh' ? '查看标记' : 'View marker'}
                    </a>
                  </>
                ) : <p className="map-no-coord">{t.noCoord}</p>}
              </div>

              <div className="map-source">
                <ShieldCheck size={14} />
                <span>{t.source} · {t.verified} {selected.verifiedAt}</span>
              </div>
            </>
          ) : (
            <div className="map-empty"><Route size={30} /><p>{t.empty}</p></div>
          )}
        </aside>
      </div>
    </section>
  )
}
