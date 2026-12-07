import { useRef, useState } from 'react'
import { Download, ImagePlus, LoaderCircle, ScanLine, Sparkles, X } from 'lucide-react'
import { restorationImage, type Language } from '../data'

interface RestoreProps {
  language: Language
  onClose: () => void
  embedded?: boolean
}

export default function Restore({ language, onClose, embedded = false }: RestoreProps) {
  const zh = language === 'zh'
  const [source, setSource] = useState(restorationImage)
  const [position, setPosition] = useState(56)
  const [exporting, setExporting] = useState(false)
  const [notice, setNotice] = useState('')
  const inputRef = useRef<HTMLInputElement>(null)

  const upload = (file?: File) => {
    if (!file || !file.type.startsWith('image/')) return
    const reader = new FileReader()
    reader.onload = () => {
      setSource(String(reader.result))
      setNotice(zh ? '影像已载入，可拖动滑杆查看演示效果' : 'Image loaded. Drag to compare the demo result.')
    }
    reader.readAsDataURL(file)
  }

  const exportImage = async () => {
    setExporting(true)
    setNotice('')
    try {
      const image = new Image()
      image.src = source
      await image.decode()
      const scale = Math.min(1, 1800 / image.naturalWidth)
      const canvas = document.createElement('canvas')
      canvas.width = Math.round(image.naturalWidth * scale)
      canvas.height = Math.round(image.naturalHeight * scale)
      const context = canvas.getContext('2d')
      if (!context) throw new Error('Canvas unavailable')
      context.filter = 'brightness(1.05) contrast(1.08) saturate(1.12)'
      context.drawImage(image, 0, 0, canvas.width, canvas.height)
      const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'))
      if (!blob) throw new Error('Export failed')
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `jingchu-restored-${Date.now()}.png`
      link.click()
      URL.revokeObjectURL(url)
      setNotice(zh ? '修复演示图已导出' : 'Restored demo image exported.')
    } catch {
      setNotice(zh ? '导出失败，请换一张图片重试。' : 'Export failed. Please try another image.')
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className={embedded ? 'restore-embedded' : 'modal-backdrop'} onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <section className={embedded ? 'restore-page' : 'modal restore-modal'} role="dialog" aria-modal="true" aria-label={zh ? 'AI 影像修复' : 'AI restoration'}>
        <button className="modal-close" onClick={onClose} aria-label="关闭"><X size={19} /></button>
        <div className="modal-eyebrow"><ScanLine size={15} />AI VISION RESTORATION</div>
        <h2>{zh ? '让旧时光，重新清晰可见' : 'Bring memories back into focus'}</h2>
        <p className="modal-lead">{zh ? '智能去噪 · 划痕淡化 · 色彩优化。当前为前端效果演示，不会上传你的图片。' : 'Local demo for denoising, scratch reduction and color enhancement. Your image stays on this device.'}</p>
        <div className="restore-workspace">
          <div className="comparison" style={{ '--position': `${position}%` } as React.CSSProperties}>
            <img className="compare-image before" src={source} alt={zh ? '修复前模拟效果' : 'Before restoration'} />
            <div className="scratch-layer" />
            <div className="after-wrap"><img className="compare-image after" src={source} alt={zh ? '修复后模拟效果' : 'After restoration'} /></div>
            <span className="compare-label after-label">{zh ? '修复前 · 模拟' : 'BEFORE · DEMO'}</span>
            <span className="compare-label before-label">{zh ? '修复后 · 演示' : 'AFTER · DEMO'}</span>
            <div className="compare-line"><span><ScanLine size={17} /></span></div>
            <input type="range" min="5" max="95" value={position} onChange={(event) => setPosition(Number(event.target.value))} aria-label={zh ? '拖动比较修复前后' : 'Compare before and after'} />
          </div>
          <aside className="restore-settings">
            <span className="setting-kicker">RESTORATION MODEL</span>
            <h3>荆楚影像修复 · V2.4</h3>
            {[zh ? '灰度与褪色补偿' : 'Fade compensation', zh ? '细微划痕智能淡化' : 'Scratch reduction', zh ? '传统色彩智能增强' : 'Color enhancement'].map((label, index) => (
              <div className="process-row" key={label}><span>0{index + 1}</span><p>{label}</p><i>✓</i></div>
            ))}
            <div className="demo-notice"><Sparkles size={15} /><p>{zh ? '这是交互原型：修复效果由浏览器滤镜模拟，不代表真实 AI 修复结果。' : 'Prototype only: browser filters simulate restoration and are not a real AI result.'}</p></div>
          </aside>
        </div>
        <div className="restore-actions">
          <input ref={inputRef} type="file" accept="image/*" hidden onChange={(event) => upload(event.target.files?.[0])} />
          <button className="button secondary" onClick={() => inputRef.current?.click()}><ImagePlus size={17} />{zh ? '上传我的旧影像' : 'Upload image'}</button>
          <button className="button primary" onClick={exportImage} disabled={exporting}>{exporting ? <LoaderCircle className="spin" size={17} /> : <Download size={17} />}{zh ? '导出演示结果' : 'Export demo'}</button>
        </div>
        {notice && <p className="action-notice">{notice}</p>}
      </section>
    </div>
  )
}
