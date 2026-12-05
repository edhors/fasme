import React, { useState } from 'react'
import { Languages, Loader2 } from 'lucide-react'
import { Logo, Button, Input, Dialog } from './ui'
import Skyline from './Skyline'
import Preview from './Preview'

export default function Landing({ t, lang, setLang, onLogin, expired }) {
  const [open, setOpen] = useState(false)
  const [userId, setUserId] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setErr('')
    try {
      await onLogin(userId, password)
    } catch (x) {
      setErr(x.status === 401 ? 'badLogin' : x.status === 429 ? 'tooMany' : x.status === 0 ? 'unreachable' : 'errorGeneric')
      setBusy(false)
    }
  }

  return (
    <div
      className="sky relative flex h-full min-h-[640px] flex-col items-center overflow-x-hidden"
      onMouseMove={(e) => e.currentTarget.style.setProperty('--mx', ((e.clientX / window.innerWidth - 0.5) * 2).toFixed(3))}
    >
      <header className="relative z-20 flex w-full max-w-6xl items-center justify-between px-6 py-5">
        <Logo />
        <div className="flex items-center gap-2">
          <button onClick={() => setLang(lang === 'en' ? 'ar' : 'en')} className="inline-flex items-center gap-2 rounded-full px-3 py-2 text-sm text-sub hover:bg-black/5 hover:text-ink">
            <Languages className="h-4 w-4" aria-hidden="true" />
            {t.langSwitch}
          </button>
          <Button onClick={() => setOpen(true)}>{t.signIn}</Button>
        </div>
      </header>

      <div className="relative z-20 mt-[clamp(1rem,4vh,3.5rem)] shrink-0 px-6 text-center">
        <h1 className="mx-auto max-w-6xl text-[clamp(2.5rem,min(6.4vw,9.5vh),5.5rem)] font-light leading-[1.02] tracking-[-0.04em] md:whitespace-nowrap">
          <span className="headline-fade fade-in block">{t.heroA}</span>
          <span className="fade-in-2 block">{t.heroB}</span>
        </h1>
        <p className="fade-in-3 mx-auto mt-[clamp(0.75rem,2.5vh,1.5rem)] max-w-xl text-[15px] leading-7 text-sub">{t.heroSub}</p>
      </div>

      {/* The product card rises between two clusters of office towers.
          The area takes whatever height is left, so the whole card fits on the first screen. */}
      <div className="relative mt-[clamp(1.25rem,4vh,2.5rem)] min-h-[300px] w-full flex-1">
        <Skyline />
        <div className="card-in absolute inset-x-0 bottom-[clamp(1rem,3vh,2rem)] top-0 z-10 mx-auto w-full max-w-[920px] px-4">
          <Preview t={t} lang={lang} />
        </div>
      </div>

      {expired && !open && <p className="absolute top-20 z-30 rounded-full bg-ink px-5 py-2 text-sm text-white" role="status">{t.sessionExpired}</p>}

      <Dialog open={open} onClose={() => setOpen(false)} label={t.loginTitle}>
        <form onSubmit={submit}>
          <Logo className="mb-6" />
          <h2 className="text-2xl font-light tracking-tight">{t.loginTitle}</h2>
          <p className="mt-1 text-sub">{t.dialogSub}</p>
          <label className="mt-6 block">
            <span className="mb-1.5 block text-sm font-medium">{t.userId}</span>
            <Input required maxLength={64} autoComplete="username" value={userId} onChange={(e) => setUserId(e.target.value)} dir="ltr" />
          </label>
          <label className="mt-4 block">
            <span className="mb-1.5 block text-sm font-medium">{t.password}</span>
            <Input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} dir="ltr" />
          </label>
          {err && <p className="mt-4 text-sm text-bad" role="alert">{t[err]}</p>}
          <Button type="submit" disabled={busy} className="mt-6 w-full py-3">
            {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            {busy ? t.signingIn : t.signIn}
          </Button>
        </form>
      </Dialog>
    </div>
  )
}
