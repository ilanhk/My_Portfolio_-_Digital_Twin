import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { Link } from 'react-router-dom'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import TextField from '@mui/material/TextField'
import { useForgotPassword } from '../state/authHooks'
import styles from './ForgotPasswordScreen.module.css'

const ForgotPasswordScreen = () => {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [sent, setSent] = useState(false)
  const [loading, setLoading] = useState(false)
  const forgotPassword = useForgotPassword()

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      await forgotPassword(email.trim()).unwrap()
      setSent(true)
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

  if (sent) {
    return (
      <Box className={styles.form}>
        <h1 className={styles.title}>Check your email</h1>
        <p role="status">We sent a link to reset your password. It expires in 1 hour.</p>
        <p><Link to="/login">Back to login</Link></p>
      </Box>
    )
  }

  return (
    <Box component="form" onSubmit={handleSubmit} className={styles.form}>
      <h1 className={styles.title}>Forgot password</h1>
      <p>Enter your email and we'll send you a link to reset your password.</p>

      <TextField
        label="Email"
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        autoComplete="email"
        required
      />

      {error && <p role="alert">{error}</p>}
      <Button type="submit" variant="contained" disabled={loading} className={styles.submit}>
        {loading ? 'Please wait...' : 'Send reset link'}
      </Button>

      <p><Link to="/login">Back to login</Link></p>
    </Box>
  )
}

export default ForgotPasswordScreen
