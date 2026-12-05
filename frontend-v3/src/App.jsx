import React, { useEffect, useRef, useState } from 'react'
import { STR } from './i18n'
import { MOCK_USERS, MOCK_LOGS } from './mock'
import { ask, login as apiLogin, listDocuments, uploadDocument, deleteDocument, isLive } from './api'
import { Toast } from './components/ui'
import Landing from './components/Landing'
import Shell from './components/Shell'
import StaffApp from './components/StaffApp'
import Documents from './components/Documents'
import People from './components/People'
import Activity from './components/Activity'

export default function App() {
  const [lang, setLang] = useState('en')
  const [user, setUser] = useState(null)
  const [page, setPage] = useState('docs')
  const [messages, setMessages] = useState([])
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(false)
  const [docs, setDocs] = useState([])
  const [users, setUsers] = useState(MOCK_USERS)
  const [logs, setLogs] = useState(MOCK_LOGS)
  const [toast, setToast] = useState(null)
  const toastTimer = useRef(null)

  const notify = (text) => {
    clearTimeout(toastTimer.current)
    setToast({ id: Date.now(), text })
    toastTimer.current = setTimeout(() => setToast(null), 3200)
  }

  // Activity entries carry both languages so switching language re-labels old entries too.
  const addLog = (status, job, key) => {
    const time = new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
    setLogs((l) => [{ id: crypto.randomUUID(), time, status, job, detail: { en: STR.en[key], ar: STR.ar[key] } }, ...l])
  }

  const t = STR[lang]

  useEffect(() => {
    document.documentElement.lang = lang
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr'
  }, [lang])

  // Only administrators load the document list.
  useEffect(() => {
    if (user?.role === 'Admin') listDocuments().then(setDocs).catch(() => setDocs([]))
  }, [user])

  const login = async (email) => {
    setUser(await apiLogin(email))
    setPage('docs')
  }

  const logout = () => {
    setUser(null)
    setMessages([])
    setDocs([])
  }

  const onAsk = async (text) => {
    setError(false)
    setMessages((m) => [...m, { id: crypto.randomUUID(), role: 'user', text }])
    setPending(true)
    try {
      const a = await ask(text, lang)
      setMessages((m) => [...m, { id: crypto.randomUUID(), role: 'bot', text: a.text, sources: a.sources }])
    } catch {
      setError(true)
    } finally {
      setPending(false)
    }
  }

  const onUpload = async (form) => {
    const doc = await uploadDocument(form)
    setDocs((d) => [doc, ...d.filter((x) => x.id !== doc.id)])
    notify(t.toastUploaded)
    addLog('Pending', doc.name, 'logUploaded')
    if (!isLive) {
      setTimeout(() => {
        setDocs((d) => d.map((x) => (x.id === doc.id ? { ...x, status: 'Indexed' } : x)))
        addLog('Indexed', doc.name, 'logIndexed')
      }, 2500)
    }
  }

  const onDelete = async (id) => {
    try {
      const doc = docs.find((x) => x.id === id)
      await deleteDocument(id)
      setDocs((d) => d.filter((x) => x.id !== id))
      notify(t.toastDeleted)
      if (doc) addLog('Deleted', doc.name, 'logDeleted')
    } catch {
      notify(t.errorGeneric) // the row stays if the server refused
    }
  }

  const toggleUser = (id) => {
    const u = users.find((x) => x.id === id)
    if (!u) return
    setUsers((list) => list.map((x) => (x.id === id ? { ...x, access: !x.access } : x)))
    notify(`${u.access ? t.toastAccessOff : t.toastAccessOn} ${lang === 'ar' ? u.nameAr : u.name}`)
  }

  if (!user) return <Landing t={t} lang={lang} setLang={setLang} onLogin={login} />

  if (user.role === 'Staff') {
    return <StaffApp t={t} lang={lang} setLang={setLang} user={user} onLogout={logout} chat={{ messages, pending, error, onAsk }} />
  }

  return (
    <Shell t={t} lang={lang} setLang={setLang} page={page} setPage={setPage} user={user} onLogout={logout}>
      <div key={page} className="page-in h-full">
        {page === 'docs' && <Documents t={t} lang={lang} docs={docs} onUpload={onUpload} onDelete={onDelete} />}
        {page === 'people' && <People t={t} lang={lang} users={users} onToggle={toggleUser} />}
        {page === 'activity' && <Activity t={t} lang={lang} logs={logs} />}
      </div>
      <Toast message={toast} />
    </Shell>
  )
}
