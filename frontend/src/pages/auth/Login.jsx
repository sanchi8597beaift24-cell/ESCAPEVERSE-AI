
import { useState } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { Compass, ArrowLeft, Mail, LockKeyhole } from 'lucide-react'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function Login() {
  const navigate = useNavigate()
  const location = useLocation()

  const [form, setForm] = useState({
    email: location.state?.email || '',
    password: ''
  })

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      setError('Enter a valid email address.')
      return
    }

    try {
      setLoading(true)

      const response = await fetch(`${API_URL}/api/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(form)
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Login failed.')
      }

      localStorage.setItem('access_token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))

      navigate(location.state?.from?.pathname || '/dashboard', { replace: true })

    } catch (err) {
      setError(err.message || 'Unable to connect to server.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#faf9f6] px-5 py-12">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-10 flex items-center gap-2 text-sm text-[#77766d] hover:text-[#a28756]">
          <ArrowLeft size={17} /> Back to home
        </Link>

        <div className="rounded-2xl border border-[#e9e5dc] bg-white p-8 shadow-sm sm:p-10">
          <div className="mb-8 flex h-12 w-12 items-center justify-center rounded-xl bg-[#252720] text-[#f5e9cb]">
            <Compass size={25} />
          </div>

          <p className="text-xs font-semibold tracking-[0.25em] text-[#a28756]">
            WELCOME BACK
          </p>

          <h1 className="mt-3 font-serif text-4xl">
            Continue your journey.
          </h1>

          <p className="mt-3 text-sm leading-6 text-[#85837a]">
            Sign in to return to your adventures and discoveries.
          </p>

          <form className="mt-9 space-y-5" onSubmit={handleSubmit}>
            <div>
              <label className="mb-2 block text-sm font-medium">
                Email address
              </label>

              <div className="flex items-center gap-3 rounded-lg border border-[#e5e1d8] px-4">
                <Mail size={18} className="text-[#928d80]" />

                <input
                  name="email"
                  value={form.email}
                  onChange={handleChange}
                  type="email"
                  required
                  placeholder="Enter your email"
                  className="w-full py-3.5 text-sm outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">
                Password
              </label>

              <div className="flex items-center gap-3 rounded-lg border border-[#e5e1d8] px-4">
                <LockKeyhole size={18} className="text-[#928d80]" />

                <input
                  name="password"
                  value={form.password}
                  onChange={handleChange}
                  type="password"
                  required
                  placeholder="Enter your password"
                  className="w-full py-3.5 text-sm outline-none"
                />
              </div>
            </div>

            {error && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-[#252720] py-4 text-sm font-semibold text-white transition hover:bg-[#44463c] disabled:opacity-60"
            >
              {loading ? 'Signing In...' : 'Sign In'}
            </button>
          </form>

          <p className="mt-7 text-center text-sm text-[#85837a]">
            Don't have an account?{' '}
            <Link to="/signup" className="font-semibold text-[#92784e]">
              Create account
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}

export default Login
