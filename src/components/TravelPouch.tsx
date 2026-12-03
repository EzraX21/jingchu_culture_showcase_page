import { Bookmark, Copy, Download, ExternalLink, MapPin, Navigation, Sparkles, Trash2 } from 'lucide-react'
import type { FavoriteEntry } from '../api'
import type { Language } from '../data'

interface Props {
  items: FavoriteEntry[]
  language: Language
  onRemove: (kind: FavoriteEntry['kind'], id: string) => void
  onClear: () => void
  onExplore: () => void
  onToast: (message: string) => void
}

export default function TravelPouch({ items, language, onRemove, onClear, onExplore, onToast }: Props) {
  const zh = language === 'zh'

  const exportJson = () => {
    const payload = {
      exportedAt: new Date().toISOString(),
      note: zh ? '荆楚非遗行囊清单；文化坐标需在导航前核实。' : 'Jingchu heritage pouch; verify coordinates before navigating.',
      items,
    }
    const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `jingchu-pouch-${Date.now()}.json`
    link.click()
    URL.revokeObjectURL(url)
    onToast(zh ? '行囊清单已导出' : 'Pouch exported.')
  }

  const copyList = async () => {
    const text = items.map((item, index) => `${index + 1}. ${item.name}（${item.meta}）`).join('\n')
    try {
      await navigator.clipboard.writeText(text)
      onToast(zh ? '清单已复制' : 'List copied.')
    } catch {
      onToast(zh ? '浏览器未授权剪贴板，请手动复制' : 'Clipboard unavailable.')
    }
  }

  return (
    <>
      <div className="modal-eyebrow"><Bookmark size={15} />MY CULTURAL POUCH</div>
      <h2>{zh ? '我的行囊' : 'My cultural pouch'}</h2>
      <p className="modal-lead">
        {zh ? '把想继续了解的项目和想去的坐标收在一起。当前保存在本机浏览器，不上传、不追踪。' : 'Keep the records and places you want to return to. Stored locally in this browser.'}
      </p>

      {items.length === 0 ? (
        <div className="pouch-empty">
          <Sparkles size={26} />
          <p>{zh ? '行囊还是空的。去图鉴里收藏一项非遗，或在地图上收一个坐标。' : 'Your pouch is empty. Save an ICH record or a cultural site to begin.'}</p>
          <button className="button primary" onClick={onExplore}>{zh ? '去逛图鉴' : 'Explore the catalogue'}</button>
        </div>
      ) : (
        <>
          <div className="pouch-list">
            {items.map((item, index) => (
              <div className="pouch-item" key={`${item.kind}-${item.id}`}>
                <span className="pouch-index">{String(index + 1).padStart(2, '0')}</span>
                <span className={`pouch-kind ${item.kind}`}>{item.kind === 'heritage' ? (zh ? '名录' : 'ICH') : (zh ? '坐标' : 'SITE')}</span>
                <div className="pouch-copy">
                  <strong>{item.name}</strong>
                  <small>{item.meta}</small>
                </div>
                <div className="pouch-actions">
                  {item.kind === 'site' && item.lat != null && item.lng != null && (
                    <a
                      href={`https://uri.amap.com/navigation?to=${item.lng},${item.lat},${encodeURIComponent(item.name)}&mode=walk&src=jingchu&coordinate=gaode&callnative=1`}
                      target="_blank" rel="noreferrer" aria-label={zh ? '高德导航' : 'Amap route'}
                    >
                      <Navigation size={15} />
                    </a>
                  )}
                  {item.kind === 'heritage' && item.sourceUrl && (
                    <a href={item.sourceUrl} target="_blank" rel="noreferrer" aria-label={zh ? '官方来源' : 'Official source'}>
                      <ExternalLink size={15} />
                    </a>
                  )}
                  <button onClick={() => onRemove(item.kind, item.id)} aria-label={zh ? '从行囊移除' : 'Remove'}>
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="pouch-foot">
            <div><MapPin size={14} /><span>{zh ? `${items.length} 项已收藏 · 仅保存在本机` : `${items.length} saved locally`}</span></div>
            <div className="pouch-tools">
              <button className="text-button" onClick={() => void copyList()}><Copy size={14} />{zh ? '复制清单' : 'Copy list'}</button>
              <button className="text-button" onClick={exportJson}><Download size={14} />{zh ? '导出 JSON' : 'Export JSON'}</button>
              <button className="text-button danger" onClick={() => { onClear(); onToast(zh ? '行囊已清空' : 'Pouch cleared.') }}>{zh ? '清空' : 'Clear'}</button>
            </div>
          </div>
        </>
      )}
    </>
  )
}
