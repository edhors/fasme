import React from 'react'
import { Logo, Avatar } from './ui'
import { MessageSquare } from 'lucide-react'

// Illustration only: sample text for the landing page, not real data.
const SAMPLE = {
  en: {
    text: 'The 2023 Annual Tax Report shows ==a 15% rise in operational efficiency==[1]. Most of the gain came from ==the Project Zenith tax restructuring policy, introduced in Q3==[2].',
    sources: [
      { name: 'Annual_Tax_Report_2023.pdf', excerpt: 'Operational efficiency improved 15% year on year, measured against the 2022 baseline across all three business units.' },
      { name: 'Policy_Changes_Q3.pdf', excerpt: 'Project Zenith consolidates intercompany filings and moves provisional payments to a quarterly schedule, effective Q3.' },
    ],
  },
  ar: {
    text: 'يُظهر تقرير الضرائب السنوي 2023 ==ارتفاعًا بنسبة 15% في الكفاءة التشغيلية==[1]. جاء معظم هذا الارتفاع من ==سياسة إعادة هيكلة الضرائب «مشروع زينيث» التي بدأ تطبيقها في الربع الثالث==[2].',
    sources: [
      { name: 'Annual_Tax_Report_2023.pdf', excerpt: 'تحسنت الكفاءة التشغيلية بنسبة 15% على أساس سنوي، مقارنة بخط الأساس لعام 2022 في وحدات الأعمال الثلاث.' },
      { name: 'Policy_Changes_Q3.pdf', excerpt: 'يدمج مشروع زينيث الإقرارات بين الشركات ويحوّل الدفعات المبدئية إلى جدول ربع سنوي ابتداءً من الربع الثالث.' },
    ],
  },
}

/* A static preview of the staff view, shown on the landing page. Not interactive. */
export default function Preview({ t, lang }) {
  const a = SAMPLE[lang]
  const parts = a.text.split(/(==[^=]+==\[\d+\])/g)
  return (
    <div className="grid h-full max-h-[520px] grid-cols-[13rem_1fr] overflow-hidden rounded-[28px] border border-white/70 bg-surface/95 shadow-float backdrop-blur" aria-hidden="true">
      <div className="hidden flex-col border-e border-line bg-canvas/70 p-4 sm:flex">
        <Logo className="scale-90 origin-left rtl:origin-right" />
        <div className="mt-6 flex items-center gap-2 rounded-xl bg-surface px-3 py-2 text-sm shadow-card">
          <MessageSquare className="h-4 w-4" /> {t.navAsk}
        </div>
        <div className="mt-auto flex items-center gap-2">
          <Avatar name="Omar Alfahim" />
          <span className="text-sm text-sub">Omar Alfahim</span>
        </div>
      </div>
      <div className="col-span-2 grid gap-6 p-6 text-start sm:col-span-1 md:grid-cols-[1fr_15rem]">
        <div>
          <p className="text-2xl font-light tracking-tight">{t.demoQ}</p>
          <p className="mt-4 text-[15px] leading-8 text-ink/90">
            {parts.map((p, i) => {
              const m = p.match(/^==([^=]+)==\[(\d+)\]$/)
              return m ? (
                <span key={i} className="cite">
                  {m[1]}
                  <sup className="ms-1 rounded-full bg-ink px-[5px] py-px align-[2px] text-[10px] font-semibold text-white">{m[2]}</sup>
                </span>
              ) : (
                <React.Fragment key={i}>{p}</React.Fragment>
              )
            })}
          </p>
          <div className="mt-5 flex h-11 items-center rounded-xl border border-line px-4 text-sm text-faint">{t.placeholder}</div>
        </div>
        <ul className="hidden space-y-3 md:block">
          {a.sources.map((s, i) => (
            <li key={i} className="rounded-xl border border-line bg-surface p-3 shadow-card">
              <p className="truncate text-xs font-semibold" dir="ltr">{s.name}</p>
              <p className="mt-1 line-clamp-3 text-xs leading-5 text-sub">{s.excerpt}</p>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
