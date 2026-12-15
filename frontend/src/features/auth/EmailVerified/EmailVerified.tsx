import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import Box from '@mui/material/Box'
import { useVerifyEmail } from '../state/authHooks'
import styles from './EmailVerified.module.css'

type Status = 'verifying' | 'verified' | 'failed'

const EmailVerified = () => {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const verifyEmail = useVerifyEmail()
  const requested = useRef(false)
  const [status, setStatus] = useState<Status>(token ? 'verifying' : 'failed')
  const [error, setError] = useState(token ? '' : 'This verification link is invalid.')

  useEffect(() => {
    // The token is single-use, so React StrictMode's second effect run must not send it again
    if (!token || requested.current) return
    requested.current = true

    verifyEmail(token)
      .unwrap()
      .then(() => setStatus('verified'))
      .catch((err: unknown) => {
        setError(
          err && typeof err === 'object' && 'message' in err && typeof err.message === 'string'
            ? err.message
            : 'Something went wrong. Please try again.',
        )
        setStatus('failed')
      })
  }, [token, verifyEmail])

  if (status === 'verifying') {
    return (
      <Box className={styles.container}>
        <h1 className={styles.title}>Verifying your email</h1>
        <p role="status">Please wait...</p>
      </Box>
    )
  }

  if (status === 'verified') {
    return (
      <Box className={styles.container}>
        <h2 className={styles.title}>Email verified</h2>
        <p role="status">Your email has been successfully verified.</p>
        <p><Link to="/login">Go to login</Link></p>
      </Box>
    )
  }

  return (
    <Box className={styles.container}>
      <h2 className={styles.title}>Verification failed</h2>
      <p role="alert" className={styles.error}>{error}</p>
      <p>The link may have expired. Enter your email on the login page to get a new one, or <Link to="/login">go to login</Link>.</p>
    </Box>
  )
}

export default EmailVerified
