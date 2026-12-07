import { useEffect, useState, type ChangeEvent } from 'react'
import {
  AlertCircle, Database, FileUp, Film, Layers, Link2, RefreshCw, Search, Trash2, Wand2, X,
} from 'lucide-react'
import {
  api,
  type AskHistoryItem, type HealthResult, type MaterialDetail, type MaterialSummary,
  type MediaChapter, type StreamInfo,
} from '../api'
import type { Language } from '../data'

interface LibraryProps {
  language: Language
  onClose: () => void
  onToast: (message: string) => void
}

type Tab = 'materials' | 'chapters' | 'system'

const STATUS_LABELS: Record<string, { zh: string; en: string }> = {
  ready: { zh: '已就绪', en: 'Ready' },
  pending: { zh: '待处理', en: 'Pending' },
  extracting: { zh: '处理中', en: 'Extracting' },
  error: { zh: '失败', en: 'Error' },
}

const TYPE_OPTIONS = ['', 'video', 'docx', 'pdf', 'xlsx', 'csv', 'html', 'txt', 'md', 'url']

function formatClock(value: number | null | undefined) {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  const total = Math.max(0, Math.round(value))
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

function formatDate(value: string) {
  return value ? value.replace('T', ' ').slice(0, 16) : '—'
}

function formatCount(value: number | null | undefined) {
  return (value ?? 0).toLocaleString('zh-CN')
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : String(error)
}

export default function Library({ language, onClose, onToast }: LibraryProps) {
  const zh = language === 'zh'
  const text = (cn: string, en: string) => (zh ? cn : en)

  const [tab, setTab] = useState<Tab>('materials')
  const [health, setHealth] = useState<HealthResult | null>(null)
  const [healthError, setHealthError] = useState('')
  const [materials, setMaterials] = useState<MaterialSummary[]>([])
  const [total, setTotal] = useState(0)
  const [query, setQuery] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [listLoading, setListLoading] = useState(false)
  const [selected, setSelected] = useState<MaterialDetail | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [chapters, setChapters] = useState<MediaChapter[]>([])
  const [chapterCategory, setChapterCategory] = useState('')
  const [chapterMaterial, setChapterMaterial] = useState(0)
  const [chapterLoading, setChapterLoading] = useState(false)
  const [stream, setStream] = useState<StreamInfo | null>(null)
  const [streamLoading, setStreamLoading] = useState(false)
  const [history, setHistory] = useState<AskHistoryItem[]>([])
  const [url, setUrl] = useState('')
  const [busy, setBusy] = useState('')

  async function loadHealth() {
    try {
      const result = await api.health()
      setHealth(result)
      setHealthError('')
    } catch (error) {
      setHealthError(errorMessage(error))
    }
  }

  async function loadMaterials(nextQuery = query, nextType = typeFilter) {
    setListLoading(true)
    try {
      const result = await api.listMaterials({ q: nextQuery.trim(), type: nextType, limit: 50 })
      setMaterials(result.items)
      setTotal(result.total)
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setListLoading(false)
    }
  }

  async function loadChapters(category = chapterCategory, materialId = chapterMaterial) {
    setChapterLoading(true)
    try {
      const result = await api.chapterArchive({
        category: category.trim(),
        materialId: materialId || undefined,
        limit: 100,
      })
      setChapters(result.items)
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setChapterLoading(false)
    }
  }

  async function loadHistory() {
    try {
      const result = await api.history(8)
      setHistory(result.items)
    } catch {
      setHistory([])
    }
  }

  async function loadStream() {
    setStreamLoading(true)
    try {
      setStream(await api.unrealStream())
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setStreamLoading(false)
    }
  }

  useEffect(() => {
    void loadHealth()
    void loadMaterials()
    void loadChapters()
    void loadHistory()
    // 仅在打开面板时加载一次
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (tab === 'system' && stream === null) void loadStream()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab])

  async function openDetail(id: number) {
    setDetailLoading(true)
    try {
      setSelected(await api.getMaterial(id, { chunks: true, chapters: true }))
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setDetailLoading(false)
    }
  }

  async function onUpload(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? [])
    event.target.value = ''
    if (files.length === 0) return
    setBusy('upload')
    try {
      const result = await api.uploadFiles(files)
      onToast(text(`已提交 ${result.items.length} 个文件，失败 ${result.failed} 个`, `${result.items.length} files submitted, ${result.failed} failed`))
      setSelected(null)
      await Promise.all([loadMaterials(), loadHealth()])
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setBusy('')
    }
  }

  async function onImportUrl() {
    if (!url.trim()) return
    setBusy('url')
    try {
      const result = await api.importUrl(url.trim())
      onToast(text(`网页已入库：${result.title}（${result.chunks} 块）`, `Imported: ${result.title} (${result.chunks} chunks)`))
      setUrl('')
      await Promise.all([loadMaterials(), loadHealth()])
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setBusy('')
    }
  }

  async function onEnrich(id: number) {
    setBusy(`enrich-${id}`)
    try {
      await api.enrich(id)
      onToast(text('已重新加入智能体抽取队列', 'Re-queued for enrichment'))
      window.setTimeout(() => { void loadMaterials(); void loadHealth() }, 1200)
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setBusy('')
    }
  }

  async function onDelete(id: number) {
    if (!window.confirm(text('确认删除该资料及其章节？', 'Delete this material and its chapters?'))) return
    setBusy(`delete-${id}`)
    try {
      await api.removeMaterial(id)
      onToast(text('资料已删除', 'Material deleted'))
      if (selected?.id === id) setSelected(null)
      await Promise.all([loadMaterials(), loadHealth(), loadChapters()])
    } catch (error) {
      onToast(errorMessage(error))
    } finally {
      setBusy('')
    }
  }

  const maxType = health ? Math.max(1, ...health.stats.byType.map((item) => item.count)) : 1
  const videoMaterials = materials.filter((item) => item.source_type === 'video' || (item.chapter_count ?? 0) > 0)

  return (
    <div className="library">
      <button className="modal-close" onClick={onClose} aria-label={text('关闭', 'Close')}><X size={19} /></button>
      <div className="modal-eyebrow"><Database size={15} />KNOWLEDGE BASE · HERITAGE DATA</div>
      <h2>{text('非遗知识库与系统状态', 'Heritage knowledge base & system status')}</h2>
      <p className="modal-lead">
        {text(
          '这里展示后端已具备的全部能力：资料入库、分块与摘要、视频章节、RAG 问答记录，以及 LLM / ASR / 虚幻引擎接入状态。',
          'Everything the backend already provides: ingestion, chunks and summaries, video chapters, RAG history, and LLM / ASR / Unreal status.',
        )}
      </p>

      <div className="lib-layout">
        <nav className="lib-nav" aria-label={text('知识库分区', 'Knowledge sections')}>
          <button className={tab === 'materials' ? 'active' : ''} onClick={() => setTab('materials')}>
            <Layers size={15} /><span>{text('资料库', 'Materials')}</span><b>{total}</b>
          </button>
          <button className={tab === 'chapters' ? 'active' : ''} onClick={() => setTab('chapters')}>
            <Film size={15} /><span>{text('章节归档', 'Chapters')}</span><b>{chapters.length}</b>
          </button>
          <button className={tab === 'system' ? 'active' : ''} onClick={() => setTab('system')}>
            <Database size={15} /><span>{text('系统状态', 'System')}</span>
          </button>
        </nav>
        <div className="lib-main">

      {tab === 'materials' && (
        <>
          <div className="lib-toolbar">
            <form
              className="lib-search"
              onSubmit={(event) => { event.preventDefault(); void loadMaterials(query, typeFilter) }}
            >
              <Search size={13} />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder={text('搜索标题 / 摘要 / 文件名', 'Search title, summary or file name')}
              />
              <button type="submit">{text('搜索', 'Search')}</button>
            </form>
            <select
              value={typeFilter}
              onChange={(event) => { setTypeFilter(event.target.value); void loadMaterials(query, event.target.value) }}
              aria-label={text('资料类型', 'Material type')}
            >
              {TYPE_OPTIONS.map((type) => (
                <option key={type || 'all'} value={type}>{type || text('全部类型', 'All types')}</option>
              ))}
            </select>
            <label className={`lib-upload ${busy === 'upload' ? 'busy' : ''}`}>
              <FileUp size={13} />{busy === 'upload' ? text('上传中…', 'Uploading…') : text('上传资料', 'Upload')}
              <input
                type="file"
                multiple
                accept=".doc,.docx,.pdf,.xls,.xlsx,.csv,.html,.htm,.txt,.md,.mp4"
                onChange={(event) => void onUpload(event)}
              />
            </label>
            <button className="lib-icon" onClick={() => { void loadMaterials(); void loadHealth() }} aria-label={text('刷新', 'Refresh')}>
              <RefreshCw size={14} />
            </button>
          </div>
          <div className="lib-url-row">
            <Link2 size={13} />
            <input
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder={text('粘贴网页 URL，抓取正文入库…', 'Paste a web URL to ingest its article text…')}
              onKeyDown={(event) => { if (event.key === 'Enter') void onImportUrl() }}
            />
            <button onClick={() => void onImportUrl()} disabled={busy === 'url' || !url.trim()}>
              {busy === 'url' ? text('抓取中…', 'Fetching…') : text('导入网页', 'Import URL')}
            </button>
          </div>

          <div className="lib-split">
            <div className="lib-list">
              {listLoading && <p className="lib-hint">{text('正在读取资料…', 'Loading materials…')}</p>}
              {!listLoading && materials.length === 0 && (
                <div className="lib-empty"><Database size={30} /><p>{text('知识库还是空的，先上传资料或导入网页。', 'Knowledge base is empty. Upload a file or import a URL.')}</p></div>
              )}
              {materials.map((item) => {
                const label = STATUS_LABELS[item.status] ?? { zh: item.status, en: item.status }
                return (
                  <button
                    className={`lib-item ${selected?.id === item.id ? 'selected' : ''}`}
                    key={item.id}
                    onClick={() => void openDetail(item.id)}
                  >
                    <span className={`lib-status ${item.status}`} />
                    <span className="lib-item-main">
                      <strong>{item.title}</strong>
                      <small>
                        {item.source_type} · {item.category ?? text('未分类', 'Uncategorized')} · {item.chunk_count} {text('块', 'chunks')}
                        {item.chapter_count ? ` · ${item.chapter_count} ${text('章节', 'chapters')}` : ''}
                      </small>
                      {item.summary && <p>{item.summary}</p>}
                      {item.keywords.length > 0 && (
                        <span className="lib-keywords">{item.keywords.slice(0, 6).map((keyword) => <i key={keyword}>{keyword}</i>)}</span>
                      )}
                    </span>
                    <span className="lib-item-side">
                      <em className={item.status}>{zh ? label.zh : label.en}</em>
                      <small>{formatDate(item.created_at)}</small>
                    </span>
                  </button>
                )
              })}
            </div>

            <div className="lib-detail">
              {detailLoading && <p className="lib-hint">{text('正在加载详情…', 'Loading detail…')}</p>}
              {!detailLoading && !selected && (
                <div className="lib-empty"><Layers size={30} /><p>{text('选择左侧资料，查看分块、摘要与视频章节。', 'Select a material to inspect chunks, summary and chapters.')}</p></div>
              )}
              {!detailLoading && selected && (
                <>
                  <div className="lib-detail-head">
                    <div>
                      <h3>{selected.title}</h3>
                      <small>{selected.source_name} · {formatCount(selected.char_count)} {text('字', 'chars')}</small>
                    </div>
                    <div className="lib-detail-actions">
                      <button className="lib-ghost" onClick={() => void onEnrich(selected.id)} disabled={busy === `enrich-${selected.id}`}>
                        <Wand2 size={13} />{text('重新抽取', 'Re-enrich')}
                      </button>
                      <button className="lib-danger" onClick={() => void onDelete(selected.id)} disabled={busy === `delete-${selected.id}`}>
                        <Trash2 size={13} />{text('删除', 'Delete')}
                      </button>
                    </div>
                  </div>
                  {selected.error && <p className="lib-error"><AlertCircle size={13} />{selected.error}</p>}
                  {selected.summary && <p className="lib-summary">{selected.summary}</p>}
                  <div className="lib-meta">
                    <div><span>{text('状态', 'Status')}</span><strong>{zh ? STATUS_LABELS[selected.status]?.zh ?? selected.status : STATUS_LABELS[selected.status]?.en ?? selected.status}</strong></div>
                    <div><span>{text('抽取方式', 'Enriched by')}</span><strong>{selected.enrich_mode ?? '—'}</strong></div>
                    <div><span>{text('检索块', 'Chunks')}</span><strong>{selected.chunk_count}</strong></div>
                    <div><span>{text('章节', 'Chapters')}</span><strong>{selected.chapter_count ?? selected.chapters?.length ?? 0}</strong></div>
                    <div><span>{text('时长', 'Duration')}</span><strong>{formatClock(selected.duration_sec)}</strong></div>
                    <div><span>{text('入库时间', 'Created')}</span><strong>{formatDate(selected.created_at)}</strong></div>
                  </div>
                  {selected.chapters && selected.chapters.length > 0 && (
                    <div className="lib-block">
                      <h4>{text('视频章节与知识点', 'Video chapters')}</h4>
                      <div className="lib-mini-chapters">
                        {selected.chapters.map((chapter) => (
                          <div key={chapter.id}>
                            <span>{formatClock(chapter.start_sec)}–{formatClock(chapter.end_sec)}</span>
                            <div>
                              <strong>{chapter.title}</strong>
                              {chapter.summary && <small>{chapter.summary}</small>}
                              {chapter.points.length > 0 && <em>{chapter.points.join(' · ')}</em>}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  {selected.chunks && selected.chunks.length > 0 && (
                    <div className="lib-block">
                      <h4>{text(`资料分块（${selected.chunks.length}）`, `Chunks (${selected.chunks.length})`)}</h4>
                      <div className="lib-chunks">
                        {selected.chunks.map((chunk) => (
                          <article key={chunk.id}>
                            <span>#{chunk.idx + 1}{chunk.start_sec !== null ? ` · ${formatClock(chunk.start_sec)}` : ''}</span>
                            <p>{chunk.text}</p>
                          </article>
                        ))}
                      </div>
                    </div>
                  )}
                  {(!selected.chunks || selected.chunks.length === 0) && (!selected.chapters || selected.chapters.length === 0) && (
                    <p className="lib-hint">{text('该资料没有可展示的分块或章节。', 'No chunks or chapters for this material.')}</p>
                  )}
                </>
              )}
            </div>
          </div>
        </>
      )}

      {tab === 'chapters' && (
        <>
          <div className="lib-toolbar">
            <form className="lib-search" onSubmit={(event) => { event.preventDefault(); void loadChapters(chapterCategory, chapterMaterial) }}>
              <Search size={13} />
              <input
                value={chapterCategory}
                onChange={(event) => setChapterCategory(event.target.value)}
                placeholder={text('按资料分类筛选，如：陶瓷技艺', 'Filter by category, e.g. ceramics')}
              />
              <button type="submit">{text('筛选', 'Filter')}</button>
            </form>
            <select value={chapterMaterial} onChange={(event) => { const value = Number(event.target.value); setChapterMaterial(value); void loadChapters(chapterCategory, value) }}>
              <option value={0}>{text('全部视频资料', 'All videos')}</option>
              {videoMaterials.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
            </select>
            <button className="lib-icon" onClick={() => void loadChapters()} aria-label={text('刷新', 'Refresh')}><RefreshCw size={14} /></button>
          </div>
          {chapterLoading && <p className="lib-hint">{text('正在读取章节…', 'Loading chapters…')}</p>}
          {!chapterLoading && chapters.length === 0 && (
            <div className="lib-empty"><Film size={30} /><p>{text('暂无视频章节。上传 MP4 后会自动转写并分章。', 'No chapters yet. Upload an MP4 to transcribe and split chapters.')}</p></div>
          )}
          <div className="lib-chapter-list">
            {chapters.map((chapter) => (
              <article key={chapter.id}>
                <header>
                  <span>{chapter.material_title ?? `#${chapter.material_id}`}</span>
                  <em>{formatClock(chapter.start_sec)}–{formatClock(chapter.end_sec)}</em>
                </header>
                <h4>{chapter.title}</h4>
                {chapter.summary && <p>{chapter.summary}</p>}
                {chapter.points.length > 0 && <div className="lib-keywords">{chapter.points.map((point) => <i key={point}>{point}</i>)}</div>}
                <small>{chapter.text.slice(0, 220)}{chapter.text.length > 220 ? '…' : ''}</small>
              </article>
            ))}
          </div>
        </>
      )}

      {tab === 'system' && (
        <div className="lib-system">
          {healthError && (
            <div className="lib-error"><AlertCircle size={14} />{text('后端不可用：', 'Backend unavailable: ')}{healthError}
              <button className="lib-ghost" onClick={() => void loadHealth()}>{text('重试', 'Retry')}</button>
            </div>
          )}
          {health && (
            <>
              <div className="lib-stat-grid">
                <div><strong>{formatCount(health.stats.materials)}</strong><span>{text('资料总数', 'Materials')}</span></div>
                <div><strong>{formatCount(health.stats.characters)}</strong><span>{text('总字数', 'Characters')}</span></div>
                <div><strong>{formatCount(health.stats.chunks)}</strong><span>{text('检索块', 'Chunks')}</span></div>
                <div><strong>{formatCount(health.stats.chapters)}</strong><span>{text('视频章节', 'Chapters')}</span></div>
                <div><strong>{formatCount(health.stats.pending)}</strong><span>{text('待处理', 'Pending')}</span></div>
                <div><strong>{formatCount(health.stats.questions)}</strong><span>{text('累计提问', 'Questions')}</span></div>
              </div>

              <div className="lib-system-grid">
                <div className="lib-card">
                  <h4>{text('服务状态', 'Services')}</h4>
                  <ul className="lib-service-list">
                    <li><span>{text('数据库', 'Database')}</span><strong>{health.database}</strong><em className="ok">OK</em></li>
                    <li><span>LLM</span><strong>{health.llm.configured ? health.llm.model : text('未配置（本地回退）', 'Not configured (local)')}</strong><em className={health.llm.configured ? 'ok' : 'warn'}>{health.llm.configured ? 'ON' : 'OFF'}</em></li>
                    <li><span>ASR</span><strong>{health.asr.configured ? health.asr.model : text('未配置（字幕轨回退）', 'Not configured (subtitle)')}</strong><em className={health.asr.configured ? 'ok' : 'warn'}>{health.asr.configured ? 'ON' : 'OFF'}</em></li>
                    <li><span>{text('抽取队列', 'Extract queue')}</span><strong>{health.queue}</strong><em className="ok">RUN</em></li>
                    <li><span>{text('视频队列', 'Video queue')}</span><strong>{health.videoQueue ?? 0}</strong><em className="ok">RUN</em></li>
                    <li><span>{text('服务时间', 'Server time')}</span><strong>{formatDate(health.time)}</strong></li>
                  </ul>
                </div>

                <div className="lib-card">
                  <h4>{text('资料类型分布', 'Materials by type')}</h4>
                  {health.stats.byType.length === 0 && <p className="lib-hint">{text('暂无资料。', 'No materials yet.')}</p>}
                  <div className="lib-types">
                    {health.stats.byType.map((item) => (
                      <div key={item.type}>
                        <span>{item.type}</span>
                        <i><b style={{ width: `${Math.round((item.count / maxType) * 100)}%` }} /></i>
                        <em>{item.count}</em>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="lib-card">
                <div className="lib-card-head">
                  <h4>{text('虚幻引擎渲染接入', 'Unreal Engine rendering')}</h4>
                  <button className="lib-ghost" onClick={() => void loadStream()} disabled={streamLoading}>
                    <RefreshCw size={13} />{streamLoading ? text('探测中…', 'Probing…') : text('探测', 'Probe')}
                  </button>
                </div>
                {stream ? (
                  <div className="lib-meta">
                    <div><span>renderMode</span><strong className={stream.renderMode === 'unreal' ? 'ok' : 'warn'}>{stream.renderMode}</strong></div>
                    <div><span>{text('是否可达', 'Reachable')}</span><strong>{stream.reachable ? 'YES' : 'NO'}</strong></div>
                    <div><span>{text('流名称', 'Stream')}</span><strong>{stream.streamName ?? '—'}</strong></div>
                    <div className="wide"><span>Signaling</span><strong>{stream.signalingUrl ?? '—'}</strong></div>
                    <div><span>App Path</span><strong>{stream.appPath ?? '—'}</strong></div>
                  </div>
                ) : (
                  <p className="lib-hint">{streamLoading ? text('正在探测 UE 流服务…', 'Probing the UE stream service…') : text('尚未探测。', 'Not probed yet.')}</p>
                )}
                <p className="lib-hint">
                  {text(
                    '后端只负责提供 Pixel Streaming 接入信息；前端尚未引入 UE 播放器库，未接入或不可达时继续使用 Three.js 渲染。',
                    'The backend only exposes Pixel Streaming info; without a UE player library the site keeps using Three.js rendering.',
                  )}
                </p>
              </div>

              <div className="lib-card">
                <div className="lib-card-head">
                  <h4>{text('最近问答记录', 'Recent questions')}</h4>
                  <button className="lib-ghost" onClick={() => void loadHistory()}><RefreshCw size={13} />{text('刷新', 'Refresh')}</button>
                </div>
                {history.length === 0 && <p className="lib-hint">{text('还没有问答记录。', 'No questions yet.')}</p>}
                <div className="lib-history">
                  {history.map((item) => (
                    <article key={item.id}>
                      <header><strong>{item.question}</strong><span>{item.mode} · {formatDate(item.created_at)}</span></header>
                      <p>{item.answer.slice(0, 180)}{item.answer.length > 180 ? '…' : ''}</p>
                    </article>
                  ))}
                </div>
              </div>
            </>
          )}
          {!health && !healthError && <p className="lib-hint">{text('正在读取系统状态…', 'Loading system status…')}</p>}
        </div>
      )}
        </div>
      </div>
    </div>
  )
}
