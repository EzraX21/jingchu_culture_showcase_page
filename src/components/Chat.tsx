import { useEffect, useRef, useState } from 'react'
import { ArrowUp, Bot, Sparkles, User } from 'lucide-react'
import { answerKnowledge, fallbackAnswer, translations, type Language } from '../data'

interface Message {
  id: number
  role: 'assistant' | 'user'
  text: string
}

export default function Chat({ language }: { language: Language }) {
  const t = translations[language]
  const [input, setInput] = useState('')
  const [thinking, setThinking] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const listRef = useRef<HTMLDivElement>(null)
  const timerRef = useRef<number | null>(null)

  useEffect(() => {
    setMessages([{ id: Date.now(), role: 'assistant', text: t.guideIntro }])
  }, [t.guideIntro])

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, thinking])

  useEffect(() => () => {
    if (timerRef.current) window.clearTimeout(timerRef.current)
  }, [])

  const ask = (question: string) => {
    const clean = question.trim()
    if (!clean || thinking) return
    setMessages((current) => [...current, { id: Date.now(), role: 'user', text: clean }])
    setInput('')
    setThinking(true)
    const normalized = clean.toLowerCase()
    let bestScore = 0
    let bestAnswers = fallbackAnswer
    answerKnowledge.forEach((item) => {
      const score = item.keywords.reduce((total, keyword) => total + (normalized.includes(keyword.toLowerCase()) ? 1 : 0), 0)
      if (score > bestScore) {
        bestScore = score
        bestAnswers = item.answers
      }
    })
    timerRef.current = window.setTimeout(() => {
      setMessages((current) => [...current, { id: Date.now() + 1, role: 'assistant', text: bestAnswers[language] }])
      setThinking(false)
    }, 520)
  }

  return (
    <section className="guide-panel tech-panel">
      <div className="panel-heading">
        <span className="diamond-icon" />
        <h2>{t.guide}</h2>
      </div>
      <div className="guide-profile">
        <div className="guide-avatar"><Bot size={23} /></div>
        <div><strong>楚楚 CHUCHU</strong><span><i />{t.guideStatus}</span></div>
        <Sparkles size={16} />
      </div>
      <div className="chat-messages" ref={listRef} aria-live="polite">
        {messages.slice(-4).map((message) => (
          <div className={`chat-message ${message.role}`} key={message.id}>
            <span className="message-avatar">{message.role === 'assistant' ? <Bot size={13} /> : <User size={13} />}</span>
            <p>{message.text}</p>
          </div>
        ))}
        {thinking && <div className="thinking"><i /><i /><i /><span>{language === 'zh' ? '正在读取文化档案' : 'Reading cultural archive…'}</span></div>}
      </div>
      <div className="quick-questions">
        {[t.quick1, t.quick2, t.quick3].map((question) => (
          <button key={question} onClick={() => ask(question)}>{question}<span>↗</span></button>
        ))}
      </div>
      <form className="chat-input" onSubmit={(event) => { event.preventDefault(); ask(input) }}>
        <input value={input} onChange={(event) => setInput(event.target.value)} placeholder={t.inputHint} aria-label={t.inputHint} />
        <button type="submit" aria-label={t.ask} disabled={!input.trim() || thinking}><ArrowUp size={17} /></button>
      </form>
      <p className="guide-hint"><Sparkles size={11} />{t.guideHint}</p>
    </section>
  )
}
