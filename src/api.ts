const BASE = '/api'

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

export interface MaterialDetail extends MaterialSummary {
  chunks?: { id: number; idx: number; text: string; char_count: number; start_sec: number | null }[]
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
}

export interface AskResult {
  question: string
  answer: string
  mode: 'llm' | 'local'
  notice?: string
  citations: Citation[]
  matchedChunks: number
  elapsedMs: number
}

export interface HealthResult {
  ok: boolean
  database: string
  llm: { configured: boolean; baseUrl: string | null; model: string | null }
  asr: { configured: boolean; baseUrl: string | null; model: string | null }
  queue: number
  videoQueue?: number
  stats: {
    materials: number
    characters: number
    chunks: number
    chapters?: number
    pending: number
    questions: number
    byType: { type: string; count: number }[]
  }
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

  listMaterials: (params: { q?: string; type?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') query.set(key, String(value))
    })
    return request<{ total: number; items: MaterialSummary[]; limit: number; offset: number }>(`/materials?${query}`)
  },

  getMaterial: (id: number, withChunks = false) =>
    request<MaterialDetail>(`/materials/${id}${withChunks ? '?chunks=1' : ''}`),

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
    return request<{ items: unknown[]; failed: number; extractMode: string }>('/materials', { method: 'POST', body: form })
  },

  importUrl: (url: string) => request<{ id: number; title: string; chunks: number }>('/materials/url', json({ url })),

  enrich: (id: number) => request<{ id: number; status: string }>(`/materials/${id}/enrich`, { method: 'POST' }),

  removeMaterial: (id: number) => request<{ ok: boolean }>(`/materials/${id}`, { method: 'DELETE' }),

  ask: (question: string, options: { language?: string; materialIds?: number[]; topK?: number } = {}) =>
    request<AskResult>('/ask', json({ question, ...options })),

  history: (limit = 20) => request<{ items: { id: number; question: string; answer: string; mode: string; created_at: string }[] }>(`/ask/history?limit=${limit}`),
}
