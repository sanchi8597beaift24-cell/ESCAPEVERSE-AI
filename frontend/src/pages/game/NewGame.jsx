
import { useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useRef, useState } from 'react'
import {
  Gamepad2,
  ArrowRight,
  Sparkles,
  Clock,
  Puzzle,
  Loader2,
} from 'lucide-react'

import { generateGame } from '../../services/gameService'

const themes = [
  'Mystery Mansion',
  'Haunted Laboratory',
  'Ancient Egyptian Temple',
  'Secret Detective Agency',
  'Sci-Fi Space Station',
  'Lost Treasure Island',
  'Abandoned Research Facility',
  'Cyber Crime Investigation',
]

const difficulties = [
  { name: 'Easy', time: 5, description: 'Beginner-friendly puzzles' },
  { name: 'Medium', time: 10, description: 'Moderate logical challenges' },
  { name: 'Hard', time: 15, description: 'Advanced thinking challenges' },
]

const puzzleCounts = [5, 10, 15, 20]

function NewGame() {
  const location = useLocation()
  const navigate = useNavigate()

  const [theme, setTheme] = useState(
    location.state?.selectedTheme || 'Mystery Mansion'
  )
  const [difficulty, setDifficulty] = useState('Medium')
  const [count, setCount] = useState(5)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [progress, setProgress] = useState('')
  const requestInFlight = useRef(false)
  const mounted = useRef(true)
  const requestController = useRef(null)
  const progressTimer = useRef(null)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      requestController.current?.abort()
      clearTimeout(progressTimer.current)
    }
  }, [])

  const selectedDifficulty = difficulties.find(
    (item) => item.name === difficulty
  )

  const startGame = async () => {
    if (requestInFlight.current) return
    requestInFlight.current = true
    const controller = new AbortController()
    requestController.current = controller
    setLoading(true)
    setError('')
    setProgress('Sending your request to the backend...')
    progressTimer.current = setTimeout(() => {
      if (mounted.current && !controller.signal.aborted) setProgress('The backend is still working. It will return a result or a timeout message when this request finishes.')
    }, 2000)

    try {
      const gameData = await generateGame({
        theme,
        difficulty,
        count,
        signal: controller.signal,
      })

      if (!gameData?.puzzles || gameData.puzzles.length !== count || gameData.total_puzzles !== count) {
        throw new Error(`The AI returned ${gameData?.puzzles?.length || 0} of ${count} puzzles. No game was started; please retry.`)
      }
      sessionStorage.removeItem('active_game_progress')
      sessionStorage.removeItem('active_game_seconds_left')
      sessionStorage.setItem('active_game', JSON.stringify(gameData))
      sessionStorage.setItem('active_game_index', '0')

      navigate('/dashboard/gameplay', {
        state: {
          gameData,
        },
      })
    } catch (err) {
      if (mounted.current && !controller.signal.aborted) setError(err.message || 'Unable to generate your game. Please try again.')
    } finally {
      clearTimeout(progressTimer.current)
      requestInFlight.current = false
      if (mounted.current) {
        setLoading(false)
        setProgress('')
      }
    }
  }

  return (
    <div>
      <p className="text-xs font-semibold tracking-[0.25em] text-[#a28756]">
        PREPARE YOUR ADVENTURE
      </p>

      <h1 className="mt-3 font-serif text-4xl">Start a New Game</h1>

      <p className="mt-3 text-sm text-[#85837a]">
        Choose your escape room and customize your AI-powered challenge.
      </p>

      <div className="mt-8 max-w-3xl rounded-2xl border border-[#e9e5dc] bg-white p-7 sm:p-10">

        <div className="flex h-14 w-14 items-center justify-center rounded-xl bg-[#f3efe5] text-[#92784e]">
          <Gamepad2 size={27} />
        </div>

        <h2 className="mt-7 text-lg font-semibold">
          1. Choose your escape room
        </h2>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {themes.map((item) => (
            <button
              key={item}
              onClick={() => setTheme(item)}
              disabled={loading}
              className={`rounded-lg border p-4 text-left text-sm transition ${
                theme === item
                  ? 'border-[#a28756] bg-[#f6f1e7] font-semibold text-[#92784e]'
                  : 'border-[#e9e5dc] hover:bg-[#faf9f6]'
              }`}
            >
              {item}
              {theme === item && (
                <span className="ml-2 text-xs">✓ Selected</span>
              )}
            </button>
          ))}
        </div>

        <div className="mt-9">
          <h2 className="text-lg font-semibold">
            2. Select difficulty
          </h2>

          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
            {difficulties.map((level) => (
              <button
                key={level.name}
                onClick={() => setDifficulty(level.name)}
                disabled={loading}
                className={`rounded-lg border p-4 text-left transition ${
                  difficulty === level.name
                    ? 'border-[#a28756] bg-[#f6f1e7] text-[#92784e]'
                    : 'border-[#e9e5dc] hover:bg-[#faf9f6]'
                }`}
              >
                <p className="font-semibold">{level.name}</p>
                <p className="mt-1 text-xs text-[#85837a]">
                  {level.description}
                </p>
                <p className="mt-3 flex items-center gap-1 text-xs font-medium">
                  <Clock size={14} />
                  {level.time} minutes
                </p>
              </button>
            ))}
          </div>
        </div>

        <div className="mt-9">
          <h2 className="text-lg font-semibold">
            3. Choose number of puzzles
          </h2>

          <p className="mt-2 text-sm text-[#85837a]">
            How many puzzles would you like in your adventure?
          </p>

          <div className="mt-4 grid grid-cols-4 gap-3">
            {puzzleCounts.map((number) => (
              <button
                key={number}
                onClick={() => setCount(number)}
                disabled={loading}
                className={`rounded-lg border py-4 text-sm font-semibold transition ${
                  count === number
                    ? 'border-[#a28756] bg-[#f6f1e7] text-[#92784e]'
                    : 'border-[#e9e5dc] hover:bg-[#faf9f6]'
                }`}
              >
                {number}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-8 rounded-xl bg-[#faf9f6] p-5">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Sparkles size={17} className="text-[#a28756]" />
            Your AI game setup
          </div>

          <div className="mt-4 space-y-3 text-sm text-[#77766d]">
            <p>Room: <span className="font-medium text-[#252720]">{theme}</span></p>
            <p>Difficulty: <span className="font-medium text-[#252720]">{difficulty}</span></p>
            <p className="flex items-center gap-2">
              <Puzzle size={15} />
              {count} puzzles
            </p>
            <p className="flex items-center gap-2">
              <Clock size={15} />
              {selectedDifficulty.time} minutes total game time
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        <button
          onClick={startGame}
          disabled={loading}
          className="mt-8 flex w-full items-center justify-center gap-2 rounded-lg bg-[#252720] px-6 py-4 text-sm font-semibold text-white transition hover:bg-[#44463c] disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? (
            <>
              <Loader2 size={17} className="animate-spin" />
              {progress || `Preparing ${count} puzzles...`}
            </>
          ) : (
            <>
              Generate AI Game <ArrowRight size={17} />
            </>
          )}
        </button>

        <p className="mt-3 text-center text-xs text-[#85837a]">
          Powered by {import.meta.env.VITE_AI_MODEL_LABEL || 'Llama 3.2'} · incomplete puzzle sets are rejected
        </p>

      </div>
    </div>
  )
}

export default NewGame
