
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Compass, ArrowLeft, Mail, LockKeyhole, User } from 'lucide-react'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function Signup() {
  const navigate = useNavigate()

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: ''
  })

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    if (form.name.trim().length < 2) {
      setError('Enter a name with at least 2 characters.')
      return
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      setError('Enter a valid email address.')
      return
    }
    if (form.password.length < 8) {
      setError('Use a password with at least 8 characters.')
      return
    }

    try {
      setLoading(true)

      const response = await fetch(`${API_URL}/api/auth/signup`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ ...form, name: form.name.trim(), email: form.email.trim().toLowerCase() })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Registration failed.')
      }

      setSuccess('Account created successfully! Redirecting to login...')

      setTimeout(() => {
        navigate('/login', {
          state: { email: form.email }
        })
      }, 1200)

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
            BEGIN YOUR JOURNEY
          </p>

          <h1 className="mt-3 font-serif text-4xl">
            Create your account.
          </h1>

          <p className="mt-3 text-sm leading-6 text-[#85837a]">
            Join EnigmaQuest and begin exploring intelligent escape rooms.
          </p>

          <form className="mt-9 space-y-5" onSubmit={handleSubmit}>
            <div>
              <label className="mb-2 block text-sm font-medium">Full Name</label>
              <div className="flex items-center gap-3 rounded-lg border border-[#e5e1d8] px-4">
                <User size={18} className="text-[#928d80}" />
                <input
                  name="name"
                  value={form.name}
                  onChange={handleChange}
                  type="text"
                  required
                  minLength={2}
                  maxLength={80}
                  placeholder="Enter your name"
                  className="w-full py-3.5 text-sm outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">Email address</label>
              <div className="flex items-center gap-3 rounded-lg border border-[#e5e1d8] px-4">
                <Mail size={18} className="text-[#928d80]" />
                <input
                  name="email"
                  value={form.email}
                  onChange={handleChange}
                  type="email"
                  maxLength={120}
                  required
                  placeholder="Enter your email"
                  className="w-full py-3.5 text-sm outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">Password</label>
              <div className="flex items-center gap-3 rounded-lg border border-[#e5e1d8] px-4">
                <LockKeyhole size={18} className="text-[#928d80]" />
                <input
                  name="password"
                  value={form.password}
                  onChange={handleChange}
                  type="password"
                  required
                  minLength={8}
                  maxLength={128}
                  placeholder="Create a password"
                  className="w-full py-3.5 text-sm outline-none"
                />
              </div>
            </div>

            {error && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                {error}
              </p>
            )}

            {success && (
              <p className="rounded-lg bg-green-50 p-3 text-sm text-green-700">
                {success}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-[#252720] py-4 text-sm font-semibold text-white transition hover:bg-[#44463c] disabled:opacity-60"
            >
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>

          <p className="mt-7 text-center text-sm text-[#85837a]">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-[#92784e]">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}

export default Signup
