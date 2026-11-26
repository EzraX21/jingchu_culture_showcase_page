import { useState } from 'react'
import { Bot, Lightbulb, Navigation, Power, Sparkles, Volume2, X } from 'lucide-react'
import type { Language } from '../data'

interface SpiritProps {
  language: Language
  narrating: boolean
  onNarrate: (volume: number) => void
}

export default function Spirit({ language, narrating, onNarrate }: SpiritProps) {
  const zh = language === 'zh'
  const [open, setOpen] = useState(false)
  const [power, setPower] = useState(true)
  const [volume, setVolume] = useState(72)
  const [color, setColor] = useState('#6ce5c5')

  return (
    <div className={`spirit-widget ${open ? 'is-open' : ''}`}>
      {open && (
        <section className="spirit-panel tech-panel" aria-label={zh ? '非遗悬浮精灵控制面板' : 'Floating spirit controls'}>
          <button className="spirit-close" onClick={() => setOpen(false)} aria-label="关闭"><X size={16} /></button>
          <div className="spirit-title"><span><Sparkles size={15} /></span><div><strong>{zh ? '非遗悬浮精灵' : 'Heritage Spirit'}</strong><small>JINGCHU COMPANION · S1</small></div></div>
          <div className={`spirit-orb-wrap ${power ? 'powered' : ''}`} style={{ '--spirit-color': color } as React.CSSProperties}>
            <div className="orbit orbit-one" /><div className="orbit orbit-two" />
            <div className="spirit-orb"><Bot size={29} /><i /></div>
            <span>{power ? (zh ? '楚楚已唤醒' : 'Chuchu is awake') : (zh ? '已休眠' : 'Sleeping')}</span>
          </div>
          <div className="demo-mode"><i />{zh ? '交互演示模式 · 未连接实体硬件' : 'Interactive demo · No hardware connected'}</div>
          <div className="spirit-control"><span><Power size={15} />{zh ? '精灵唤醒' : 'Power'}</span><button className={`toggle ${power ? 'on' : ''}`} onClick={() => setPower(!power)} aria-label={zh ? '切换精灵电源' : 'Toggle power'}><i /></button></div>
          <div className="spirit-control volume-control"><span><Volume2 size={15} />{zh ? '讲解音量' : 'Narration volume'}</span><b>{volume}%</b></div>
          <input className="volume-range" type="range" min="0" max="100" value={volume} onChange={(event) => setVolume(Number(event.target.value))} disabled={!power} aria-label={zh ? '讲解音量' : 'Volume'} />
          <div className="spirit-control"><span><Lightbulb size={15} />{zh ? '氛围光' : 'Ambient light'}</span><div className="color-options">{['#6ce5c5', '#e7bd6d', '#e98771'].map((option) => <button key={option} className={color === option ? 'selected' : ''} style={{ background: option }} onClick={() => setColor(option)} disabled={!power} aria-label={`灯光 ${option}`} />)}</div></div>
          <button className="button primary spirit-guide" disabled={!power} onClick={() => onNarrate(volume / 100)}><Navigation size={16} />{narrating ? (zh ? '正在跟随展品讲解' : 'Following exhibit') : (zh ? '跟随当前展品讲解' : 'Narrate this exhibit')}</button>
          <p className="spirit-footnote">{zh ? '实体设备将支持悬浮投影、手势交互与空间导览。' : 'The hardware concept supports floating projection, gestures and spatial guidance.'}</p>
        </section>
      )}
      <button className={`spirit-fab ${narrating ? 'speaking' : ''}`} onClick={() => setOpen(!open)} aria-label={zh ? '打开非遗悬浮精灵' : 'Open heritage spirit'}>
        <span className="fab-rings" /><Bot size={23} /><i />
        <em>{zh ? '悬浮精灵' : 'Spirit'}</em>
      </button>
    </div>
  )
}
