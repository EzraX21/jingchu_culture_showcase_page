import { useEffect, useRef, useState } from 'react'
import { Check, Palette } from 'lucide-react'
import type { Language } from '../data'

export type PaletteId = 'jade' | 'lacquer' | 'bronze' | 'embroidery' | 'ink'

interface PaletteDef {
  id: PaletteId
  name: { zh: string; en: string }
  note: { zh: string; en: string }
  /** 用于色卡预览：主色 / 容器色 / 第三色 / 背景 */
  swatch: [string, string, string, string]
}

export const PALETTES: PaletteDef[] = [
  {
    id: 'jade',
    name: { zh: '玉青', en: 'Jade' },
    note: { zh: '青瓷与莲纹，默认配色', en: 'Celadon and lotus, the default' },
    swatch: ['#4fd9da', '#004f50', '#d4c08a', '#0e1514'],
  },
  {
    id: 'lacquer',
    name: { zh: '楚漆', en: 'Chu lacquer' },
    note: { zh: '朱红与黑漆的经典对比', en: 'Vermilion against black lacquer' },
    swatch: ['#ff8a65', '#6f2a12', '#d9c27a', '#160f0d'],
  },
  {
    id: 'bronze',
    name: { zh: '编钟', en: 'Bronze bell' },
    note: { zh: '青铜与铜绿的金属质感', en: 'Bronze with verdigris patina' },
    swatch: ['#e3c27a', '#54450f', '#7fd1b9', '#131410'],
  },
  {
    id: 'embroidery',
    name: { zh: '汉绣', en: 'Han embroidery' },
    note: { zh: '靛蓝与绛红的绣线', en: 'Indigo and crimson threads' },
    swatch: ['#8fb8ff', '#00418f', '#ffb3c1', '#10121a'],
  },
  {
    id: 'ink',
    name: { zh: '玄墨', en: 'Ink' },
    note: { zh: '墨黑与藤黄的金箔', en: 'Ink black with gamboge gold' },
    swatch: ['#f0c46a', '#5a4400', '#b0c4de', '#121212'],
  },
]

const STORAGE_KEY = 'jingchu-palette'

export function readPalette(): PaletteId {
  if (typeof window === 'undefined') return 'jade'
  const raw = window.localStorage.getItem(STORAGE_KEY)
  return (PALETTES.some((item) => item.id === raw) ? raw : 'jade') as PaletteId
}

interface Props {
  language: Language
  palette: PaletteId
  onChange: (next: PaletteId) => void
}

export default function PalettePicker({ language, palette, onChange }: Props) {
  const zh = language === 'zh'
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onPointerDown = (event: MouseEvent | TouchEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false)
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onPointerDown)
    document.addEventListener('touchstart', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      document.removeEventListener('touchstart', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  const current = PALETTES.find((item) => item.id === palette) ?? PALETTES[0]

  return (
    <div className="palette-picker" ref={rootRef}>
      <button
        type="button"
        className={`icon-button palette-trigger ${open ? 'open' : ''}`}
        onClick={() => setOpen((value) => !value)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={zh ? `配色：${current.name.zh}` : `Palette: ${current.name.en}`}
        title={zh ? `配色：${current.name.zh}` : `Palette: ${current.name.en}`}
      >
        <Palette size={18} />
        <span className="palette-dot" style={{ background: current.swatch[0] }} />
      </button>

      {open && (
        <div className="palette-menu" role="listbox" aria-label={zh ? '选择配色' : 'Choose palette'}>
          <p className="palette-menu-title">{zh ? '配色方案' : 'Color palette'}</p>
          {PALETTES.map((item) => (
            <button
              key={item.id}
              role="option"
              aria-selected={item.id === palette}
              className={`palette-option ${item.id === palette ? 'active' : ''}`}
              onClick={() => { onChange(item.id); setOpen(false) }}
            >
              <span className="palette-swatch" aria-hidden="true">
                {item.swatch.map((color, index) => (
                  <i key={index} style={{ background: color }} />
                ))}
              </span>
              <span className="palette-text">
                <strong>{zh ? item.name.zh : item.name.en}</strong>
                <small>{zh ? item.note.zh : item.note.en}</small>
              </span>
              {item.id === palette && <Check size={15} className="palette-check" />}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
