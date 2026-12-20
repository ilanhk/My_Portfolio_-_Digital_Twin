import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import TextField from '@mui/material/TextField'
import { useResetPassword } from '../state/authHooks'
import PasswordRules from '../PasswordRules/PasswordRules'
import { isPasswordValid } from '../passwordRules'
import styles from './ResetPasswordScreen.module.css'

const ResetPasswordScreen = () => {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const [loading, setLoading] = useState(false)
  const resetPassword = useResetPassword()

  const mismatch = confirmPassword !== '' && password !== confirmPassword

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!token || password !== confirmPassword || !isPasswordValid(password)) return

    setError('')
    setLoading(true)

    try {
      await resetPassword(token, password).unwrap()
      setDone(true)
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

  if (!token) {
    return (
      <Box className={styles.form}>
        <h1 className={styles.title}>Reset password</h1>
        <p role="alert">This reset link is invalid.</p>
        <p><Link to="/forgot-password">Request a new link</Link></p>
      </Box>
    )
  }

  if (done) {
    return (
      <Box className={styles.form}>
        <h1 className={styles.title}>Password reset</h1>
        <p role="status">Your password has been updated.</p>
        <p><Link to="/login">Go to login</Link></p>
      </Box>
    )
  }

  return (
    <Box component="form" onSubmit={handleSubmit} className={styles.form}>
      <h1 className={styles.title}>Reset password</h1>

      <TextField
        label="New password"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        error={mismatch}
        autoComplete="new-password"
        required
      />
      <TextField
        label="Confirm new password"
        type="password"
        value={confirmPassword}
        onChange={(e) => setConfirmPassword(e.target.value)}
        error={mismatch}
        helperText={mismatch ? 'Passwords do not match.' : undefined}
        autoComplete="new-password"
        required
      />
      <PasswordRules password={password} />

      {error && <p role="alert" className={styles.error}>{error}</p>}
      <Button type="submit" variant="contained" disabled={loading || mismatch || !isPasswordValid(password)} className={styles.submit}>
        {loading ? 'Please wait...' : 'Reset password'}
      </Button>

      <p><Link to="/login">Back to login</Link></p>
    </Box>
  )
}

export default ResetPasswordScreen
