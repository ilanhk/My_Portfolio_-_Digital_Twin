import { useState } from 'react'
import Button from '@mui/material/Button'
import { useResendVerification } from '../state/authHooks'
import styles from './ResendVerification.module.css'

export default function ResendVerification({ email }: { email: string }) {
  const resendVerification = useResendVerification()
  const [loading, setLoading] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')

  async function handleResend() {
    setLoading(true)
    setError('')
    setSent(false)

    try {
      await resendVerification(email.trim()).unwrap()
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

  return (
    <div className={styles.resend}>
      <p>Didn't get the email? Check your spam folder or</p>
      <Button type="button" variant="outlined" onClick={handleResend} disabled={loading || !email.trim()}>
        {loading ? 'Sending...' : 'Resend verification email'}
      </Button>
      {sent && <p role="status">If your account is not verified yet, we sent a new email.</p>}
      {error && <p role="alert" className={styles.error}>{error}</p>}
    </div>
  )
}
