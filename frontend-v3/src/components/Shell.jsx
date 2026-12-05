import React from 'react'
import { Files, Users, ListChecks, Languages, LogOut } from 'lucide-react'
import { Logo, Avatar } from './ui'

const NAV = [
  { id: 'docs', icon: Files, key: 'navDocs' },
  { id: 'people', icon: Users, key: 'navPeople' },
  { id: 'activity', icon: ListChecks, key: 'navActivity' },
]

/* Admin console: a rounded workspace floating on the page, like the dashboard in the hero. */
export default function Shell({ t, lang, setLang, page, setPage, user, onLogout, children }) {
  return (
    <div className="h-full bg-canvas p-2 sm:p-3">
      <div className="flex h-full flex-col overflow-hidden rounded-[28px] border border-line bg-surface shadow-card md:flex-row">
        <aside className="flex shrink-0 flex-col border-line bg-canvas/70 md:w-64 md:border-e">
          <div className="flex items-center justify-between px-5 py-4 md:flex-col md:items-start md:gap-1 md:py-6">
            <Logo />
            <span className="text-sm text-sub md:ps-10">{t.consoleName}</span>
          </div>

          <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:pb-0" aria-label="Main">
            {NAV.map(({ id, icon: Icon, key }) => {
              const active = page === id
              return (
                <button
                  key={id}
                  onClick={() => setPage(id)}
                  aria-current={active ? 'page' : undefined}
                  className={`flex items-center gap-3 whitespace-nowrap rounded-xl px-3 py-2.5 text-sm font-medium ${
                    active ? 'bg-surface text-ink shadow-card ring-1 ring-line' : 'text-sub hover:bg-soft hover:text-ink'
                  }`}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  {t[key]}
                </button>
              )
            })}
          </nav>

          <div className="mt-auto flex items-center justify-between gap-2 border-t border-line p-3 md:flex-col md:items-stretch md:p-4">
            <button onClick={() => setLang(lang === 'en' ? 'ar' : 'en')} className="flex items-center gap-3 rounded-xl px-2 py-2 text-sm text-sub hover:bg-soft hover:text-ink">
              <Languages className="h-4 w-4" aria-hidden="true" />
              {t.langSwitch}
            </button>
            <div className="flex items-center justify-between gap-2 md:pt-1">
              <span className="flex min-w-0 items-center gap-2.5">
                <Avatar name={user.name} />
                <span className="min-w-0">
                  <p className="truncate text-sm font-medium">{user.name}</p>
                  <p className="text-xs text-sub">{t.adminRoleLabel}</p>
                </span>
              </span>
              <button onClick={onLogout} aria-label={t.signOut} className="shrink-0 rounded-full p-2 text-sub hover:bg-soft hover:text-ink">
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </aside>
        <main className="min-h-0 flex-1 overflow-hidden">{children}</main>
      </div>
    </div>
  )
}
