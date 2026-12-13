import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { authApi } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { ErrorMessage, errorText } from '../components/ErrorMessage'
import { buttonClass, inputClass, labelClass } from '../components/ui'

export function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  const isLogin = mode === 'login'

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setBusy(true)
    try {
      if (!isLogin) await authApi.register(email, password)
      await login(email, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-lg bg-white p-6 shadow">
        <h1 className="text-xl font-semibold">{isLogin ? 'Log in' : 'Create an account'}</h1>
        <ErrorMessage message={error} />
        <div>
          <label htmlFor="email" className={labelClass}>Email</label>
          <input id="email" type="email" required autoComplete="email" className={inputClass}
            value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label htmlFor="password" className={labelClass}>Password</label>
          <input id="password" type="password" required
            autoComplete={isLogin ? 'current-password' : 'new-password'} className={inputClass}
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button type="submit" disabled={busy} className={`${buttonClass} w-full`}>
          {isLogin ? 'Log in' : 'Register'}
        </button>
        <p className="text-center text-sm text-slate-600">
          {isLogin ? 'No account yet? ' : 'Already registered? '}
          <Link to={isLogin ? '/register' : '/login'} className="font-medium text-indigo-600 hover:underline">
            {isLogin ? 'Register' : 'Log in'}
          </Link>
        </p>
      </form>
    </div>
  )
}
