
import { Link } from 'react-router-dom'
import {
  ArrowRight, Sparkles, LockKeyhole, Compass
} from 'lucide-react'

function LandingPage() {
  return (
    <div className="min-h-screen bg-[#faf9f6] text-[#252720]">
      <header className="sticky top-0 z-50 border-b border-[#eae7df] bg-[#faf9f6]/95 backdrop-blur-md">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5 lg:px-10">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#252720] text-[#f5e9cb]">
              <Compass size={22} />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-[0.12em]">ENIGMAQUEST</h1>
              <p className="text-[9px] tracking-[0.3em] text-[#858477]">ARTIFICIAL INTELLIGENCE</p>
            </div>
          </Link>

          <div className="hidden items-center gap-8 md:flex">
            <Link to="/" className="text-sm hover:text-[#9b8051]">Home</Link>
            <Link to="/explore" className="text-sm hover:text-[#9b8051]">Explore Rooms</Link>
            <Link to="/about-ai" className="text-sm hover:text-[#9b8051]">About AI</Link>
          </div>

          <div className="flex items-center gap-3">
            <Link to="/login" className="rounded-full border border-[#e5e1d8] px-4 py-2.5 text-sm font-medium hover:bg-[#f3f0e9]">
              Log in
            </Link>
            <Link to="/signup" className="hidden rounded-lg bg-[#252720] px-5 py-3 text-sm font-medium text-white hover:bg-[#44463c] sm:inline-flex">
              Sign Up
            </Link>
          </div>
        </nav>
      </header>

      <main>
        <section className="relative overflow-hidden">
          <div className="mx-auto grid max-w-7xl items-center gap-12 px-6 py-24 lg:grid-cols-2 lg:px-10 lg:py-32">
            <div>
              <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-[#e6dfd0] bg-[#f3efe6] px-4 py-2 text-xs font-medium tracking-wide text-[#85734e]">
                <Sparkles size={14} />
                INTELLIGENCE MEETS ADVENTURE
              </div>

              <h2 className="max-w-2xl text-5xl font-semibold leading-[1.12] tracking-tight sm:text-6xl lg:text-7xl">
                Every mystery has a
                <span className="font-serif italic text-[#a28756]"> new beginning.</span>
              </h2>

              <p className="mt-7 max-w-lg text-base leading-8 text-[#77766d]">
                Step into intelligent escape rooms where AI creates unique
                stories, unexpected puzzles and challenges that evolve with you.
              </p>

              <div className="mt-10 flex flex-wrap gap-4">
                <Link to="/explore" className="rounded-lg bg-[#252720] px-7 py-4 text-sm font-medium text-white transition hover:-translate-y-1 hover:bg-[#44463c]">
                  Start Your Adventure <ArrowRight size={17} className="ml-3 inline" />
                </Link>
                <Link to="/about-ai" className="rounded-lg border border-[#dedbd2] px-7 py-4 text-sm font-medium transition hover:bg-[#f0eee8]">
                  Discover the AI
                </Link>
              </div>

              <div className="mt-12 flex items-center gap-8 border-t border-[#e8e5dc] pt-7">
                <div>
                  <p className="text-2xl font-semibold">AI</p>
                  <p className="mt-1 text-xs text-[#88867c]">Generated Stories</p>
                </div>
                <div className="h-10 w-px bg-[#e5e1d8]" />
                <div>
                  <p className="text-2xl font-semibold">∞</p>
                  <p className="mt-1 text-xs text-[#88867c]">Puzzle Possibilities</p>
                </div>
                <div className="h-10 w-px bg-[#e5e1d8]" />
                <div>
                  <p className="text-2xl font-semibold">01</p>
                  <p className="mt-1 text-xs text-[#88867c]">Unique Experience</p>
                </div>
              </div>
            </div>

            <div className="relative">
              <div className="absolute -right-10 -top-10 h-64 w-64 rounded-full bg-[#e9dfca]/40 blur-3xl" />
              <div className="relative rounded-2xl border border-[#e8e3d8] bg-[#f1ede4] p-5 shadow-xl sm:p-8">
                <div className="flex items-center justify-between border-b border-[#ddd7ca] pb-5">
                  <span className="text-xs font-semibold tracking-[0.2em] text-[#777365]">YOUR NEXT MISSION</span>
                  <span className="flex items-center gap-2 text-xs text-[#8d7951]">
                    <span className="h-2 w-2 rounded-full bg-[#a48b58]" />
                    AI EXPERIENCE
                  </span>
                </div>

                <div className="flex min-h-[300px] flex-col items-center justify-center py-12 text-center">
                  <div className="mb-7 flex h-28 w-28 items-center justify-center rounded-full border border-[#d5c8ad] bg-[#e8dfcf]">
                    <LockKeyhole size={47} strokeWidth={1} className="text-[#786746]" />
                  </div>
                  <p className="text-xs tracking-[0.3em] text-[#98835c]">CASE NO. 001</p>
                  <h3 className="mt-4 font-serif text-4xl">The Lost Secret</h3>
                  <p className="mt-4 max-w-xs text-sm leading-7 text-[#817e72]">
                    An unsolved mystery awaits. Every clue brings you closer to the truth.
                  </p>
                </div>

                <div className="flex items-center justify-between border-t border-[#ddd7ca] pt-5">
                  <span className="text-xs text-[#858174]">A WORLD OF UNKNOWN POSSIBILITIES</span>
                  <Sparkles size={19} className="text-[#a28756]" />
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#e8e5dc] bg-white">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-5 px-6 py-9 sm:flex-row sm:items-center lg:px-10">
          <div>
            <h3 className="font-bold tracking-[0.15em]">ENIGMAQUEST AI</h3>
            <p className="mt-2 text-xs text-[#85837a]">A thoughtful escape-room experience for curious minds.</p>
          </div>
          <p className="text-xs text-[#85837a]">© 2026 EnigmaQuestAI. All rights reserved.</p>
        </div>
      </footer>
    </div>
  )
}

export default LandingPage
