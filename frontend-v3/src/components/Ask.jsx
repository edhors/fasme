import React, { useEffect, useRef, useState } from 'react'
import { ArrowUp } from 'lucide-react'

/* A source: the document, the section, and the passage with the matched sentence marked. */
function SourceCard({ s, n, active, t, delay = 0 }) {
  const ref = useRef(null)
  useEffect(() => {
    if (active && ref.current) ref.current.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [active])

  const i = s.hit ? s.excerpt.indexOf(s.hit) : -1
  const parts = i >= 0 ? [s.excerpt.slice(0, i), s.hit, s.excerpt.slice(i + s.hit.length)] : [s.excerpt, '', '']

  return (
    <li ref={ref} style={{ animationDelay: `${delay}ms` }} className={`slide-in rounded-2xl border bg-surface p-4 shadow-card transition-colors ${active ? 'flash border-ink' : 'border-line'}`}>
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-ink text-[11px] font-semibold text-white">{n}</span>
        <div className="min-w-0">
          <p className="break-words text-sm font-medium" dir="ltr" style={{ unicodeBidi: 'plaintext' }}>{s.name}</p>
          <p className="mt-0.5 text-xs text-sub">{t.section}: {s.section} · {Math.round(s.score * 100)}% {t.match}</p>
          <p className="mt-3 text-sm leading-6 text-ink/90" dir="auto">
            {parts[0]}
            {parts[1] && <mark className="rounded-[3px] bg-[#FFF1A8] px-0.5 text-ink">{parts[1]}</mark>}
            {parts[2]}
          </p>
        </div>
      </div>
    </li>
  )
}

function renderAnswer(text, msg, active, onCite) {
  let k = 0 // running word index, used to stagger the reveal
  return text.split(/(==[^=]+==\[\d+\])/g).map((part, i) => {
    const m = part.match(/^==([^=]+)==\[(\d+)\]$/)
    if (!m) {
      return part.split(/(\s+)/).map((w, j) =>
        w === '' || /^\s+$/.test(w) ? w : <span key={`${i}-${j}`} className="word" style={{ animationDelay: `${k++ * 28}ms` }}>{w}</span>,
      )
    }
    const n = Number(m[2])
    const on = active?.id === msg.id && active?.n === n
    return (
      <span
        key={i}
        role="button"
        tabIndex={0}
        aria-pressed={on}
        onClick={() => onCite(msg.id, n)}
        onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onCite(msg.id, n))}
        className="cite word"
        style={{ animationDelay: `${k++ * 28}ms` }}
      >
        {m[1]}
        <sup className="ms-1 rounded-full bg-ink px-[5px] py-px align-[2px] text-[10px] font-semibold text-white">{n}</sup>
      </span>
    )
  })
}

export default function Ask({ t, messages, pending, error, onAsk }) {
  const [text, setText] = useState('')
  const [active, setActive] = useState(null)
  const endRef = useRef(null)
  const boxRef = useRef(null)

  // Grow the question box with its content (up to max-h-40), shrink it back after sending.
  useEffect(() => {
    const el = boxRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${el.scrollHeight}px`
  }, [text])

  const lastWithSources = [...messages].reverse().find((m) => m.sources?.length)
  const railMsg = active ? messages.find((m) => m.id === active.id) : lastWithSources

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, pending])

  const send = (value) => {
    const q = value.trim()
    if (!q || pending) return
    setText('')
    setActive(null)
    onAsk(q)
  }

  const onKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send(text)
    }
  }

  return (
    <div className="grid h-full lg:grid-cols-[minmax(0,1fr)_24rem]">
      <div className="flex min-h-0 flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-10 sm:px-12">
          <div className="mx-auto max-w-2xl">
            {messages.length === 0 && (
              <div className="rise pt-4 sm:pt-16">
                <h1 className="text-4xl font-light tracking-tight sm:text-5xl">{t.askHeading}</h1>
                <p className="mt-3 text-sub">{t.askHint}</p>
                <ul className="mt-8 flex flex-wrap gap-2">
                  {t.suggestions.map((s) => (
                    <li key={s}>
                      <button onClick={() => send(s)} className="rounded-full border border-line bg-surface px-4 py-2 text-start text-sm hover:border-ink">{s}</button>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {messages.map((m) =>
              m.role === 'user' ? (
                <h2 key={m.id} dir="auto" className="rise mt-12 whitespace-pre-line text-start text-2xl font-light tracking-tight first:mt-0">{m.text}</h2>
              ) : (
                <div key={m.id} className="rise mt-4">
                  <p className="text-start text-[17px] leading-9" dir="auto">{renderAnswer(m.text, m, active, (id, n) => setActive({ id, n }))}</p>
                  {m.sources.length > 0 ? (
                    <ul className="mt-5 space-y-3 lg:hidden">
                      {m.sources.map((s, i) => <SourceCard key={i} s={s} n={i + 1} t={t} active={false} delay={600 + i * 120} />)}
                    </ul>
                  ) : (
                    <p className="mt-3 text-sm text-sub">{t.noSources}</p>
                  )}
                </div>
              ),
            )}

            {pending && (
              <p className="mt-10 flex items-center gap-3 text-sub" role="status">
                <span className="flex gap-1" aria-hidden="true">
                  <span className="dot h-1.5 w-1.5 rounded-full bg-ink" />
                  <span className="dot h-1.5 w-1.5 rounded-full bg-ink" />
                  <span className="dot h-1.5 w-1.5 rounded-full bg-ink" />
                </span>
                {t.thinking}
              </p>
            )}
            {error && <p className="mt-10 text-bad" role="alert">{t.errorGeneric}</p>}
            <div ref={endRef} />
          </div>
        </div>

        <form onSubmit={(e) => { e.preventDefault(); send(text) }} className="px-5 pb-6 sm:px-12">
          <div className="mx-auto flex max-w-2xl items-end gap-2 rounded-3xl border border-line bg-surface p-2 shadow-card focus-within:border-ink">
            <textarea
              ref={boxRef}
              rows={1}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={onKey}
              placeholder={t.placeholder}
              aria-label={t.placeholder}
              className="max-h-40 min-h-[2.75rem] flex-1 resize-none overflow-y-auto bg-transparent px-3 py-3 leading-6 outline-none placeholder:text-faint"
            />
            <button
              type="submit"
              disabled={!text.trim() || pending}
              aria-label={t.send}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-ink text-white hover:bg-ink/85 disabled:bg-line disabled:text-faint"
            >
              <ArrowUp className="h-5 w-5" />
            </button>
          </div>
        </form>
      </div>

      <aside className="hidden min-h-0 flex-col overflow-y-auto border-s border-line bg-canvas/60 lg:flex" aria-label={t.evidence}>
        <h2 className="flex items-baseline justify-between px-6 pb-3 pt-6">
          <span className="text-lg font-medium">{t.evidence}</span>
          {railMsg && <span className="text-sm text-sub">{railMsg.sources.length} {t.evidenceCount}</span>}
        </h2>
        {railMsg ? (
          <ul className="space-y-3 px-5 pb-6">
            {railMsg.sources.map((s, i) => (
              <SourceCard key={`${railMsg.id}-${i}`} s={s} n={i + 1} t={t} delay={500 + i * 140} active={active?.id === railMsg.id && active?.n === i + 1} />
            ))}
          </ul>
        ) : (
          <p className="px-6 text-sm leading-relaxed text-sub">{t.evidenceEmpty}</p>
        )}
      </aside>
    </div>
  )
}
