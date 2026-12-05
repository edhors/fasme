import React, { useRef, useState } from 'react'
import { Plus, Trash2, X, FileUp, Loader2 } from 'lucide-react'
import { PageHead, Input, useModal } from './ui'
import { ID_PATTERN } from './People'
import { DEPTS } from '../i18n'

function UploadPanel({ t, lang, onClose, onUpload }) {
  const panel = useRef(null)
  useModal(panel, true, onClose)
  const [file, setFile] = useState(null)
  const [docId, setDocId] = useState('')
  const [deptRole, setDeptRole] = useState('')
  const [projRole, setProjRole] = useState('')
  const [clearance, setClearance] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')

  const pick = (f) => {
    setFile(f)
    if (f && !docId) setDocId(f.name.replace(/\.[^.]+$/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-'))
  }

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setErr('')
    try {
      await onUpload({ file, docId, deptRole, projRole, clearance })
      onClose()
    } catch (x) {
      setErr(x.detail || t.errorGeneric)
      setBusy(false)
    }
  }

  
  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      <div className="absolute inset-0 bg-ink/40 backdrop-blur-sm" onClick={onClose} aria-hidden="true" />
      <form
        onSubmit={submit}
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-label={t.uploadTitle}
        className="rise relative flex h-full w-full max-w-md flex-col border-s border-line bg-surface text-ink"
      >
        <div className="flex items-start justify-between border-b border-line p-6">
          <div>
            <h2 className="text-2xl font-light tracking-tight">{t.uploadTitle}</h2>
            <p className="mt-1 text-sm text-sub">{t.uploadHint}</p>
          </div>
          <button type="button" onClick={onClose} aria-label={t.close} className="rounded-full p-2 text-sub hover:bg-soft">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          <div>
            <span className="mb-1.5 block text-sm font-medium">{t.file}</span>
            <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-dashed border-line px-4 py-5 hover:border-ink">
              <FileUp className="h-5 w-5 text-ink" aria-hidden="true" />
              <span className="text-sm" dir="auto">{file ? file.name : t.chooseFile}</span>
              <input type="file" required accept=".pdf,.docx,.txt,.md" className="sr-only" onChange={(e) => pick(e.target.files[0])} />
            </label>
          </div>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium">{t.docId}</span>
            <Input required maxLength={128} pattern={ID_PATTERN} title={t.idRule} value={docId} onChange={(e) => setDocId(e.target.value)} dir="ltr" />
          </label>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium">{t.deptRole}</span>
            <select
              required
              value={deptRole}
              onChange={(e) => setDeptRole(e.target.value)}
              className={`h-11 w-full rounded-xl border border-line bg-surface px-3 text-[15px] outline-none focus:border-ink focus:ring-4 focus:ring-ink/5 ${deptRole ? '' : 'text-faint'}`}
            >
              <option value="" disabled>{t.chooseDept}</option>
              {Object.entries(DEPTS).map(([id, l]) => <option key={id} value={id} className="text-ink">{l[lang]}</option>)}
            </select>
          </label>
          {[
            [t.projRole, projRole, setProjRole],
            [t.clearance, clearance, setClearance],
          ].map(([label, value, set]) => (
            <label key={label} className="block">
              <span className="mb-1.5 block text-sm font-medium">{label}</span>
              <Input required maxLength={128} pattern={ID_PATTERN} title={t.idRule} value={value} onChange={(e) => set(e.target.value)} dir="ltr" />
            </label>
          ))}
          {err && <p className="text-sm text-bad" role="alert">{err}</p>}
        </div>

        <div className="flex gap-3 border-t border-line p-6">
          <button type="button" onClick={onClose} className="rounded-full px-4 py-2.5 text-sm font-medium text-sub hover:bg-soft">{t.cancel}</button>
          <button
            type="submit"
            disabled={busy}
            className="flex flex-1 items-center justify-center gap-2 rounded-full bg-ink px-4 py-2.5 text-sm font-medium text-white hover:bg-ink/85 disabled:opacity-60"
          >
            {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            {busy ? t.uploading : t.uploadBtn}
          </button>
        </div>
      </form>
    </div>
  )
}

export default function Documents({ t, lang, docs, onUpload, onDelete }) {
  const filterRef = useRef(null)
  const [q, setQ] = useState('')
  const [open, setOpen] = useState(false)
  const [confirm, setConfirm] = useState(null)

  const needle = q.trim().toLowerCase()
  const rows = docs.items.filter((d) => `${d.name} ${d.id}`.toLowerCase().includes(needle))

  const confirmDelete = (id) => {
    onDelete(id)
    setConfirm(null)
    filterRef.current?.focus() // the row (and its buttons) disappear, so keep keyboard focus on the page
  }

  return (
    <div className="h-full overflow-y-auto p-5 sm:p-10">
      <div className="mx-auto max-w-5xl">
        <PageHead title={t.docsTitle} sub={t.docsSub}>
          <button onClick={() => setOpen(true)} className="inline-flex items-center gap-2 rounded-full bg-ink px-5 py-2.5 text-sm font-medium text-white hover:bg-ink/85">
            <Plus className="h-4 w-4" aria-hidden="true" />
            {t.upload}
          </button>
        </PageHead>

        <input
          ref={filterRef}
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={t.filterDocs}
          aria-label={t.filterDocs}
          className="mb-4 h-11 w-full max-w-xs rounded-xl border border-line bg-surface px-3.5 outline-none placeholder:text-faint focus:border-ink focus:ring-4 focus:ring-ink/5"
        />

        <div className="overflow-x-auto rounded-2xl border border-line bg-surface">
          <table className="w-full sm:min-w-[40rem] text-start">
            <thead>
              <tr className="border-b border-line bg-canvas/60 text-sm text-sub">
                <th className="px-3 py-3 sm:px-4 text-start font-medium">{t.colDoc}</th>
                <th className="hidden px-3 py-3 sm:px-4 text-start font-medium sm:table-cell">{t.docId}</th>
                <th className="px-3 py-3 sm:px-4 text-start font-medium">{t.colChunks}</th>
                <th className="w-px px-3 py-3 sm:px-4"><span className="sr-only">{t.del}</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((d, idx) => (
                <tr key={d.id} style={{ animationDelay: `${idx * 70}ms` }} className="rise hover:bg-canvas/70">
                  <td className="px-3 py-3.5 sm:px-4 font-medium" dir="ltr" style={{ unicodeBidi: 'plaintext' }}>
                    {/* allow line breaks after underscores so long file names wrap at word boundaries */}
                    {d.name.split('_').map((part, i, all) => <React.Fragment key={i}>{part}{i < all.length - 1 && <>_<wbr /></>}</React.Fragment>)}
                  </td>
                  <td className="hidden break-all px-3 py-3.5 sm:px-4 text-sub sm:table-cell" dir="ltr">{d.id}</td>
                  <td className="px-3 py-3.5 sm:px-4 tabular-nums text-sub">{d.chunks}</td>
                  <td className="whitespace-nowrap px-3 py-3.5 sm:px-4 text-end">
                    {confirm === d.id ? (
                      <span className="inline-flex flex-col items-end gap-0.5 text-sm" role="group" aria-label={`${t.confirmDelete} ${d.name}`}>
                        <span className="hidden pe-3 text-xs text-sub sm:block">{t.confirmDelete}</span>
                        <span className="flex gap-1">
                        <button autoFocus onClick={() => confirmDelete(d.id)} className="rounded-full px-3 py-1 font-medium text-bad hover:bg-bad/10">{t.yes}</button>
                        <button onClick={() => setConfirm(null)} className="rounded-full px-3 py-1 text-sub hover:bg-soft">{t.no}</button>
                        </span>
                      </span>
                    ) : (
                      <button onClick={() => setConfirm(d.id)} aria-label={`${t.del} ${d.name}`} className="rounded-full p-2 text-sub hover:bg-bad/10 hover:text-bad">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length === 0 && (
            <p className={`p-6 ${docs.error ? 'text-bad' : 'text-sub'}`}>
              {docs.loading ? t.loading : docs.error ? t.loadError : docs.items.length ? t.emptyDocs : t.noDocs}
            </p>
          )}
        </div>
      </div>
      {open && <UploadPanel t={t} lang={lang} onClose={() => setOpen(false)} onUpload={onUpload} />}
    </div>
  )
}
