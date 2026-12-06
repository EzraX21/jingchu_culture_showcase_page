const BASE = '/api'

export interface UeStatus {
  configured: boolean
  baseUrl: string | null
  streamName: string | null
  reachable: boolean | null
}

export interface StreamInfo {
  engine: string
  configured: boolean
  reachable: boolean
  renderMode: 'unreal' | 'fallback'
  signalingUrl: string | null
  streamName: string | null
  appPath: string | null
}

export interface Stats {
  materials: number
  characters: number
  chunks: number
  chapters?: number
  heritage?: number
  sites?: number
  inheritors?: number
  pending: number
  questions: number
  byType: { type: string; count: number }[]
}

export interface MaterialSummary {
  id: number
  title: string
  source_type: string
  source_name: string
  size: number
  char_count: number
  chunk_count: number
  duration_sec?: number | null
  chapter_count?: number
  summary: string | null
  keywords: string[]
  category: string | null
  status: 'extracting' | 'pending' | 'ready' | 'error'
  enrich_mode: 'agent' | 'local' | null
  error: string | null
  created_at: string
}

export interface MaterialChunk {
  id: number
  idx: number
  text: string
  char_count: number
  start_sec: number | null
}

export interface MaterialDetail extends MaterialSummary {
  stored_path?: string | null
  sha256?: string | null
  lang?: string | null
  updated_at?: string | null
  chunks?: MaterialChunk[]
  chapters?: MediaChapter[]
}

export interface MediaChapter {
  id: number
  material_id: number
  material_title?: string
  idx: number
  start_sec: number
  end_sec: number
  title: string
  summary: string | null
  points: string[]
  text: string
}

export interface Citation {
  index: number
  materialId: number
  chunkIndex: number
  title: string
  startSec: number | null
  snippet: string
  sourceType?: 'material' | 'heritage' | 'site'
  heritageId?: string | null
  siteId?: string | null
  sourceUrl?: string | null
  region?: string | null
}

export interface AskResult {
  question: string
  answer: string
  mode: 'agent' | 'local'
  notice?: string
  citations: Citation[]
  matchedChunks: number
  confidence?: number
  elapsedMs: number
}

export interface HealthResult {
  ok: boolean
  service: string
  database: string
  llm: { configured: boolean; baseUrl: string | null; model: string | null }
  asr: { configured: boolean; baseUrl: string | null; model: string | null }
  ue: UeStatus
  queue: number
  videoQueue?: number
  stats: Stats
  time: string
}

export interface UploadItem {
  id?: number | null
  file?: string | null
  title?: string | null
  type?: string | null
  characters?: number | null
  chunks?: number | null
  status?: string | null
  queued?: boolean | null
  skipped?: boolean | null
  reason?: string | null
  error?: string | null
}

export interface UploadResult {
  items: UploadItem[]
  failed: number
  extractMode: 'agent' | 'local'
  asrConfigured?: boolean
}

export interface AskHistoryItem {
  id: number
  question: string
  answer: string
  mode: string
  created_at: string
}

export interface HeritageSummary {
  slug: string
  name: string
  nameEn: string
  category: string
  level: string
  batch: string
  code: string
  region: string
  city: string
  protectionUnit: string
  summary: string
  tags: string[]
  accent: string
  sourceName: string
  sourceUrl: string
  verifiedAt: string
  lat: number | null
  lng: number | null
  geoPrecision: string
  inheritors: string[]
}

export interface InheritorSummary {
  slug: string
  name: string
  sex: string
  nation: string
  birth: string
  category: string
  project: string
  projectNum: string
  batch: string
  region: string
  city: string
  bio: string
  sourceName: string
  sourceUrl: string
  verifiedAt: string
  heritageSlug: string | null
}

export interface InheritorListResult {
  total: number
  items: InheritorSummary[]
  limit: number
  offset: number
  facets: {
    categories: HeritageFacet[]
    cities: HeritageFacet[]
  }
  stats: { total: number; categories: number; cities: number }
}

export interface HeritageDetail extends HeritageSummary {
  story: string
  inheritorRecords: InheritorSummary[]
}

export interface HeritageFacet {
  name: string
  count: number
}

export interface HeritageListResult {
  total: number
  items: HeritageSummary[]
  limit: number
  offset: number
  facets: {
    categories: HeritageFacet[]
    regions: HeritageFacet[]
    batches: HeritageFacet[]
    cities: HeritageFacet[]
  }
  stats: { total: number; categories: number; regions: number; cities: number }
}

export interface SiteSummary {
  slug: string
  name: string
  type: string
  city: string
  address: string
  lat: number | null
  lng: number | null
  geoPrecision: string
  description: string
  tags: string[]
  sourceName: string
  verifiedAt: string
  relatedHeritage: { slug: string; name: string }[]
}

export interface SiteListResult {
  total: number
  items: SiteSummary[]
  cities: HeritageFacet[]
}

export interface AnalyticsSummary {
  content: {
    heritage: number
    inheritors: number
    sites: number
    materials: number
    questions: number
  }
  quality: {
    sourcePct: number
    summaryPct: number
    protectionUnitPct: number
    inheritorLinkedPct: number
    noStory: number
  }
  questions: {
    zeroCitation: number
    recent7d: number
    top: { question: string; count: number; last_at: string }[]
  }
  categories: { name: string; count: number }[]
  gaps: {
    noInheritor: { slug: string; name: string; category: string }[]
    note: string
  }
}

export interface FavoriteEntry {
  kind: 'heritage' | 'site'
  id: string
  name: string
  meta: string
  sourceUrl?: string
  lat?: number | null
  lng?: number | null
}


// ---------------------------------------------------------------- UE 展厅 / 桥协议

export interface HallQualityLabel { zh?: string; en?: string }

export interface HallPackage {
  quality: 'low' | 'medium' | 'high'
  qualityLabel: HallQualityLabel
  url: string
  sizeMb: number
  hash: string
  features: string[]
  minDeviceScore: number
  version: string
}

export interface HallExhibit {
  slug: string
  name: Record<string, string>
  heritageSlug: string | null
  virtual: { x?: number; y?: number; z?: number; yaw?: number }
  physical: { zone?: string; x?: number; y?: number; z?: number }
  anchorId: string
}

export interface HallTourStepNarration {
  at: string
  text: Record<string, string>
}

export interface HallTour {
  mode: 'free' | 'spirit' | 'auto' | 'scholar'
  name: Record<string, string>
  waypoints: string[]
  narration: HallTourStepNarration[]
}

export interface HallSummary {
  slug: string
  name: Record<string, string>
  summary: Record<string, string>
  category: string | null
  levelName: string
  siteSlug: string | null
  city: string | null
  mapAnchor: { x?: number; y?: number; z?: number }
  heroExhibit: string | null
  seedVersion: string
}

export interface HallDetail extends HallSummary {
  packages: HallPackage[]
  exhibits: HallExhibit[]
  tours: HallTour[]
  totalSizeMb: number
}

export interface QualityTier {
  id: 'low' | 'medium' | 'high'
  label: HallQualityLabel
  description: HallQualityLabel
  lumen: boolean
  nanite: boolean
  virtualShadowMaps: boolean
  resolutionScale: number
  targetFps: number
  levelStreaming: boolean
  recommendedDeviceScore: number
}

export interface HallAnchor {
  anchorId: string
  exhibitSlug: string
  virtual: HallExhibit['virtual']
  label: string
}

export interface SessionConfig {
  protocol: string
  sessionId: string
  hallSlug: string
  levelName: string
  language: string
  quality: 'low' | 'medium' | 'high'
  package: { url: string; sizeMb: number; hash: string } | null
  mode: HallTour['mode']
  tour: HallTour | null
  anchors: HallAnchor[]
  issuedAt: string
}

export interface BridgeEventRecord {
  seq: number
  at: string
  event: {
    received: boolean
    type: string
    hallSlug: string
    anchorId: string | null
    handled: boolean
    exhibit: { slug: string; name: string; heritageSlug: string | null; detailRoute: string | null } | null
    virtual?: { x?: number; y?: number; z?: number }
  }
}

export interface CoordinatePoint {
  anchorId: string
  exhibitSlug: string
  name: Record<string, string>
  virtual: HallExhibit['virtual']
  physical: HallExhibit['physical']
}

export interface SpiritRouteStep {
  order: number
  exhibitSlug: string
  anchorId: string
  name: Record<string, string>
  narration: Record<string, string>
  virtual: { target: HallExhibit['virtual']; navigation: string }
  physical: { target: HallExhibit['physical']; anchorId: string; navigation: string; note: string }
}


export interface PackageDownload {
  hallSlug: string
  quality: 'low' | 'medium' | 'high'
  sizeMb: number
  hash: string
  version: string
  url: string
  expiresAt: number
  ttl: number
  signature: string
  ephemeralKey: boolean
}

export interface HallManifest {
  hallSlug: string
  levelName: string
  seedVersion: string
  etag: string
  packages: { quality: 'low' | 'medium' | 'high'; url: string; sizeMb: number; hash: string; version: string }[]
}


// ---------------------------------------------------------------- 四大亮点

export interface BellTone {
  hz: number
  note: string
  cents: number
}

export interface Bell {
  id: string
  name: string
  layer: string
  group: string
  heightCm: number
  center: BellTone
  side: BellTone
  interval: string
  intervalCents: number
}

export interface AcousticsData {
  instrument: {
    name: string
    dynasty: string
    unearthed: string
    heldBy: string
    totalBells: number
    layers: number
    groups: number
    inscriptionChars: number
    range: { low: string; high: string }
    heritageSlug: string
  }
  bells: Bell[]
  twelveLu: string[]
  generationOrder: number[]
  note: string
  sources: { name: string; url: string }[]
}

export interface GraphNode {
  id: string
  type: 'heritage' | 'inheritor' | 'category' | 'city'
  label: string
  slug?: string
  category?: string
  city?: string
  project?: string
  count?: number
}

export interface GraphEdge {
  source: string
  target: string
  type: 'belongs' | 'located' | 'inherits'
}

export interface GraphData {
  nodes: GraphNode[]
  edges: GraphEdge[]
  stats: { heritage: number; inheritors: number; categories: number; cities: number; nodes: number; edges: number }
  category: string | null
  note: string
}

export interface CuratorStop {
  order: number
  kind: 'exhibit' | 'site'
  title: string
  minutes: number
  narration: string
  hallSlug?: string
  hallName?: string
  anchorId?: string
  exhibitSlug?: string
  category?: string
  heritageSlug?: string | null
  siteSlug?: string
  city?: string
  type?: string
  lat?: number | null
  lng?: number | null
}

export interface CuratorPlan {
  minutes: number
  totalMinutes: number
  interests: string[]
  city: string | null
  stops: CuratorStop[]
  summary: string
  note: string
}

export interface CitationExport {
  style: string
  text: string
  slug: string
  name: string
  sourceName: string
  sourceUrl: string
  verifiedAt: string | null
  accessedAt: string
  styles: string[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, init)
  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    const message = payload?.error?.message || `请求失败（${response.status}）`
    throw new Error(message)
  }
  return payload as T
}

const json = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
})

export const api = {
  health: () => request<HealthResult>('/health'),

  stats: () => request<Stats>('/stats'),

  unrealStream: () => request<StreamInfo>('/unreal/stream'),

  unrealStatus: () => request<UeStatus>('/unreal/status'),

  listMaterials: (params: { q?: string; type?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') query.set(key, String(value))
    })
    return request<{ total: number; items: MaterialSummary[]; limit: number; offset: number }>(`/materials?${query}`)
  },

  getMaterial: (id: number, options: { chunks?: boolean; chapters?: boolean } = {}) => {
    const query = new URLSearchParams()
    if (options.chunks) query.set('chunks', '1')
    if (options.chapters) query.set('chapters', '1')
    const suffix = query.toString() ? `?${query}` : ''
    return request<MaterialDetail>(`/materials/${id}${suffix}`)
  },

  chapters: (id: number) =>
    request<{ materialId: number; title: string; durationSec: number | null; total: number; items: MediaChapter[] }>(
      `/materials/${id}/chapters`,
    ),

  chapterArchive: (params: { category?: string; materialId?: number; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') query.set(key, String(value))
    })
    return request<{ total: number; items: MediaChapter[]; limit: number; offset: number }>(`/chapters?${query}`)
  },

  uploadFiles: (files: File[]) => {
    const form = new FormData()
    files.forEach((file) => form.append('files', file))
    return request<UploadResult>('/materials', { method: 'POST', body: form })
  },

  importUrl: (url: string) => request<{ id: number; title: string; chunks: number }>('/materials/url', json({ url })),

  enrich: (id: number) => request<{ id: number; status: string }>(`/materials/${id}/enrich`, { method: 'POST' }),

  removeMaterial: (id: number) => request<{ ok: boolean }>(`/materials/${id}`, { method: 'DELETE' }),

  ask: (question: string, options: { language?: string; materialIds?: number[]; topK?: number } = {}) =>
    request<AskResult>('/ask', json({ question, ...options })),

  heritage: (params: { q?: string; category?: string; region?: string; batch?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') query.set(key, String(value))
    })
    return request<HeritageListResult>(`/heritage?${query}`)
  },

  heritageDetail: (slug: string) => request<HeritageDetail>(`/heritage/${encodeURIComponent(slug)}`),

  inheritors: (params: { q?: string; category?: string; heritage?: string; city?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') query.set(key, String(value))
    })
    return request<InheritorListResult>(`/inheritors?${query}`)
  },

  inheritorDetail: (slug: string) => request<InheritorSummary>(`/inheritors/${encodeURIComponent(slug)}`),

  analyticsSummary: () => request<AnalyticsSummary>('/analytics/summary'),

  sites: (params: { city?: string; type?: string } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') query.set(key, String(value))
    })
    return request<SiteListResult>(`/sites?${query}`)
  },

  history: (limit = 20) => request<{ total: number; items: AskHistoryItem[] }>(`/ask/history?limit=${limit}`),

  // ---- UE 展厅 ----
  halls: () => request<{ total: number; items: HallSummary[] }>('/halls'),

  hallDetail: (slug: string) => request<HallDetail>(`/halls/${encodeURIComponent(slug)}`),

  qualityTiers: () => request<{ total: number; tiers: QualityTier[] }>('/quality/tiers'),

  hallSession: (slug: string, params: { deviceScore?: number; quality?: string; mode?: string; language?: string } = {}) => {
    const query = new URLSearchParams()
    query.set('language', params.language || 'zh')
    query.set('deviceScore', String(params.deviceScore ?? 100))
    if (params.quality) query.set('quality', params.quality)
    if (params.mode) query.set('mode', params.mode)
    return request<SessionConfig>(`/halls/${encodeURIComponent(slug)}/session?${query}`)
  },



  // ---- 四大亮点 ----
  acousticsBells: () => request<AcousticsData>('/acoustics/bells'),

  graph: (params: { category?: string; limit?: number } = {}) => {
    const query = new URLSearchParams()
    if (params.category) query.set('category', params.category)
    if (params.limit) query.set('limit', String(params.limit))
    return request<GraphData>(`/graph?${query}`)
  },

  curatorPlan: (body: { minutes: number; interests?: string[]; city?: string; language?: string; includeSites?: boolean }) =>
    request<CuratorPlan>('/curator/plan', json(body)),

  citation: (slug: string, style = 'apa') =>
    request<CitationExport>(`/heritage/${encodeURIComponent(slug)}/citation?style=${style}`),

  hallManifest: (slug: string) => request<HallManifest>(`/halls/${encodeURIComponent(slug)}/manifest`),

  hallPackageDownload: (slug: string, quality: string) =>
    request<PackageDownload>(`/halls/${encodeURIComponent(slug)}/packages/${quality}/download`),

  hallPackageVerify: (slug: string, quality: string, params: { url: string; exp: number; sig: string }) => {
    const query = new URLSearchParams({ url: params.url, exp: String(params.exp), sig: params.sig })
    return request<{ valid: boolean }>(`/halls/${encodeURIComponent(slug)}/packages/${quality}/download/verify?${query}`)
  },

  hallCoordinates: (slug: string) => request<{ hallSlug: string; levelName: string; mapAnchor: Record<string, number>; points: CoordinatePoint[] }>(`/halls/${encodeURIComponent(slug)}/coordinates`),

  spiritRoute: (slug: string, mode = 'spirit') =>
    request<{ hallSlug: string; mode: string; name: Record<string, string>; steps: SpiritRouteStep[] }>(`/halls/${encodeURIComponent(slug)}/spirit-route?mode=${mode}`),

  // ---- APP↔UE 桥 ----
  bridgeCreate: (body: { hallSlug: string; language?: string; quality?: string; deviceScore?: number; mode?: string }) =>
    request<{ sessionId: string; hallSlug: string; config: SessionConfig; createdAt: string }>('/bridge/sessions', json(body)),

  bridgeSnapshot: (sessionId: string) => request<{ sessionId: string; config: SessionConfig; seq: number; commandCount: number; eventCount: number }>(`/bridge/sessions/${sessionId}`),

  bridgeCommand: (sessionId: string, body: { type: string; payload?: Record<string, unknown> }) =>
    request<{ seq: number; type: string; payload: Record<string, unknown>; at: string }>(`/bridge/sessions/${sessionId}/commands`, json(body)),

  bridgeEvents: (sessionId: string, after = 0) =>
    request<{ items: BridgeEventRecord[]; nextAfter: number }>(`/bridge/sessions/${sessionId}/events?after=${after}`),

  bridgeDrop: (sessionId: string) => request<{ ok: boolean }>(`/bridge/sessions/${sessionId}`, { method: 'DELETE' }),
}
