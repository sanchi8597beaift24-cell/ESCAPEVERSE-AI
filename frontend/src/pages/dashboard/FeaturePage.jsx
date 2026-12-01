import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Brain, History, Trophy, ChartNoAxesColumn, UserRound, Settings, ArrowRight, Lightbulb, Loader2 } from 'lucide-react'
import { getHistory, getLeaderboard, getProfile, getPuzzleHint, savePreferences } from '../../services/gameService'

const titles = {
  'ai-assistant': ['Puzzle Hint Assistant', 'Get a clue for the current puzzle without exposing its answer.'],
  history: ['Game History', 'Your saved game results and performance.'],
  achievements: ['Achievements', 'Milestones earned from your actual game activity.'],
  leaderboard: ['Leaderboard', 'Ranked by saved completed-game scores.'],
  profile: ['My Profile', 'Your account details and game statistics.'],
  settings: ['Settings', 'Manage preferences for this account.'],
}

function FeaturePage() {
  const location = useLocation()
  const pageKey = location.pathname.split('/').filter(Boolean).at(-1)
  const [profile, setProfile] = useState(null)
  const [games, setGames] = useState([])
  const [players, setPlayers] = useState([])
  const [hint, setHint] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let active = true
    const work = async () => {
      try {
        if (['profile', 'achievements', 'settings'].includes(pageKey)) {
          const result = await getProfile()
          if (active) setProfile(result)
        }
        if (pageKey === 'history' || pageKey === 'achievements') {
          const result = await getHistory()
          if (active) setGames(result.games || [])
        }
        if (pageKey === 'leaderboard') {
          const result = await getLeaderboard()
          if (active) setPlayers(result.players || [])
        }
      } catch (problem) { if (active) setError(problem.message) }
    }
    work()
    return () => { active = false }
  }, [pageKey])

  useEffect(() => {
    if (profile?.preferences) {
      document.documentElement.classList.toggle('reduce-motion', Boolean(profile.preferences.reduced_motion))
    }
  }, [profile])

  const askHint = async () => {
    let game
    try { game = JSON.parse(sessionStorage.getItem('active_game') || 'null') } catch { game = null }
    if (!game?.game_id) { setError('Start a game first. Hints are available for the active puzzle during gameplay.'); return }
    setLoading(true); setError(''); setHint('')
    try {
      const index = Number(sessionStorage.getItem('active_game_index') || 0)
      const result = await getPuzzleHint(game.game_id, index)
      setHint(result.hint)
    } catch (problem) { setError(problem.message) } finally { setLoading(false) }
  }

  const updatePreference = async (name, value) => {
    setSaving(true); setError(''); setNotice('')
    try {
      const result = await savePreferences({ [name]: value })
      setProfile((previous) => ({ ...previous, preferences: result.preferences }))
      setNotice('Preference saved.')
    } catch (problem) { setError(problem.message) } finally { setSaving(false) }
  }

  const stats = profile?.stats || {}
  const preferences = profile?.preferences || { sound: true, reduced_motion: false }
  const achievements = [
    { name: 'First Adventure', description: 'Finish or play your first saved game.', progress: Math.min(stats.games_played || 0, 1), target: 1 },
    { name: 'Puzzle Solver', description: 'Solve 10 puzzles across your games.', progress: Math.min(stats.puzzles_solved || 0, 10), target: 10 },
    { name: 'Perfect Escape', description: 'Complete every puzzle in a game.', progress: games.some((game) => game.status === 'completed') ? 1 : 0, target: 1 },
    { name: 'Century Club', description: 'Earn at least 1,000 XP.', progress: Math.min(stats.xp || 0, 1000), target: 1000 },
  ]
  const Icon = pageKey === 'ai-assistant' ? Brain : pageKey === 'history' ? History : pageKey === 'achievements' ? Trophy : pageKey === 'leaderboard' ? ChartNoAxesColumn : pageKey === 'profile' ? UserRound : Settings
  const [title, subtitle] = titles[pageKey] || ['Page', '']

  return <div><p className="text-xs font-semibold tracking-[0.25em] text-[#a28756]">ENIGMAQUEST AI</p><div className="mt-5 rounded-2xl border border-[#e9e5dc] bg-white p-7 sm:p-10"><div className="flex h-14 w-14 items-center justify-center rounded-xl bg-[#f3efe5] text-[#92784e]"><Icon size={27} /></div><h1 className="mt-6 font-serif text-4xl">{title}</h1><p className="mt-3 text-sm text-[#85837a]">{subtitle}</p>
    {error && <p className="mt-5 rounded-lg bg-amber-50 p-4 text-sm text-amber-800">{error}</p>}{notice && <p className="mt-5 rounded-lg bg-green-50 p-4 text-sm text-green-800">{notice}</p>}
    {pageKey === 'ai-assistant' && <section className="mt-8 max-w-2xl rounded-xl bg-[#faf9f6] p-6"><p className="text-sm leading-6 text-[#66655d]">Hints are created with each puzzle and saved with your game. This avoids extra model calls and gives you a useful nudge without revealing the answer.</p><button onClick={askHint} disabled={loading} className="mt-5 inline-flex items-center gap-2 rounded-lg bg-[#252720] px-5 py-3 text-sm font-semibold text-white disabled:opacity-60">{loading ? <Loader2 size={16} className="animate-spin" /> : <Lightbulb size={16} />} Get a hint for my active puzzle</button>{hint && <p className="mt-5 rounded-lg bg-[#f3efe5] p-5 text-sm leading-6 text-[#786746]">{hint}</p>}<Link to="/dashboard/gameplay" className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[#92784e]">Return to gameplay <ArrowRight size={16} /></Link></section>}
    {pageKey === 'history' && <section className="mt-8">{games.length ? <div className="space-y-3">{games.map((game) => <article key={game.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#e9e5dc] p-5"><div><h2 className="font-semibold">{game.theme}</h2><p className="mt-1 text-sm text-[#85837a]">{new Date(game.completed_at || game.created_at).toLocaleString()} · {game.difficulty} · {game.puzzles_solved}/{game.total_puzzles} solved</p><p className="mt-1 text-xs text-[#85837a]">{game.status === 'completed' ? 'Completed' : 'Time expired'} · {Math.floor((game.time_taken_seconds || 0) / 60)} min</p></div><p className="font-semibold text-[#92784e]">{game.score} XP</p></article>)}</div> : <p className="rounded-xl bg-[#faf9f6] p-6 text-sm text-[#85837a]">No saved games yet. Finish a game to see its results here.</p>}</section>}
    {pageKey === 'achievements' && <section className="mt-8 grid gap-4 sm:grid-cols-2">{achievements.map((item) => { const earned = item.progress >= item.target; const amount = item.target === 1 ? (earned ? '1 / 1' : '0 / 1') : `${item.progress} / ${item.target}`; return <article key={item.name} className="rounded-xl border border-[#e9e5dc] p-5"><div className="flex items-center justify-between"><h2 className="font-semibold">{item.name}</h2><Trophy size={18} className={earned ? 'text-[#a28756]' : 'text-[#c7c3b9]'} /></div><p className="mt-2 text-sm text-[#85837a]">{item.description}</p><p className="mt-4 text-xs font-semibold text-[#92784e]">{earned ? 'UNLOCKED' : `Progress: ${amount}`}</p><div className="mt-2 h-2 rounded-full bg-[#eeeae2]"><div className="h-full rounded-full bg-[#a28756]" style={{ width: `${Math.round(item.progress / item.target * 100)}%` }} /></div></article> })}</section>}
    {pageKey === 'leaderboard' && <section className="mt-8">{players.length ? <div className="overflow-hidden rounded-xl border border-[#e9e5dc]"><div className="grid grid-cols-[60px_1fr_100px_90px] bg-[#faf9f6] px-5 py-3 text-xs font-semibold text-[#85837a]"><span>RANK</span><span>PLAYER</span><span>SCORE</span><span>GAMES</span></div>{players.map((player, index) => <div key={`${player.name}-${index}`} className="grid grid-cols-[60px_1fr_100px_90px] border-t border-[#eeeae2] px-5 py-4 text-sm"><span>{index + 1}</span><span className="font-medium">{player.name}</span><span>{player.score} XP</span><span>{player.games}</span></div>)}</div> : <p className="rounded-xl bg-[#faf9f6] p-6 text-sm text-[#85837a]">No completed games have been recorded yet. Scores appear here after players finish games.</p>}</section>}
    {pageKey === 'profile' && <section className="mt-8 max-w-2xl"><div className="rounded-xl bg-[#faf9f6] p-6"><p className="text-xs font-semibold tracking-wider text-[#a28756]">PLAYER PROFILE</p><h2 className="mt-3 text-2xl font-semibold">{profile?.user?.name || 'Loading...'}</h2><p className="mt-2 text-sm text-[#77766d]">{profile?.user?.email || ''}</p><p className="mt-2 text-xs text-[#85837a]">Member since {profile?.user?.created_at ? new Date(profile.user.created_at).toLocaleDateString() : '—'}</p></div><div className="mt-4 grid grid-cols-2 gap-3">{[['Games played', stats.games_played], ['Games completed', stats.games_completed], ['Total XP', stats.xp], ['Level', stats.level]].map(([label, value]) => <div key={label} className="rounded-xl border border-[#e9e5dc] p-5"><p className="text-xs text-[#85837a]">{label}</p><p className="mt-2 text-2xl font-semibold">{value ?? '—'}</p></div>)}</div></section>}
    {pageKey === 'settings' && <section className="mt-8 max-w-2xl divide-y divide-[#eeeae2] rounded-xl border border-[#e9e5dc] px-5"><div className="flex items-center justify-between gap-4 py-5"><div><h2 className="text-sm font-semibold">Reduce motion</h2><p className="mt-1 text-xs text-[#85837a]">Use fewer animations across the interface.</p></div><input type="checkbox" checked={Boolean(preferences.reduced_motion)} disabled={saving} onChange={(event) => updatePreference('reduced_motion', event.target.checked)} className="h-5 w-5 accent-[#92784e]" aria-label="Reduce motion" /></div></section>}
    <Link to="/dashboard" className="mt-8 inline-flex items-center gap-2 text-sm font-semibold text-[#92784e]">Back to Dashboard <ArrowRight size={16} /></Link></div></div>
}

export default FeaturePage
