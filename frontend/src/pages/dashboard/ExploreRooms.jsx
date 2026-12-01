
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Search, Sparkles, ArrowRight, LockKeyhole,
  FlaskConical, Landmark, Fingerprint, Rocket,
  Map, Microscope, Filter
} from 'lucide-react'

const rooms = [
  {
    name: 'Mystery Mansion',
    category: 'Mystery',
    difficulty: 'Medium',
    description: 'Enter an abandoned mansion and uncover the secrets hidden within its walls.',
    icon: LockKeyhole,
    number: '01',
  },
  {
    name: 'Haunted Laboratory',
    category: 'Horror',
    difficulty: 'Hard',
    description: 'Investigate strange experiments and solve the mystery of a forgotten laboratory.',
    icon: FlaskConical,
    number: '02',
  },
  {
    name: 'Ancient Egyptian Temple',
    category: 'Adventure',
    difficulty: 'Medium',
    description: 'Explore ancient chambers, decode symbols and discover a hidden treasure.',
    icon: Landmark,
    number: '03',
  },
  {
    name: 'Secret Detective Agency',
    category: 'Mystery',
    difficulty: 'Easy',
    description: 'Follow evidence, connect clues and solve a mysterious investigation.',
    icon: Fingerprint,
    number: '04',
  },
  {
    name: 'Sci-Fi Space Station',
    category: 'Sci-Fi',
    difficulty: 'Hard',
    description: 'A space station has gone silent. Find out what happened before time runs out.',
    icon: Rocket,
    number: '05',
  },
  {
    name: 'Lost Treasure Island',
    category: 'Adventure',
    difficulty: 'Easy',
    description: 'Follow an old map and solve puzzles to uncover a lost island treasure.',
    icon: Map,
    number: '06',
  },
  {
    name: 'Abandoned Research Facility',
    category: 'Sci-Fi',
    difficulty: 'Hard',
    description: 'Explore a deserted research facility and uncover its unfinished project.',
    icon: Microscope,
    number: '07',
  },
  {
    name: 'Cyber Crime Investigation',
    category: 'Mystery',
    difficulty: 'Medium',
    description: 'Examine digital evidence and uncover the truth behind a cyber mystery.',
    icon: LockKeyhole,
    number: '08',
  },
]

const categories = ['All Rooms', 'Mystery', 'Horror', 'Adventure', 'Sci-Fi']

function ExploreRooms() {
  const [search, setSearch] = useState('')
  const [activeCategory, setActiveCategory] = useState('All Rooms')

  const filteredRooms = useMemo(() => {
    return rooms.filter((room) => {
      const matchesCategory =
        activeCategory === 'All Rooms' || room.category === activeCategory

      const matchesSearch =
        room.name.toLowerCase().includes(search.toLowerCase()) ||
        room.description.toLowerCase().includes(search.toLowerCase())

      return matchesCategory && matchesSearch
    })
  }, [search, activeCategory])

  return (
    <div>
      <section>
        <p className="text-xs font-semibold tracking-[0.25em] text-[#a28756]">
          DISCOVER YOUR NEXT ADVENTURE
        </p>
        <h1 className="mt-3 font-serif text-4xl">Explore Escape Rooms</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-[#85837a]">
          Choose your world, uncover hidden mysteries and challenge your problem-solving skills.
        </p>
      </section>

      <section className="mt-8 rounded-2xl border border-[#e9e5dc] bg-white p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative w-full lg:max-w-md">
            <Search size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-[#928d80]" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search escape rooms..."
              className="w-full rounded-lg border border-[#e9e5dc] bg-[#faf9f6] py-3 pl-11 pr-4 text-sm outline-none focus:border-[#a28756]"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Filter size={16} className="mr-1 text-[#a28756]" />
            {categories.map((category) => (
              <button
                key={category}
                onClick={() => setActiveCategory(category)}
                className={`rounded-full px-4 py-2 text-xs font-medium transition ${
                  activeCategory === category
                    ? 'bg-[#252720] text-white'
                    : 'border border-[#e9e5dc] text-[#77766d] hover:bg-[#f6f3ec]'
                }`}
              >
                {category}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="mt-8">
        <div className="mb-5 flex items-center justify-between">
          <p className="text-sm text-[#85837a]">
            Showing <strong className="text-[#252720]">{filteredRooms.length}</strong> escape rooms
          </p>
          <div className="flex items-center gap-2 text-xs text-[#a28756]">
            <Sparkles size={15} />
            AI-powered adventures
          </div>
        </div>

        {filteredRooms.length > 0 ? (
          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {filteredRooms.map((room) => {
              const Icon = room.icon

              return (
                <article
                  key={room.number}
                  className="group flex flex-col rounded-2xl border border-[#e9e5dc] bg-white p-6 transition duration-200 hover:-translate-y-1 hover:shadow-md"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#f3efe5] text-[#92784e]">
                      <Icon size={24} />
                    </div>
                    <span className="text-xs font-semibold tracking-widest text-[#b0a58f]">
                      ROOM {room.number}
                    </span>
                  </div>

                  <div className="mt-6 flex flex-wrap gap-2">
                    <span className="rounded-full bg-[#f6f3ec] px-3 py-1 text-[11px] text-[#92784e]">
                      {room.category}
                    </span>
                    <span className="rounded-full border border-[#e9e5dc] px-3 py-1 text-[11px] text-[#77766d]">
                      {room.difficulty}
                    </span>
                  </div>

                  <h2 className="mt-4 font-serif text-2xl">{room.name}</h2>
                  <p className="mt-3 min-h-[66px] text-sm leading-6 text-[#85837a]">
                    {room.description}
                  </p>

                  <Link
                    to="/dashboard/new-game"
                    state={{ selectedTheme: room.name }}
                    className="mt-7 inline-flex items-center justify-center gap-2 rounded-lg bg-[#252720] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#44463c]"
                  >
                    Select Room <ArrowRight size={16} />
                  </Link>
                </article>
              )
            })}
          </div>
        ) : (
          <div className="rounded-2xl border border-dashed border-[#dcd5c7] bg-white p-12 text-center">
            <Search size={30} className="mx-auto text-[#a28756]" />
            <h3 className="mt-4 font-serif text-2xl">No rooms found</h3>
            <p className="mt-2 text-sm text-[#85837a]">
              Try another search or choose a different category.
            </p>
            <button
              onClick={() => {
                setSearch('')
                setActiveCategory('All Rooms')
              }}
              className="mt-5 text-sm font-semibold text-[#92784e]"
            >
              Clear filters
            </button>
          </div>
        )}
      </section>
    </div>
  )
}

export default ExploreRooms
