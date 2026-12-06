import { BookMarked, FileSearch, ShieldCheck, Quote } from 'lucide-react'
import Chat from './Chat'
import type { Language } from '../data'

interface Props {
  language: Language
  onToast: (message: string) => void
}

const UI = {
  zh: {
    eyebrow: 'TRUSTED ANSWERS · EVIDENCE CHAIN',
    title: '可信问答',
    lead: '每个回答都能点开「证据链」：这条结论来自哪份官方档案、什么时候核验的、原文片段是什么。需要写论文时，一键导出 APA 或 BibTeX。',
    points: [
      { icon: FileSearch, title: '检索优先', text: '先检索 145 项官方名录与已入库资料，再让模型基于片段作答，不凭记忆编造。' },
      { icon: Quote, title: '逐句可溯源', text: '回答里的 [1][2] 编号对应下方证据链，点开即可看到原文与来源链接。' },
      { icon: ShieldCheck, title: '答不上就拒答', text: '检索不到相关内容时明确说「暂未收录」，而不是编一个看似合理的答案。' },
      { icon: BookMarked, title: '可直接引用', text: '证据链支持一键导出 APA / BibTeX，附核验日期与访问日期。' },
    ],
    note: '当前大模型额度不足时会自动回退为本地检索摘录，证据链与引用导出仍可用。',
  },
  en: {
    eyebrow: 'TRUSTED ANSWERS · EVIDENCE CHAIN',
    title: 'Trusted Answers',
    lead: 'Every answer opens an evidence chain: which official record it came from, when it was verified, and the exact passage. Export APA or BibTeX when writing.',
    points: [
      { icon: FileSearch, title: 'Retrieval first', text: 'Search the 145 official records and uploaded materials before generating, so answers stay grounded.' },
      { icon: Quote, title: 'Traceable claims', text: 'The [1][2] markers map to the evidence chain with original passages and source links.' },
      { icon: ShieldCheck, title: 'Refuses when unsure', text: 'If nothing relevant is found, it says so instead of inventing a plausible answer.' },
      { icon: BookMarked, title: 'Citation ready', text: 'Export APA or BibTeX with verification and access dates.' },
    ],
    note: 'When the LLM quota is exhausted it falls back to local retrieval excerpts; the evidence chain still works.',
  },
} as const

export default function AskPage({ language, onToast }: Props) {
  const t = UI[language === 'en' ? 'en' : 'zh']
  return (
    <section className="ask-page">
      <header className="ask-head">
        <div>
          <p className="eyebrow"><span />{t.eyebrow}</p>
          <h2>{t.title}</h2>
          <p className="ask-lead">{t.lead}</p>
        </div>
      </header>

      <div className="ask-body">
        <div className="ask-chat">
          <Chat language={language} onToast={onToast} variant="page" />
        </div>
        <aside className="ask-side">
          {t.points.map((point) => {
            const Icon = point.icon
            return (
              <div className="ask-point" key={point.title}>
                <span><Icon size={16} /></span>
                <div>
                  <strong>{point.title}</strong>
                  <p>{point.text}</p>
                </div>
              </div>
            )
          })}
          <p className="ask-note">{t.note}</p>
        </aside>
      </div>
    </section>
  )
}
