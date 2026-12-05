import { useEffect, useRef, useState } from 'react'
import { Check, ChevronDown, Globe2 } from 'lucide-react'
import { languageOptions, type Language } from '../data'

interface LanguageMenuProps {
  language: Language
  onChange: (next: Language) => void
  /** compact：头部紧凑样式；inline：用于底栏等场景 */
  variant?: 'header' | 'inline'
  /** 展示当前语言的短标签（中 / EN）还是完整标签 */
  showShort?: boolean
}

/**
 * 统一的多语言入口：一个按钮 + 下拉菜单。
 * 页面内所有语言切换都应走这个组件，避免出现多处分散的切换点。
 */
export default function LanguageMenu({ language, onChange, variant = 'header', showShort = true }: LanguageMenuProps) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)
  const current = languageOptions.find((item) => item.id === language) ?? languageOptions[0]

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

  const select = (next: Language) => {
    setOpen(false)
    if (next !== language) onChange(next)
  }

  return (
    <div className={`language-menu ${variant}`} ref={rootRef}>
      <button
        type="button"
        className={`language-menu-trigger ${open ? 'open' : ''}`}
        onClick={() => setOpen((value) => !value)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={`切换语言 / Change language（当前：${current.label}）`}
        title={`切换语言 / Change language（当前：${current.label}）`}
      >
        <Globe2 size={15} />
        <span className="language-menu-label">{showShort ? current.short : current.label}</span>
        <ChevronDown size={13} className="language-menu-caret" />
      </button>

      {open && (
        <ul className="language-menu-list" role="listbox" aria-label="选择语言">
          {languageOptions.map((option) => (
            <li key={option.id}>
              <button
                type="button"
                role="option"
                aria-selected={option.id === language}
                className={option.id === language ? 'active' : ''}
                onClick={() => select(option.id)}
              >
                <span className="language-menu-short">{option.short}</span>
                <span className="language-menu-name">{option.label}</span>
                {option.id === language && <Check size={13} className="language-menu-check" />}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
