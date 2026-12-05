import React, { useEffect, useRef, useState } from 'react'
import { STR } from './i18n'
import * as api from './api'
import { Toast } from './components/ui'
import Landing from './components/Landing'
import Shell from './components/Shell'
import StaffApp from './components/StaffApp'
import Documents from './components/Documents'
import People from './components/People'

const EMPTY = { items: [], loading: true, error: false }

export default function App() {
  const [lang, setLang] = useState('en')
  const [user, setUser] = useState(null)
  const [page, setPage] = useState('docs')
  const [messages, setMessages] = useState([])
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(false)
  const [docs, setDocs] = useState(EMPTY)
  const [users, setUsers] = useState(EMPTY)
  const [expired, setExpired] = useState(false)
  const [toast, setToast] = useState(null)
  const toastTimer = useRef(null)
  // Bumped on sign-out, so a late reply never lands in the next person's session.
  const session = useRef(0)

  const t = STR[lang]

  const notify = (text) => {
    clearTimeout(toastTimer.current)
    setToast({ id: Date.now(), text })
    toastTimer.current = setTimeout(() => setToast(null), 4000)
  }
  const notifyError = (e) => notify(e.detail || t.errorGeneric)

  const reset = () => {
    session.current += 1
    setUser(null)
    setMessages([])
    setPending(false)
    setError(false)
    setDocs(EMPTY)
    setUsers(EMPTY)
    setToast(null)
  }

  useEffect(() => {
    api.setOnUnauthorized(() => {
      reset()
      setExpired(true)
    })
  }, [])

  useEffect(() => {
    document.documentElement.lang = lang
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr'
  }, [lang])

  const load = async (fetcher, set) => {
    const current = session.current
    try {
      const items = await fetcher()
      if (current === session.current) set({ items, loading: false, error: false })
      return items
    } catch {
      if (current === session.current) set({ items: [], loading: false, error: true })
      return null
    }
  }
  const loadDocs = () => load(api.listDocuments, setDocs)
  const loadUsers = () => load(api.listUsers, setUsers)

  // Only administrators have the document and people pages.
  useEffect(() => {
    if (!user?.isAdmin) return
    loadDocs()
    loadUsers()
  }, [user])

  const login = async (userId, password) => {
    const me = await api.login(userId, password)
    setExpired(false)
    setPage('docs')
    setUser(me)
  }

  const logout = () => {
    api.logout()
    reset()
  }

  const onAsk = async (text) => {
    const current = session.current
    setError(false)
    setMessages((m) => [...m, { id: crypto.randomUUID(), role: 'user', text }])
    setPending(true)
    try {
      const a = await api.ask(text)
      if (current !== session.current) return
      setMessages((m) => [...m, { id: crypto.randomUUID(), role: 'bot', text: a.answer, sources: a.sources }])
    } catch {
      if (current === session.current) setError(true)
    } finally {
      if (current === session.current) setPending(false)
    }
  }

  // Throws on failure so the upload panel can show the reason.
  const onUpload = async (form) => {
    const doc = await api.uploadDocument(form)
    const list = await loadDocs()
    // The list only holds documents this admin may view.
    notify(list && !list.some((d) => d.id === doc.id) ? t.toastUploadedHidden : t.toastUploaded)
  }

  const onDelete = async (id) => {
    try {
      await api.deleteDocument(id)
      notify(t.toastDeleted)
      await loadDocs()
    } catch (e) {
      notifyError(e) // the row stays if the server refused
    }
  }

  const onCreateUser = async (userId, password) => {
    await api.createUser(userId, password)
    notify(`${t.toastUserCreated} ${userId}`)
    await loadUsers()
  }

  const onToggleUser = async (u) => {
    try {
      await api.setUserActive(u.id, !u.active)
      notify(`${u.active ? t.toastAccessOff : t.toastAccessOn} ${u.id}`)
      await loadUsers()
    } catch (e) {
      notifyError(e)
    }
  }

  if (!user) return <Landing t={t} lang={lang} setLang={setLang} onLogin={login} expired={expired} />

  if (!user.isAdmin) {
    return <StaffApp t={t} lang={lang} setLang={setLang} user={user} onLogout={logout} chat={{ messages, pending, error, onAsk }} />
  }

  return (
    <Shell t={t} lang={lang} setLang={setLang} page={page} setPage={setPage} user={user} onLogout={logout}>
      <div key={page} className="page-in h-full">
        {page === 'docs' && <Documents t={t} lang={lang} docs={docs} onUpload={onUpload} onDelete={onDelete} />}
        {page === 'people' && (
          <People t={t} lang={lang} users={users} selfId={user.id} onCreate={onCreateUser} onToggle={onToggleUser} onError={notifyError} onAccessChanged={loadDocs} />
        )}
      </div>
      <Toast message={toast} />
    </Shell>
  )
}
