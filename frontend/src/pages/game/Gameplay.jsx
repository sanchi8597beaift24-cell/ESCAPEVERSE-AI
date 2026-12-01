import { useEffect, useMemo, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  Lightbulb, CheckCircle2, ArrowLeft, LockKeyhole, Clock,
  Trophy, Sparkles, ChevronLeft, ChevronRight,
} from 'lucide-react'
import { completeGame, getPuzzleHint, submitAnswer } from '../../services/gameService'

function readStoredProgress() {
  try { return JSON.parse(sessionStorage.getItem('active_game_progress') || '{}') } catch { return {} }
}

function Gameplay() {
  const location = useLocation()
  const navigate = useNavigate()
  const gameData = location.state?.gameData || (() => {
    try { return JSON.parse(sessionStorage.getItem('active_game') || 'null') } catch { return null }
  })()
  const puzzles = gameData?.puzzles || []
  const requestedCount = gameData?.total_puzzles || puzzles.length
  const [currentIndex, setCurrentIndex] = useState(() => Number(sessionStorage.getItem('active_game_index') || 0))
  const [answers, setAnswers] = useState(() => readStoredProgress().answers || {})
  const [answer, setAnswer] = useState(() => readStoredProgress().answer || '')
  const [message, setMessage] = useState('')
  const [hint, setHint] = useState(() => readStoredProgress().hint || '')
  const [hintLoading, setHintLoading] = useState(false)
  const [checking, setChecking] = useState(false)
  const [finished, setFinished] = useState(false)
  const [timeUp, setTimeUp] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [gameResult, setGameResult] = useState(null)
  const [secondsLeft, setSecondsLeft] = useState(() => {
    const saved = sessionStorage.getItem('active_game_seconds_left')
    return saved === null ? (gameData?.timer_minutes || 5) * 60 : Number(saved)
  })
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const savedRef = useRef(false)

  const solvedCount = useMemo(() => Object.values(answers).filter(Boolean).length, [answers])
  const score = solvedCount * 100
  const gameEnded = finished || timeUp

  useEffect(() => {
    if (!gameData || gameEnded) return undefined
    const timer = setTimeout(() => {
      if (secondsLeft <= 1) {
        setElapsedSeconds(Math.max(0, (gameData?.timer_minutes || 5) * 60 - secondsLeft))
        setTimeUp(true)
        setSecondsLeft(0)
      } else {
        setSecondsLeft(secondsLeft - 1)
      }
    }, 1000)
    return () => clearTimeout(timer)
  }, [gameData, gameEnded, secondsLeft])

  useEffect(() => {
    if (gameData && !gameEnded) sessionStorage.setItem('active_game_index', String(currentIndex))
  }, [gameData, gameEnded, currentIndex])

  useEffect(() => {
    if (gameData && !gameEnded) {
      sessionStorage.setItem('active_game_seconds_left', String(secondsLeft))
      sessionStorage.setItem('active_game_progress', JSON.stringify({ answers, answer, hint }))
    }
  }, [gameData, gameEnded, secondsLeft, answers, answer, hint])

  useEffect(() => {
    if (gameEnded) {
      sessionStorage.removeItem('active_game')
      sessionStorage.removeItem('active_game_progress')
      sessionStorage.removeItem('active_game_seconds_left')
      sessionStorage.removeItem('active_game_index')
    }
  }, [gameEnded])

  useEffect(() => {
    if (!gameData || !gameEnded || savedRef.current) return
    savedRef.current = true
    completeGame({
      game_id: gameData.game_id,
      status: finished ? 'completed' : 'time_up',
    }).then(setGameResult).catch((error) => setSaveError(error.message || 'Your result could not be saved.'))
  }, [gameData, gameEnded, finished, score, solvedCount, elapsedSeconds])

  if (!gameData || puzzles.length === 0 || puzzles.length !== requestedCount) {
    return (
      <div className="rounded-2xl border border-[#e9e5dc] bg-white p-10 text-center">
        <Sparkles size={35} className="mx-auto text-[#a28756]" />
        <h1 className="mt-5 font-serif text-3xl">No complete active game</h1>
        <p className="mt-3 text-sm text-[#85837a]">Create a game with the requested number of puzzles to begin.</p>
        <button onClick={() => navigate('/dashboard/new-game')} className="mt-7 rounded-lg bg-[#252720] px-6 py-3 text-sm text-white">Create New Game</button>
      </div>
    )
  }

  const currentPuzzle = puzzles[currentIndex]
  const minutes = Math.floor(secondsLeft / 60)
  const seconds = secondsLeft % 60
  const progress = Math.round((solvedCount / puzzles.length) * 100)

  const checkAnswer = async (event) => {
    event.preventDefault()
    if (!answer.trim() || answers[currentIndex] || gameEnded || checking) return
    setChecking(true)
    try {
      const result = await submitAnswer(gameData.game_id, currentIndex, answer)
      if (result.correct) {
        setAnswers((previous) => ({ ...previous, [currentIndex]: true }))
        setMessage('Correct! This puzzle is solved.')
      } else {
        setMessage('That answer is not quite right. You can try again.')
      }
    } catch (error) {
      setMessage(error.message || 'Could not check this answer. Please try again.')
    } finally {
      setChecking(false)
    }
  }

  const requestHint = async () => {
    if (hint || hintLoading) return
    setHintLoading(true)
    try {
      const data = await getPuzzleHint(gameData.game_id, currentIndex)
      setHint(data.hint)
    } catch (error) {
      setMessage(error.message || 'Could not load this hint.')
    } finally {
      setHintLoading(false)
    }
  }

  const moveTo = (next) => {
    const target = Math.max(0, Math.min(puzzles.length - 1, next))
    setCurrentIndex(target)
    setAnswer('')
    setMessage(answers[target] ? 'This puzzle is already solved.' : '')
    setHint('')
  }

  const exitGame = () => {
    sessionStorage.removeItem('active_game')
    sessionStorage.removeItem('active_game_index')
    sessionStorage.removeItem('active_game_progress')
    sessionStorage.removeItem('active_game_seconds_left')
    navigate('/dashboard')
  }

  const finishGame = () => {
    setElapsedSeconds(Math.max(0, (gameData?.timer_minutes || 5) * 60 - secondsLeft))
    setFinished(true)
  }
  const finalScore = gameResult?.score ?? score
  const finalSolvedCount = gameResult?.puzzles_solved ?? solvedCount
  const finalElapsedSeconds = gameResult?.time_taken_seconds ?? elapsedSeconds

  if (gameEnded) {
    return (
      <div className="mx-auto max-w-3xl rounded-2xl border border-[#e9e5dc] bg-white p-8 sm:p-12">
        <div className="text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#f6f1e7] text-[#a28756]">{finished ? <Trophy size={32} /> : <Clock size={32} />}</div>
          <h1 className="mt-6 font-serif text-4xl">{finished ? 'Escape Completed!' : 'Time is Up!'}</h1>
          <p className="mt-3 text-sm text-[#85837a]">{gameData.theme} · {gameData.difficulty}</p>
          <p className="mt-4 text-sm leading-7 text-[#85837a]">{gameResult ? (finished ? 'You solved every puzzle. Your result has been added to your game history.' : 'Your timer ended. Your completed answers have been saved.') : saveError ? 'Your result could not be saved yet.' : 'Saving your result...'}</p>
          <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[['Solved', `${finalSolvedCount}/${puzzles.length}`], ['Score', finalScore], ['XP earned', finalScore], ['Time taken', `${Math.floor(finalElapsedSeconds / 60)} min`]].map(([label, value]) => <div key={label} className="rounded-xl bg-[#faf9f6] p-4"><p className="text-xs text-[#85837a]">{label}</p><p className="mt-2 text-xl font-semibold">{value}</p></div>)}
          </div>
          {saveError && <p className="mt-5 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">{saveError}</p>}
          <div className="mt-8 flex flex-wrap justify-center gap-3"><button onClick={() => navigate('/dashboard/new-game')} className="rounded-lg bg-[#252720] px-6 py-3 text-sm font-semibold text-white">Start a New Game</button><button onClick={() => navigate('/dashboard/history')} className="rounded-lg border border-[#e5e1d8] px-6 py-3 text-sm font-semibold">View Game History</button><button onClick={() => navigate('/dashboard')} className="rounded-lg border border-[#e5e1d8] px-6 py-3 text-sm font-semibold">Return to Dashboard</button></div>
        </div>
        {gameResult?.review && <details className="mt-10 border-t border-[#e9e5dc] pt-6"><summary className="cursor-pointer text-sm font-semibold">Review answers and explanations</summary><div className="mt-5 space-y-4">{gameResult.review.map((puzzle, index) => <article key={`${index}-${puzzle.question}`} className="rounded-xl bg-[#faf9f6] p-5"><p className="text-xs font-semibold text-[#a28756]">PUZZLE {index + 1} · {answers[index] ? 'SOLVED' : 'NOT SOLVED'}</p><h3 className="mt-2 font-semibold">{puzzle.title}</h3><p className="mt-2 text-sm leading-6">{puzzle.question}</p><p className="mt-3 text-sm"><strong>Answer:</strong> {puzzle.answer}</p><p className="mt-2 text-sm leading-6 text-[#77766d]">{puzzle.explanation}</p></article>)}</div></details>}
      </div>
    )
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-4"><div><p className="text-xs font-semibold tracking-[0.25em] text-[#a28756]">YOUR ADVENTURE</p><h1 className="mt-3 font-serif text-4xl">Escape Room</h1><p className="mt-2 text-sm text-[#85837a]">{gameData.theme}</p></div><button onClick={exitGame} className="flex items-center gap-2 text-sm text-[#92784e]"><ArrowLeft size={16} /> Exit Game</button></div>
      <p className="mt-3 inline-flex rounded-full bg-[#f6f1e7] px-3 py-1 text-xs font-medium text-[#786746]">{gameData.generation_source === 'builtin' ? 'Built-in puzzle set' : 'AI-generated puzzle set'}</p>
      <div className="mt-8 grid gap-5 lg:grid-cols-[1fr_280px]"><section className="rounded-2xl border border-[#e9e5dc] bg-white p-7 sm:p-10">
        <div className="flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-[#a28756]"><LockKeyhole size={16} /> PUZZLE {String(currentIndex + 1).padStart(2, '0')}</div><span className="rounded-full bg-[#f6f1e7] px-4 py-2 text-xs font-semibold text-[#92784e]">{gameData.difficulty}</span></div>
        <div className="mt-6 flex items-center justify-between"><p className="text-sm text-[#85837a]">Puzzle {currentIndex + 1} of {puzzles.length}</p><p className="text-sm font-semibold text-[#92784e]">{progress}% solved</p></div>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-[#eeeae2]"><div className="h-full rounded-full bg-[#a28756] transition-all" style={{ width: `${progress}%` }} /></div>
        <h2 className="mt-8 font-serif text-3xl">{currentPuzzle.title || `Puzzle ${currentIndex + 1}`}</h2><p className="mt-6 whitespace-pre-line text-sm leading-8 text-[#77766d]">{currentPuzzle.question}</p>
        {hint && <div className="mt-6 rounded-xl bg-[#f6f1e7] p-5 text-sm leading-6 text-[#786746]"><p className="mb-2 font-semibold">Hint</p>{hint}</div>}
        {answers[currentIndex] ? <div className="mt-8 rounded-xl bg-[#eef4ec] p-6"><CheckCircle2 size={28} className="text-green-700" /><h3 className="mt-3 text-lg font-semibold text-green-800">Puzzle solved</h3><p className="mt-2 text-sm text-green-800">Your answer was accepted. Solutions are shown in the review after the game.</p></div> : <form onSubmit={checkAnswer} className="mt-8"><label className="mb-2 block text-sm font-medium" htmlFor="puzzle-answer">Enter your answer</label><input id="puzzle-answer" value={answer} onChange={(event) => { setAnswer(event.target.value); setMessage('') }} placeholder="Type your answer here..." className="w-full rounded-lg border border-[#e5e1d8] px-4 py-4 text-sm outline-none focus:border-[#a28756]" autoComplete="off" required disabled={checking} /><div className="mt-5 flex flex-wrap gap-3"><button type="submit" disabled={checking} className="rounded-lg bg-[#252720] px-6 py-3 text-sm font-semibold text-white disabled:opacity-60">{checking ? 'Checking...' : 'Submit Answer'}</button><button type="button" onClick={requestHint} disabled={hintLoading || Boolean(hint)} className="flex items-center gap-2 rounded-lg border border-[#e5e1d8] px-5 py-3 text-sm hover:bg-[#faf9f6] disabled:opacity-60"><Lightbulb size={17} />{hintLoading ? 'Loading hint...' : hint ? 'Hint shown' : 'Get Hint'}</button></div></form>}
        {message && <p className="mt-5 text-sm text-[#92784e]" role="status">{message}</p>}
        <div className="mt-8 flex items-center justify-between border-t border-[#eeeae2] pt-5"><button onClick={() => moveTo(currentIndex - 1)} disabled={currentIndex === 0} className="flex items-center gap-1 text-sm text-[#77766d] disabled:opacity-40"><ChevronLeft size={17} /> Previous</button>{currentIndex === puzzles.length - 1 && solvedCount === puzzles.length ? <button onClick={finishGame} className="flex items-center gap-2 rounded-lg bg-[#252720] px-5 py-3 text-sm font-semibold text-white">Complete Game <Trophy size={16} /></button> : <button onClick={() => moveTo(currentIndex + 1)} disabled={currentIndex === puzzles.length - 1} className="flex items-center gap-1 text-sm font-semibold text-[#92784e] disabled:opacity-40">Next <ChevronRight size={17} /></button>}</div>
      </section><aside className="h-fit rounded-2xl border border-[#e9e5dc] bg-white p-6"><h3 className="font-semibold">Game Details</h3><div className="mt-5 space-y-5 text-sm"><div><p className="text-xs text-[#85837a]">Selected Room</p><p className="mt-1 font-medium">{gameData.theme}</p></div><div><p className="text-xs text-[#85837a]">Difficulty</p><p className="mt-1 font-medium">{gameData.difficulty}</p></div><div><p className="text-xs text-[#85837a]">Progress</p><p className="mt-1 font-medium">{solvedCount} / {puzzles.length} solved</p></div><div><p className="text-xs text-[#85837a]">Your Score</p><p className="mt-1 font-semibold">{score} XP</p></div><div className="rounded-xl bg-[#f6f1e7] p-4"><div className="flex items-center gap-2 text-[#92784e]"><Clock size={17} /><p className="text-xs font-semibold">TIME REMAINING</p></div><p className="mt-2 text-3xl font-semibold tabular-nums text-[#252720]">{String(minutes).padStart(2, '0')}:{String(seconds).padStart(2, '0')}</p></div></div></aside></div>
    </div>
  )
}

export default Gameplay
