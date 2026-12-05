import React from 'react'
import { Languages, LogOut } from 'lucide-react'
import { Logo, Avatar } from './ui'
import Ask from './Ask'

/* Staff see one thing: the assistant. No admin pages exist in this tree. */
export default function StaffApp({ t, lang, setLang, user, onLogout, chat }) {
  return (
    <div className="flex h-full flex-col bg-canvas">
      <header className="flex items-center justify-between gap-4 border-b border-line bg-surface px-5 py-3 sm:px-8">
        <Logo />
        <div className="flex items-center gap-1 sm:gap-2">
          <button onClick={() => setLang(lang === 'en' ? 'ar' : 'en')} className="inline-flex items-center gap-2 rounded-full px-3 py-2 text-sm text-sub hover:bg-soft hover:text-ink">
            <Languages className="h-4 w-4" aria-hidden="true" />
            {t.langSwitch}
          </button>
          <span className="mx-1 hidden items-center gap-2 sm:flex">
            <Avatar name={user.name} />
            <span className="text-sm">{user.name}</span>
          </span>
          <button onClick={onLogout} aria-label={t.signOut} className="rounded-full p-2 text-sub hover:bg-soft hover:text-ink">
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </header>
      <main className="min-h-0 flex-1 bg-surface">
        <Ask t={t} {...chat} />
      </main>
    </div>
  )
}
