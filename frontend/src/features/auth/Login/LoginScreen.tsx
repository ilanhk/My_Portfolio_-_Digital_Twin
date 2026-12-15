import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import {
  useLogin,
  useSelectAuthChallenge,
  useVerify2FA,
} from '../state/authHooks'
import Box from '@mui/material/Box';
import TextField from '@mui/material/TextField';
import Button from '@mui/material/Button';
import styles from './LoginScreen.module.css'
import ResendVerification from '../ResendVerification/ResendVerification'

export default function LoginScreen() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const challenge = useSelectAuthChallenge()
  const login = useLogin()
  const verify2FA = useVerify2FA()
  const navigate = useNavigate()

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      if (!challenge) {
        await login(email, password).unwrap()
        setPassword('')
      } else {
        await verify2FA(challenge, code).unwrap()
        navigate('/', { replace: true })
      }
    } catch (err) {
      setError(
        err && typeof err === 'object' && 'message' in err && typeof err.message === 'string'
          ? err.message
          : 'Something went wrong. Please try again.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <Box component="form" onSubmit={handleSubmit}     className={styles.form}>
         <h1 className={styles.title}>Login</h1>

      {!challenge ? (
        <>
          <TextField
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <TextField
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </>
      ) : (
        <TextField
          label="Code sent to your email"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          autoComplete="one-time-code"
          slotProps={{ htmlInput: { inputMode: 'numeric', pattern: '[0-9]{6}' } }}
          required
        />
      )}

      {error && <p role="alert">{error}</p>}
      {error === 'Email not verified' && <ResendVerification email={email} />}
      <Button type="submit" variant="contained" color="primary" disabled={loading} className={styles.submit}>
        {loading ? 'Please wait...' : challenge ? 'Verify code' : 'Login'}
      </Button>

      <p>Forgot your password? <Link to="/forgot-password">Reset here</Link></p>
      <p>
        Don't have an account? <Link to="/register">Register here</Link>
      </p>
    </Box>
  )
}