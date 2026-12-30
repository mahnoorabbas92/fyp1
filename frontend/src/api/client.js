const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

let renewal = null

export function resetSession() {
  renewal = null
}

export function currentToken(token) {
  return token && renewal && token === renewal.base ? renewal.latest : token
}

export async function api(path, { method = 'GET', body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const sent = currentToken(token)
  if (sent) headers.Authorization = `Bearer ${sent}`

  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  })

  const fresh = response.headers.get('X-Session-Token')
  if (fresh && token) {
    renewal = { base: token, latest: fresh }
    localStorage.setItem('token', fresh)
  }

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const message = typeof data.detail === 'string' ? data.detail : 'Something went wrong. Please try again.'
    const error = new Error(message)
    error.status = response.status
    throw error
  }
  return data
}
