
import { Link } from 'react-router-dom'
import {
  Brain, Lightbulb, Sparkles, ShieldCheck,
  ArrowRight, Compass, Target
} from 'lucide-react'

const features = [
  {
    icon: Brain,
    title: 'Intelligent Puzzles',
    description: 'Experience dynamically generated puzzles that make every adventure different.',
  },
  {
    icon: Lightbulb,
    title: 'Adaptive Hints',
    description: 'Receive contextual guidance that responds to your progress and decisions.',
  },
  {
    icon: Sparkles,
    title: 'Living Stories',
    description: 'Discover unique storylines created around your selected adventure.',
  },
  {
    icon: ShieldCheck,
    title: 'Smart Challenges',
    description: 'Experience challenges that adapt to your problem-solving performance.',
  },
]

function AboutAI() {
  return (
    <div className="min-h-screen bg-[#faf9f6] text-[#252720]">
      <header className="border-b border-[#eae7df] bg-[#faf9f6]">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5 lg:px-10">
          <Link to="/" className="flex items-center gap-3">
            <Compass size={25} />
            <span className="font-bold tracking-wider">ENIGMAQUEST AI</span>
          </Link>
          <div className="flex items-center gap-5 text-sm">
            <Link to="/" className="hover:text-[#a28756]">Home</Link>
            <Link to="/explore" className="hover:text-[#a28756]">Explore Rooms</Link>
            <Link to="/login" className="hover:text-[#a28756]">Login</Link>
          </div>
        </nav>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-20 lg:px-10">
        <section className="mx-auto max-w-3xl text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-[#f0ece2] text-[#92784e]">
            <Brain size={32} />
          </div>
          <p className="mt-7 text-xs font-semibold tracking-[0.25em] text-[#a28756]">
            POWERED BY INTELLIGENCE
          </p>
          <h1 className="mt-4 font-serif text-4xl sm:text-6xl">
            Not just a game. An evolving experience.
          </h1>
          <p className="mt-6 text-sm leading-8 text-[#85837a]">
            EnigmaQuest AI is designed to bring intelligent puzzle generation,
            adaptive guidance and immersive storytelling into the escape-room experience.
          </p>
        </section>

        <section className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(({ icon: Icon, title, description }) => (
            <article key={title} className="rounded-xl border border-[#e8e5dc] bg-white p-7 transition hover:-translate-y-1 hover:shadow-md">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-[#f0ece2] text-[#92784e]">
                <Icon size={23} />
              </div>
              <h2 className="mt-6 text-lg font-semibold">{title}</h2>
              <p className="mt-3 text-sm leading-7 text-[#85837a]">{description}</p>
            </article>
          ))}
        </section>

        <section className="mt-14 rounded-2xl bg-[#282a24] px-8 py-14 text-center text-white sm:px-16">
          <Target size={32} className="mx-auto text-[#d0b77e]" />
          <h2 className="mt-5 font-serif text-3xl sm:text-4xl">Ready to test your mind?</h2>
          <p className="mx-auto mt-4 max-w-lg text-sm leading-7 text-[#c1c0b5]">
            Choose an escape room and begin your next adventure.
          </p>
          <Link to="/explore" className="mt-8 inline-flex items-center gap-2 rounded-lg bg-[#e8dfcf] px-7 py-4 text-sm font-semibold text-[#282a24] hover:bg-white">
            Explore Rooms <ArrowRight size={16} />
          </Link>
        </section>
      </main>
    </div>
  )
}

export default AboutAI
