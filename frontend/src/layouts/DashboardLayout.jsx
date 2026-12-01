
import { NavLink, Outlet, Link, useNavigate } from 'react-router-dom'
import {
  Compass, LayoutDashboard, DoorOpen, Gamepad2,
  Brain, History, Trophy, ChartNoAxesColumn,
  UserRound, Settings, LogOut, Menu, X
} from 'lucide-react'
import { useState } from 'react'

const navigation = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard, end: true },
  { label: 'Explore Rooms', path: '/dashboard/explore', icon: DoorOpen },
  { label: 'New Game', path: '/dashboard/new-game', icon: Gamepad2 },
  { label: 'Gameplay', path: '/dashboard/gameplay', icon: Compass },
  { label: 'AI Hint Assistant', path: '/dashboard/ai-assistant', icon: Brain },
  { label: 'Game History', path: '/dashboard/history', icon: History },
  { label: 'Achievements', path: '/dashboard/achievements', icon: Trophy },
  { label: 'Leaderboard', path: '/dashboard/leaderboard', icon: ChartNoAxesColumn },
  { label: 'My Profile', path: '/dashboard/profile', icon: UserRound },
  { label: 'Settings', path: '/dashboard/settings', icon: Settings },
]

function DashboardLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const navigate = useNavigate()
  const user = (() => { try { return JSON.parse(localStorage.getItem('user') || 'null') } catch { return null } })()

  const logout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('user')
    sessionStorage.removeItem('active_game')
    sessionStorage.removeItem('active_game_index')
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen bg-[#faf9f6] text-[#252720]">
      <header className="fixed inset-x-0 top-0 z-40 flex h-[70px] items-center justify-between border-b border-[#e9e5dc] bg-white px-5 md:hidden">
        <Link to="/dashboard" className="flex items-center gap-2 font-semibold tracking-wide">
          <Compass size={23} className="text-[#a28756]" />
          ENIGMAQUEST
        </Link>
        <button onClick={() => setMenuOpen(!menuOpen)} className="rounded-lg p-2 hover:bg-[#f6f3ec]" aria-label="Toggle menu">
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </header>

      <aside className={`fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col border-r border-[#e9e5dc] bg-white transition-transform duration-300 md:translate-x-0 ${menuOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-[78px] items-center gap-3 border-b border-[#e9e5dc] px-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#252720] text-[#f5e9cb]">
            <Compass size={22} />
          </div>
          <div>
            <p className="text-sm font-bold tracking-wider">ENIGMAQUEST</p>
            <p className="mt-0.5 text-[10px] tracking-[0.2em] text-[#a28756]">ARTIFICIAL INTELLIGENCE</p>
          </div>
        </div>

        <div className="px-4 py-6">
          <p className="mb-3 px-3 text-[10px] font-semibold tracking-[0.2em] text-[#a29d91]">MAIN MENU</p>
          <nav className="space-y-1">
            {navigation.map(({ label, path, icon: Icon, end }) => (
              <NavLink
                key={path}
                to={path}
                end={end}
                onClick={() => setMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-3 text-[13px] transition ${
                    isActive
                      ? 'bg-[#f3efe5] font-semibold text-[#92784e]'
                      : 'text-[#77766d] hover:bg-[#faf9f6] hover:text-[#252720]'
                  }`
                }
              >
                <Icon size={18} />
                {label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="mt-auto border-t border-[#e9e5dc] p-4">
          <div className="mb-4 rounded-xl bg-[#f6f3ec] p-4">
            <p className="text-xs font-semibold">{user?.name || 'Ready to explore?'}</p>
            <p className="mt-1 text-[11px] leading-5 text-[#85837a]">{user?.email || 'A new mystery is waiting for you.'}</p>
          </div>
          <button onClick={logout} className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-sm text-[#77766d] hover:bg-[#faf9f6]">
            <LogOut size={18} /> Log out
          </button>
        </div>
      </aside>

      {menuOpen && (
        <button
          className="fixed inset-0 z-40 bg-black/30 md:hidden"
          onClick={() => setMenuOpen(false)}
          aria-label="Close menu"
        />
      )}

      <div className="min-h-screen pt-[70px] md:pl-[260px] md:pt-0">
        <main className="mx-auto max-w-[1500px] p-5 md:p-10">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default DashboardLayout
