import React, { useEffect, useRef } from 'react'
import { X } from 'lucide-react'

/* ---------- Brand ---------- */
export function Logo({ className = '' }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <span className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-ink" aria-hidden="true">
        {/* a small office tower */}
        <svg viewBox="0 0 20 20" className="h-4.5 w-4.5" width="18" height="18" fill="none">
          <rect x="5" y="2" width="10" height="16" rx="1" fill="#fff" />
          <path d="M8 6h1.5M10.5 6H12M8 9h1.5M10.5 9H12M8 12h1.5M10.5 12H12" stroke="#0B0B0C" strokeWidth="1.2" strokeLinecap="round" />
        </svg>
      </span>
      <span className="text-[17px] font-semibold tracking-tight">FASME</span>
    </span>
  )
}

/* ---------- Primitives (shadcn-style, no extra dependency) ---------- */
const BTN = {
  primary: 'bg-ink text-white hover:bg-ink/85',
  outline: 'border border-line bg-surface text-ink hover:bg-soft',
  ghost: 'text-sub hover:bg-soft hover:text-ink',
}
export function Button({ variant = 'primary', className = '', ...props }) {
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full px-5 py-2.5 text-sm font-medium transition-all duration-200 hover:-translate-y-px active:translate-y-0 active:scale-[.97] disabled:cursor-not-allowed disabled:opacity-50 ${BTN[variant]} ${className}`}
    />
  )
}

export const Input = React.forwardRef(function Input({ className = '', ...props }, ref) {
  return (
    <input
      ref={ref}
      {...props}
      className={`h-11 w-full rounded-xl border border-line bg-surface px-3.5 text-[15px] outline-none placeholder:text-faint focus:border-ink focus:ring-4 focus:ring-ink/5 focus-visible:outline-none ${className}`}
    />
  )
})

export function Switch({ checked, onChange, label }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={onChange}
      className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${checked ? 'bg-ink' : 'bg-line'}`}
    >
      <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${checked ? 'start-[1.375rem]' : 'start-0.5'}`} />
    </button>
  )
}

const TONE = { Indexed: 'bg-ok/10 text-ok', Pending: 'bg-warn/10 text-warn', Failed: 'bg-bad/10 text-bad', Deleted: 'bg-soft text-sub' }
const DOT = { Indexed: 'bg-ok', Pending: 'bg-warn pulse', Failed: 'bg-bad', Deleted: 'bg-faint' }
export function Status({ status, t }) {
  return (
    <span className={`inline-flex items-center gap-2 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium ${TONE[status]}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${DOT[status]}`} aria-hidden="true" />
      {t[status]}
    </span>
  )
}

export function PageHead({ title, sub, children }) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-light tracking-tight sm:text-4xl">{title}</h1>
        <p className="mt-2 text-sub">{sub}</p>
      </div>
      {children}
    </div>
  )
}

export function Avatar({ name, className = '' }) {
  const letters = name.split(' ').filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase()
  return (
    <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-soft text-xs font-semibold text-ink ${className}`} aria-hidden="true">
      {letters || '?'}
    </span>
  )
}

/* Shared modal behaviour: Escape closes, focus starts in the first field, Tab stays inside,
   and focus returns to whatever opened the modal. */
const FOCUSABLE = 'input:not([type=hidden]):not(.sr-only), select, textarea, button:not([disabled]), [href], [tabindex]:not([tabindex="-1"])'
export function useModal(ref, open, onClose) {
  const closeRef = useRef(onClose)
  closeRef.current = onClose
  useEffect(() => {
    if (!open) return
    const opener = document.activeElement
    const box = ref.current
    const first = box?.querySelector('input:not(.sr-only), select, textarea') || box?.querySelector(FOCUSABLE)
    first?.focus()
    const onKey = (e) => {
      if (e.key === 'Escape') return closeRef.current()
      if (e.key !== 'Tab' || !box) return
      const items = [...box.querySelectorAll(FOCUSABLE)].filter((el) => el.offsetParent !== null || el.type === 'file')
      if (!items.length) return
      const a = items[0], z = items[items.length - 1]
      if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus() }
      else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus() }
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
      if (opener && document.contains(opener)) opener.focus()
    }
  }, [open, ref])
}

/* Centered dialog. */
export function Dialog({ open, onClose, label, children }) {
  const box = useRef(null)
  useModal(box, open, onClose)
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-ink/40 backdrop-blur-sm" onClick={onClose} aria-hidden="true" />
      <div ref={box} role="dialog" aria-modal="true" aria-label={label} className="pop relative w-full max-w-md rounded-3xl bg-surface p-8 shadow-float">
        {children}
        <button onClick={onClose} aria-label="Close" className="absolute end-4 top-4 rounded-full p-2 text-sub hover:bg-soft hover:text-ink">
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}

/* Small confirmation message at the bottom of the screen. */
export function Toast({ message }) {
  if (!message) return null
  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-6 z-[60] flex justify-center px-4" role="status" aria-live="polite">
      <div key={message.id} className="pop rounded-full bg-ink px-5 py-3 text-sm text-white shadow-float">{message.text}</div>
    </div>
  )
}
