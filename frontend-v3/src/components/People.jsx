import React, { useState } from 'react'
import { PageHead, Switch, Avatar } from './ui'

export default function People({ t, lang, users, onToggle }) {
  const [q, setQ] = useState('')
  const ar = lang === 'ar'
  const rows = users.filter((u) => `${u.name} ${u.nameAr} ${u.email} ${u.group} ${u.groupAr}`.toLowerCase().includes(q.trim().toLowerCase()))

  return (
    <div className="h-full overflow-y-auto p-5 sm:p-10">
      <div className="mx-auto max-w-5xl">
        <PageHead title={t.peopleTitle} sub={t.peopleSub} />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={t.filterPeople}
          aria-label={t.filterPeople}
          className="mb-4 h-11 w-full max-w-xs rounded-xl border border-line bg-surface px-3.5 outline-none placeholder:text-faint focus:border-ink focus:ring-4 focus:ring-ink/5"
        />
        <div className="overflow-x-auto rounded-2xl border border-line bg-surface">
          <table className="w-full sm:min-w-[36rem]">
            <thead>
              <tr className="border-b border-line bg-canvas/60 text-sm text-sub">
                <th className="px-3 py-3 sm:px-4 text-start font-medium">{t.colPerson}</th>
                <th className="hidden px-3 py-3 sm:px-4 text-start font-medium sm:table-cell">{t.colGroup}</th>
                <th className="hidden px-3 py-3 sm:px-4 text-start font-medium md:table-cell">{t.colActive}</th>
                <th className="px-3 py-3 sm:px-4 text-start font-medium">{t.colAccess2}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((u, idx) => (
                <tr key={u.id} style={{ animationDelay: `${idx * 70}ms` }} className="rise hover:bg-canvas/70">
                  <td className="px-3 py-3.5 sm:px-4">
                    <div className="flex items-center gap-3">
                      <Avatar name={u.name} />
                      <div>
                        <p className="font-medium">{ar ? u.nameAr : u.name}</p>
                        <p className="break-all text-sm text-sub" dir="ltr" style={{ unicodeBidi: 'plaintext' }}>{u.email}</p>
                      </div>
                    </div>
                  </td>
                  <td className="hidden px-3 py-3.5 sm:px-4 text-sub sm:table-cell">{ar ? u.groupAr : u.group}</td>
                  <td className="hidden px-3 py-3.5 sm:px-4 text-sub md:table-cell">{ar ? u.activeAr : u.active}</td>
                  <td className="px-3 py-3.5 sm:px-4">
                    <Switch checked={u.access} onChange={() => onToggle(u.id)} label={`${t.colAccess2}: ${ar ? u.nameAr : u.name}`} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length === 0 && <p className="p-6 text-sub">{t.emptyPeople}</p>}
        </div>
      </div>
    </div>
  )
}
