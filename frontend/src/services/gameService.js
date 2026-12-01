const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

async function api(path, options = {}, timeoutMs = 20000) {
  const requestStarted = performance.now()
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  const token = localStorage.getItem('access_token')
  try {
    const fetchStarted = performance.now()
    const response = await fetch(`${API_URL}${path}`, {
      ...options,
      signal: options.signal ? AbortSignal.any([controller.signal, options.signal]) : controller.signal,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    })
    const responseReceived = performance.now()
    const parseStarted = performance.now()
    const data = await response.json().catch(() => ({}))
    console.debug('[api.timing]', {
      path,
      status: response.status,
      network_ms: Math.round(responseReceived - fetchStarted),
      body_parse_ms: Math.round(performance.now() - parseStarted),
      total_ms: Math.round(performance.now() - requestStarted),
    })
    if (response.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('user')
    }
    if (!response.ok) throw new Error(data.detail || `Request failed (${response.status}).`)
    return data
  } catch (error) {
    console.debug('[api.timing.failure]', {
      path,
      error_name: error.name,
      total_ms: Math.round(performance.now() - requestStarted),
    })
    if (error.name === 'AbortError') {
      if (options.signal?.aborted) throw new Error('Puzzle generation was canceled.', { cause: error })
      throw new Error('The request took too long. Check that the backend and AI service are running, then try again.', { cause: error })
    }
    if (error instanceof TypeError) throw new Error('Cannot reach the backend. Start the backend and check its connection.', { cause: error })
    throw error
  } finally {
    clearTimeout(timeout)
  }
}

export async function generateGame({ theme, difficulty, count, signal }) {
  return api('/api/game/generate', {
    method: 'POST',
    body: JSON.stringify({ theme, difficulty, count }),
    signal,
  }, 600000)
}

export function completeGame(summary) {
  return api('/api/game/complete', { method: 'POST', body: JSON.stringify(summary) })
}

export function submitAnswer(gameId, puzzleIndex, answer) {
  const payload = { game_id: gameId, puzzle_index: puzzleIndex, answer }
  console.debug('[game.answer.request]', payload)
  return api('/api/game/answer', {
    method: 'POST',
    body: JSON.stringify(payload),
  }).then((result) => {
    console.debug('[game.answer.response]', { game_id: gameId, puzzle_index: puzzleIndex, result })
    return result
  })
}

export function getProfile() { return api('/api/me') }
export function getHistory() { return api('/api/games/history') }
export function getLeaderboard() { return api('/api/leaderboard') }
export function savePreferences(preferences) {
  return api('/api/me/preferences', { method: 'PUT', body: JSON.stringify(preferences) })
}
export function getPuzzleHint(gameId, puzzleIndex) {
  return api('/api/game/hint', { method: 'POST', body: JSON.stringify({ game_id: gameId, puzzle_index: puzzleIndex }) })
}
