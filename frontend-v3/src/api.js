import { MOCK_DOCS, MOCK_ANSWER } from './mock'

const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
export const isLive = Boolean(BASE)

// Local calendar date (YYYY-MM-DD). toISOString() is UTC and shows yesterday after midnight in Dubai.
export const today = () => new Date().toLocaleDateString('en-CA')

const wait = (ms) => new Promise((r) => setTimeout(r, ms))

function headers(extra = {}) {
  const h = { ...extra }
  // Placeholder auth: the backend reads X-User-Id until JWT login is added.
  if (import.meta.env.VITE_USER_ID) h['X-User-Id'] = import.meta.env.VITE_USER_ID
  return h
}

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, { ...options, headers: headers(options.headers) })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.status === 204 ? null : res.json()
}

// Login. Demo rule: admin@... opens the admin console, any other email is staff.
// Replace with the backend login (JWT) and read the role from the server response.
export async function login(email) {
  await wait(600)
  const name = email.split('@')[0].replace(/[._]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
  return { email, name, role: email.toLowerCase().startsWith('admin') ? 'Admin' : 'Staff' }
}

// Chat. The backend returns { answer } only, so sources are empty in live mode.
export async function ask(message, lang) {
  if (!isLive) {
    await wait(1200)
    return { text: MOCK_ANSWER[lang].text, sources: MOCK_ANSWER[lang].sources, mockId: true }
  }
  const data = await request('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })
  return { text: data.answer, sources: [] }
}

// Documents. The backend list only has doc_id and chunks.
export async function listDocuments() {
  if (!isLive) return MOCK_DOCS
  const data = await request('/documents')
  return data.map((d) => ({ id: d.doc_id, name: d.doc_id, dept: '', status: 'Indexed', added: '', chunks: d.chunks }))
}

export async function uploadDocument({ file, docId, deptRole, projRole, clearance }) {
  if (!isLive) {
    await wait(700)
    return { id: docId, name: file.name, dept: deptRole, status: 'Pending', added: today() }
  }
  const form = new FormData()
  form.append('file', file)
  form.append('doc_id', docId)
  form.append('viewer_dept_role_id', deptRole)
  form.append('viewer_project_role_id', projRole)
  form.append('required_clearance_id', clearance)
  const d = await request('/documents', { method: 'POST', body: form })
  return { id: d.doc_id, name: file.name, dept: deptRole, status: 'Indexed', added: today(), chunks: d.chunks }
}

export async function deleteDocument(id) {
  if (!isLive) return
  await request(`/documents/${encodeURIComponent(id)}`, { method: 'DELETE' })
}
