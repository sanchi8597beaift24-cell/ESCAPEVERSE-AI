import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Play, Sparkles, Trophy, Target, Brain, ArrowRight, Clock3, DoorOpen } from 'lucide-react'
import { getHistory, getProfile } from '../../services/gameService'

function Dashboard() {
  const [profile, setProfile] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([getProfile(), getHistory()]).then(([me, recent]) => {
      if (active) { setProfile(me); setHistory(recent.games || []) }
    }).catch((problem) => { if (active) setError(problem.message) })
    return () => { active = false }
  }, [])

  const stats = profile?.stats || {}
  const cards = [
    { label: 'Games Played', value: stats.games_played ?? '—', icon: Play },
    { label: 'Total XP', value: stats.xp ?? '—', icon: Sparkles },
    { label: 'Puzzles Solved', value: stats.puzzles_solved ?? '—', icon: Trophy },
    { label: 'Current Level', value: stats.level ?? '—', icon: Target },
  ]

  return (
    <div>
      <section className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center"><div><p className="text-xs font-semibold tracking-[0.25em] text-[#a28756]">YOUR ADVENTURE BEGINS</p><h1 className="mt-3 font-serif text-4xl">Welcome back, {profile?.user?.name?.split(' ')[0] || 'Explorer'}.</h1><p className="mt-3 text-sm text-[#85837a]">Your next mystery is waiting to be solved.</p></div><Link to="/dashboard/new-game" className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#252720] px-6 py-3.5 text-sm font-semibold text-white hover:bg-[#44463c]"><Play size={17} /> Start New Game</Link></section>
      {error && <p className="mt-5 rounded-lg bg-amber-50 p-4 text-sm text-amber-800">Could not load live dashboard data: {error}</p>}
      <section className="mt-9 grid grid-cols-2 gap-4 xl:grid-cols-4">{cards.map(({ label, value, icon: Icon }) => <div key={label} className="rounded-xl border border-[#e9e5dc] bg-white p-5"><div className="flex items-center justify-between"><p className="text-xs text-[#85837a]">{label}</p><Icon size={19} className="text-[#a28756]" /></div><h2 className="mt-4 text-3xl font-semibold">{value}</h2></div>)}</section>
      <section className="mt-8 grid gap-5 xl:grid-cols-3"><div className="rounded-2xl bg-[#252720] p-8 text-white xl:col-span-2"><div className="flex items-center gap-2 text-[#d9c69d]"><Sparkles size={18} /><span className="text-xs font-semibold tracking-[0.2em]">YOUR NEXT CHALLENGE</span></div><h2 className="mt-5 max-w-lg font-serif text-3xl leading-snug sm:text-4xl">Think deeper. Follow the clues. Escape the unknown.</h2><p className="mt-4 max-w-md text-sm leading-6 text-[#c4c2b8]">Choose a room and generate a fresh AI puzzle set for your next adventure.</p><Link to="/dashboard/explore" className="mt-7 inline-flex items-center gap-2 rounded-lg bg-[#e9dfc8] px-5 py-3 text-sm font-semibold text-[#252720] hover:bg-white">Explore Rooms <ArrowRight size={16} /></Link></div><div className="rounded-2xl border border-[#e9e5dc] bg-white p-7"><Brain size={23} className="text-[#a28756]" /><h3 className="mt-4 font-semibold">AI Hint Assistant</h3><p className="mt-3 text-sm leading-6 text-[#85837a]">Get the saved, puzzle-specific hint while you play without starting another AI request.</p><Link to="/dashboard/ai-assistant" className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-[#92784e]">Open assistant <ArrowRight size={16} /></Link></div></section>
      <section className="mt-9 grid gap-5 md:grid-cols-2"><div className="rounded-xl border border-[#e9e5dc] bg-white p-6"><div className="flex items-center justify-between"><h3 className="font-semibold">Recent Adventures</h3><Link to="/dashboard/history" className="text-sm font-semibold text-[#92784e]">View all</Link></div>{history.length ? <div className="mt-4 divide-y divide-[#eeeae2]">{history.slice(0, 4).map((game) => <div key={game.id} className="flex items-center justify-between gap-4 py-3 text-sm"><div><p className="font-medium">{game.theme}</p><p className="mt-1 text-xs text-[#85837a]">{game.difficulty} · {game.puzzles_solved}/{game.total_puzzles} solved</p></div><span className="font-semibold text-[#92784e]">{game.score} XP</span></div>)}</div> : <p className="mt-4 text-sm text-[#85837a]">Your completed games will appear here.</p>}</div><Link to="/dashboard/achievements" className="flex items-center gap-4 rounded-xl border border-[#e9e5dc] bg-white p-6 transition hover:shadow-sm"><div className="rounded-xl bg-[#f6f3ec] p-3"><Trophy size={23} className="text-[#a28756]" /></div><div className="flex-1"><h3 className="font-semibold">Your Achievements</h3><p className="mt-1 text-sm text-[#85837a]">Earn badges from your saved game activity.</p></div><ArrowRight size={18} className="text-[#a28756]" /></Link></section>
      <section className="mt-9 rounded-xl border border-[#e9e5dc] bg-white p-6"><div className="flex items-center gap-3"><DoorOpen className="text-[#a28756]" /><h3 className="font-semibold">Your journey starts here</h3></div><p className="mt-2 text-sm text-[#85837a]">Games completed: {stats.games_completed ?? '—'} · XP: {stats.xp ?? '—'} · Level {stats.level ?? '—'}</p><Link to="/dashboard/history" className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-[#92784e]"><Clock3 size={16} /> See game history</Link></section>
    </div>
  )
}

export default Dashboard
