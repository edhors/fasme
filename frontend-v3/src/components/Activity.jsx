import React from 'react'
import { PageHead, Status } from './ui'

const DOT = { Indexed: 'bg-ok', Pending: 'bg-warn pulse', Failed: 'bg-bad', Deleted: 'bg-faint' }

/* A timeline: the line is the passage of time, each dot is a job coloured by its result. */
export default function Activity({ t, lang, logs }) {
  return (
    <div className="h-full overflow-y-auto p-5 sm:p-10">
      <div className="mx-auto max-w-3xl">
        <PageHead title={t.activityTitle} sub={t.activitySub} />
        <ol className="relative border-s border-line">
          {logs.map((l, idx) => (
            <li key={l.id} style={{ animationDelay: `${idx * 120}ms` }} className="rise relative pb-10 ps-8 last:pb-0">
              <span className={`absolute -start-[5px] top-2 h-2.5 w-2.5 rounded-full ring-4 ring-surface ${DOT[l.status]}`} aria-hidden="true" />
              <time className="text-sm tabular-nums text-sub">{l.time}</time>
              <p className="mt-1 text-lg font-medium" dir="ltr" style={{ unicodeBidi: 'plaintext' }}>{l.job}</p>
              <p className="mt-1 text-sub">{l.detail[lang]}</p>
              <div className="mt-2"><Status status={l.status} t={t} /></div>
            </li>
          ))}
        </ol>
      </div>
    </div>
  )
}
