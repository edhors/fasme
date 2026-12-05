const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

// Held in memory only: reloading the page signs the user out.
let token = null
let onUnauthorized = () => {}
export const setOnUnauthorized = (fn) => { onUnauthorized = fn }

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail || `Request failed (${status})`)
    this.status = status // 0 when the server could not be reached
    this.detail = detail
  }
}

async function request(path, { json, headers = {}, ...options } = {}) {
  const sent = token
  if (sent) headers.Authorization = `Bearer ${sent}`
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(json)
  }
  let res
  try {
    res = await fetch(`${BASE}${path}`, { ...options, headers })
  } catch {
    throw new ApiError(0)
  }
  if (!res.ok) {
    const detail = await res.json().then((b) => b.detail).catch(() => null)
    // Only the current session's token can end the session (not a login attempt or a late reply).
    if (res.status === 401 && sent && sent === token) {
      token = null
      onUnauthorized()
    }
    throw new ApiError(res.status, Array.isArray(detail) ? detail.map((d) => d.msg).join('. ') : detail)
  }
  return res.status === 204 ? null : res.json()
}

// ---- session ----
export async function login(userId, password) {
  const { access_token } = await request('/auth/login', { method: 'POST', json: { user_id: userId, password } })
  token = access_token
  try {
    const me = await request('/auth/me')
    return { id: me.user_id, isAdmin: me.is_admin }
  } catch (e) {
    token = null
    throw e
  }
}

export async function logout() {
  const done = request('/auth/logout', { method: 'POST' }) // reads the token before it is cleared
  token = null
  await done.catch(() => {}) // signed out locally either way; the token also expires on its own
}

// ---- chat ----
export const ask = (message) => request('/chat', { method: 'POST', json: { message } })

// ---- documents ----
const toDoc = (d) => ({ id: d.doc_id, name: d.source_name, chunks: d.chunks })

export const listDocuments = async () => (await request('/documents')).map(toDoc)

export async function uploadDocument({ file, docId, deptRole, projRole, clearance }) {
  const form = new FormData()
  form.append('file', file)
  form.append('doc_id', docId)
  form.append('viewer_dept_role_id', deptRole)
  form.append('viewer_project_role_id', projRole)
  form.append('required_clearance_id', clearance)
  return toDoc(await request('/documents', { method: 'POST', body: form }))
}

export const deleteDocument = (id) => request(`/documents/${encodeURIComponent(id)}`, { method: 'DELETE' })

// ---- people ----
// User ids may contain "/", which the backend expects as a path, so encode each segment.
const userPath = (id) => id.split('/').map(encodeURIComponent).join('/')

export const listUsers = async () => (await request('/users')).map((u) => ({ id: u.user_id, active: u.is_active }))
export const createUser = (userId, password) => request('/users', { method: 'POST', json: { user_id: userId, password } })
export const setUserActive = (id, active) => request(`/users/${userPath(id)}`, { method: 'PATCH', json: { is_active: active } })
export const getMemberships = (id) => request(`/permissions/users/${userPath(id)}`)

// kind is 'role' or 'clearance'
export const setMembership = (kind, id, userId, member) =>
  request(`/permissions/${kind}-members`, {
    method: member ? 'POST' : 'DELETE',
    json: [{ [`${kind}_id`]: id, user_id: userId }],
  })
