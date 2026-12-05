import React, { useEffect, useState } from 'react'
import { Plus, X } from 'lucide-react'
import { PageHead, Switch, Avatar, Input, Button, Dialog } from './ui'
import { getMemberships, setMembership } from '../api'
import { DEPTS, deptLabel } from '../i18n'

// SpiceDB object id alphabet; the backend rejects anything else.
export const ID_PATTERN = '[a-zA-Z0-9_\\|=\\+\\/\\-]+'

function CreateUser({ t, onClose, onCreate }) {
  const [userId, setUserId] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setErr('')
    try {
      await onCreate(userId, password)
      onClose()
    } catch (x) {
      setErr(x.detail || t.errorGeneric)
      setBusy(false)
    }
  }

  return (
    <Dialog open onClose={onClose} label={t.addUser}>
      <form onSubmit={submit}>
        <h2 className="text-2xl font-light tracking-tight">{t.addUser}</h2>
        <label className="mt-6 block">
          <span className="mb-1.5 block text-sm font-medium">{t.userId}</span>
          <Input required maxLength={64} pattern={ID_PATTERN} title={t.idRule} value={userId} onChange={(e) => setUserId(e.target.value)} autoComplete="off" dir="ltr" />
          <span className="mt-1 block text-xs text-sub">{t.idRule}</span>
        </label>
        <label className="mt-4 block">
          <span className="mb-1.5 block text-sm font-medium">{t.password}</span>
          <Input type="password" required minLength={10} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" dir="ltr" />
          <span className="mt-1 block text-xs text-sub">{t.passwordRule}</span>
        </label>
        {err && <p className="mt-4 text-sm text-bad" role="alert">{err}</p>}
        <Button type="submit" disabled={busy} className="mt-6 w-full py-3">{t.addUser}</Button>
      </form>
    </Dialog>
  )
}

/* One kind of membership: what the user has, with remove buttons, and a field to add more. */
function Grants({ t, title, items, label = (x) => x, options, busy, onSet }) {
  const [value, setValue] = useState('')
  const submit = async (e) => {
    e.preventDefault()
    if (await onSet(value.trim(), true)) setValue('')
  }
  const field = 'h-11 w-full rounded-xl border border-line bg-surface px-3 text-[15px] outline-none focus:border-ink'

  return (
    <section className="mt-5">
      <h3 className="text-sm font-medium">{title}</h3>
      <ul className="mt-2 flex flex-wrap gap-2">
        {items.map((id) => (
          <li key={id} className="inline-flex items-center gap-1 rounded-full bg-soft py-1 pe-1 ps-3 text-sm">
            {label(id)}
            <button type="button" disabled={busy} onClick={() => onSet(id, false)} aria-label={`${t.del} ${label(id)}`} className="rounded-full p-1 text-sub hover:text-bad">
              <X className="h-3.5 w-3.5" />
            </button>
          </li>
        ))}
        {items.length === 0 && <li className="text-sm text-sub">{t.none}</li>}
      </ul>
      <form onSubmit={submit} className="mt-2 flex gap-2">
        {options ? (
          <select required value={value} onChange={(e) => setValue(e.target.value)} aria-label={title} className={field}>
            <option value="" disabled>{t.chooseDept}</option>
            {options.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          </select>
        ) : (
          <input required maxLength={128} pattern={ID_PATTERN} title={t.idRule} value={value} onChange={(e) => setValue(e.target.value)} aria-label={title} dir="ltr" className={field} />
        )}
        <Button type="submit" variant="outline" disabled={busy}>{t.add}</Button>
      </form>
    </section>
  )
}

function AccessDialog({ t, lang, userId, onClose, onError, onChanged }) {
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getMemberships(userId).then(setData).catch(() => setFailed(true))
  }, [userId])

  const set = async (kind, id, member) => {
    setBusy(true)
    try {
      await setMembership(kind, id, userId, member)
      setData(await getMemberships(userId))
      onChanged()
      return true
    } catch (e) {
      onError(e)
      return false
    } finally {
      setBusy(false)
    }
  }

  const isDept = (id) => Object.hasOwn(DEPTS, id)

  return (
    <Dialog open onClose={onClose} label={t.manageAccess}>
      <div className="max-h-[70vh] overflow-y-auto p-1">
        <h2 className="text-2xl font-light tracking-tight">{t.manageAccess}</h2>
        <p className="mt-1 break-all text-sub" dir="ltr" style={{ unicodeBidi: 'plaintext' }}>{userId}</p>
        {failed && <p className="mt-4 text-sm text-bad" role="alert">{t.loadError}</p>}
        {!failed && !data && <p className="mt-4 text-sm text-sub" role="status">{t.loading}</p>}
        {data && (
          <>
            <Grants t={t} title={t.deptRole} busy={busy} items={data.roles.filter(isDept)} label={(id) => deptLabel(id, lang)}
              options={Object.keys(DEPTS).map((id) => [id, deptLabel(id, lang)])} onSet={(id, m) => set('role', id, m)} />
            <Grants t={t} title={t.projRole} busy={busy} items={data.roles.filter((id) => !isDept(id))} onSet={(id, m) => set('role', id, m)} />
            <Grants t={t} title={t.clearance} busy={busy} items={data.clearances} onSet={(id, m) => set('clearance', id, m)} />
          </>
        )}
      </div>
    </Dialog>
  )
}

export default function People({ t, lang, users, selfId, onCreate, onToggle, onError, onAccessChanged }) {
  const [q, setQ] = useState('')
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState(null)
  const rows = users.items.filter((u) => u.id.toLowerCase().includes(q.trim().toLowerCase()))

  return (
    <div className="h-full overflow-y-auto p-5 sm:p-10">
      <div className="mx-auto max-w-5xl">
        <PageHead title={t.peopleTitle} sub={t.peopleSub}>
          <Button onClick={() => setCreating(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            {t.addUser}
          </Button>
        </PageHead>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={t.filterPeople}
          aria-label={t.filterPeople}
          className="mb-4 h-11 w-full max-w-xs rounded-xl border border-line bg-surface px-3.5 outline-none placeholder:text-faint focus:border-ink focus:ring-4 focus:ring-ink/5"
        />
        <div className="overflow-x-auto rounded-2xl border border-line bg-surface">
          <table className="w-full">
            <thead>
              <tr className="border-b border-line bg-canvas/60 text-sm text-sub">
                <th className="px-3 py-3 text-start font-medium sm:px-4">{t.colPerson}</th>
                <th className="w-px px-3 py-3 sm:px-4"><span className="sr-only">{t.manageAccess}</span></th>
                <th className="w-px px-3 py-3 text-start font-medium sm:px-4">{t.colAccess2}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((u) => (
                <tr key={u.id} className="hover:bg-canvas/70">
                  <td className="px-3 py-3.5 sm:px-4">
                    <div className="flex items-center gap-3">
                      <Avatar name={u.id} />
                      <p className="break-all font-medium" dir="ltr" style={{ unicodeBidi: 'plaintext' }}>{u.id}</p>
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-3 py-3.5 sm:px-4">
                    <Button variant="outline" onClick={() => setEditing(u.id)} aria-label={`${t.manageAccess}: ${u.id}`}>{t.manageAccess}</Button>
                  </td>
                  <td className="px-3 py-3.5 sm:px-4">
                    {/* The backend refuses to deactivate your own account. */}
                    <span className={u.id === selfId ? 'pointer-events-none opacity-40' : ''}>
                      <Switch checked={u.active} onChange={() => u.id !== selfId && onToggle(u)} label={`${t.colAccess2}: ${u.id}`} />
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length === 0 && (
            <p className={`p-6 ${users.error ? 'text-bad' : 'text-sub'}`}>
              {users.loading ? t.loading : users.error ? t.loadError : t.emptyPeople}
            </p>
          )}
        </div>
      </div>
      {creating && <CreateUser t={t} onClose={() => setCreating(false)} onCreate={onCreate} />}
      {editing && <AccessDialog t={t} lang={lang} userId={editing} onClose={() => setEditing(null)} onError={onError} onChanged={onAccessChanged} />}
    </div>
  )
}
