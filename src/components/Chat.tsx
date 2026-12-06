import { useEffect, useRef, useState } from 'react'
import { ArrowUp, Bot, Sparkles, User } from 'lucide-react'
import { api, type Citation } from '../api'
import EvidenceChain from './EvidenceChain'
import { answerKnowledge, fallbackAnswer, translations, type Language } from '../data'

interface Message {
  id: number
  role: 'assistant' | 'user'
  text: string
  citations?: Citation[]
  notice?: string
  confidence?: number
}

function formatClock(value: number | null) {
  if (value === null) return ''
  const total = Math.max(0, Math.round(value))
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

export default function Chat({
  language,
  onToast,
  variant = 'panel',
}: {
  language: Language
  onToast?: (message: string) => void
  variant?: 'panel' | 'page'
}) {
  const t = translations[language]
  const [input, setInput] = useState('')
  const [thinking, setThinking] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    setMessages([{ id: Date.now(), role: 'assistant', text: t.guideIntro }])
  }, [t.guideIntro])

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, thinking])

  const answerLocally = (question: string) => {
    const normalized = question.toLowerCase()
    let bestScore = 0
    let bestAnswer = fallbackAnswer
    answerKnowledge.forEach((item) => {
      const score = item.keywords.reduce((total, keyword) => total + (normalized.includes(keyword.toLowerCase()) ? 1 : 0), 0)
      if (score > bestScore) {
        bestScore = score
        bestAnswer = item.answers
      }
    })
    return bestAnswer[language]
  }

  const ask = async (question: string) => {
    const clean = question.trim()
    if (!clean || thinking) return
    setMessages((current) => [...current, { id: Date.now(), role: 'user', text: clean }])
    setInput('')
    setThinking(true)
    try {
      const result = await api.ask(clean, { language })
      setMessages((current) => [...current, {
        id: Date.now() + 1,
        role: 'assistant',
        text: result.answer,
        citations: result.citations,
        notice: result.notice || (result.confidence !== undefined && result.confidence < 0.25
          ? (language === 'zh' ? '检索置信度较低，请点开来源核对原文。' : 'Low retrieval confidence; check the cited source.')
          : undefined),
        confidence: result.confidence,
      }])
    } catch {
      setMessages((current) => [...current, {
        id: Date.now() + 1,
        role: 'assistant',
        text: answerLocally(clean),
        notice: language === 'zh' ? '后端暂时不可用，已回退本地文化知识库。' : 'Backend unavailable; answered from the local knowledge base.',
      }])
    } finally {
      setThinking(false)
    }
  }

  return (
    <section className={`guide-panel tech-panel ${variant === 'page' ? 'chat-page' : ''}`}>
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
            <div className="chat-message-body">
              <p>{message.text}</p>
              {message.citations && message.citations.length > 0 && (
                <div className="chat-citations">
                  {message.citations.map((citation) => (
                    citation.sourceUrl ? (
                      <a
                        key={`${citation.materialId}-${citation.chunkIndex}-${citation.index}`}
                        href={citation.sourceUrl}
                        target="_blank"
                        rel="noreferrer"
                        title={citation.snippet}
                      >
                        [{citation.index}] {citation.title}{citation.startSec !== null ? ` · ${formatClock(citation.startSec)}` : ''}
                      </a>
                    ) : (
                      <span key={`${citation.materialId}-${citation.chunkIndex}-${citation.index}`}>
                        [{citation.index}] {citation.title}{citation.startSec !== null ? ` · ${formatClock(citation.startSec)}` : ''}
                      </span>
                    )
                  ))}
                  {message.confidence !== undefined && (
                    <small className="chat-evidence">
                      {language === 'zh' ? '依据' : 'Based on'} {message.citations.length} {language === 'zh' ? '条来源' : 'sources'}
                      <i>·</i>
                      {language === 'zh' ? '置信度' : 'confidence'} {Math.round(message.confidence * 100)}%
                    </small>
                  )}
                </div>
              )}
              {message.citations && message.citations.length > 0 && onToast && (
                <EvidenceChain citations={message.citations} language={language} onToast={onToast} />
              )}
              {message.notice && <small className="chat-notice">{message.notice}</small>}
            </div>
          </div>
        ))}
        {thinking && <div className="thinking"><i /><i /><i /><span>{language === 'zh' ? '正在读取文化档案' : 'Reading cultural archive…'}</span></div>}
      </div>
      <div className="quick-questions">
        {[t.quick1, t.quick2, t.quick3].map((question) => (
          <button key={question} onClick={() => void ask(question)}>{question}<span>↗</span></button>
        ))}
      </div>
      <form className="chat-input" onSubmit={(event) => { event.preventDefault(); void ask(input) }}>
        <input value={input} onChange={(event) => setInput(event.target.value)} placeholder={t.inputHint} aria-label={t.inputHint} />
        <button type="submit" aria-label={t.ask} disabled={!input.trim() || thinking}><ArrowUp size={17} /></button>
      </form>
      <p className="guide-hint"><Sparkles size={11} />{t.guideHint}</p>
    </section>
  )
}
