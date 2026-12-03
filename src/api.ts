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
}
