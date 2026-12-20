import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { Link } from 'react-router-dom'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import TextField from '@mui/material/TextField'
import { useRegister } from '../state/authHooks'
import PasswordRules from '../PasswordRules/PasswordRules'
import ResendVerification from '../ResendVerification/ResendVerification'
import { isPasswordValid } from '../passwordRules'
import styles from './RegisterScreen.module.css'

const emptyForm = {
  email: '',
  full_name: '',
  password: '',
  company: '',
  job_title: '',
  hiring_for: '',
  notes: '',
}

const RegisterScreen = () => {
  const [form, setForm] = useState(emptyForm)
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [registered, setRegistered] = useState(false)
  const [registeredEmail, setRegisteredEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const register = useRegister()

  const setField = (name: keyof typeof emptyForm) => (event: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [name]: event.target.value }))

  const mismatch = confirmPassword !== '' && form.password !== confirmPassword

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (form.password !== confirmPassword || !isPasswordValid(form.password)) return

    setError('')
    setLoading(true)

    try {
      await register({
        email: form.email.trim(),
        full_name: form.full_name.trim(),
        password: form.password,
        company: form.company.trim() || null,
        job_title: form.job_title.trim() || null,
        hiring_for: form.hiring_for.trim() || null,
        notes: form.notes.trim() || null,
      }).unwrap()
      setRegisteredEmail(form.email.trim())
      setForm(emptyForm)
      setConfirmPassword('')
      setRegistered(true)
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

  if (registered) {
    return (
      <Box className={styles.form}>
        <h2 className={styles.title}>Check your email</h2>
        <p role="status">
          Registration successful. Please verify your email address before logging in.
        </p>
        <ResendVerification email={registeredEmail} />
        <p><Link to="/login">Go to login</Link></p>
      </Box>
    )
  }

  return (
    <Box component="form" onSubmit={handleSubmit} className={styles.form}>
      <h1 className={styles.title}>Register</h1>

      <Box className={styles.section}>
        <h2 className={styles.sectionTitle}>Account details</h2>
        <TextField label="Full name" value={form.full_name} onChange={setField('full_name')} autoComplete="name" required />
        <TextField label="Email" type="email" value={form.email} onChange={setField('email')} autoComplete="email" required />
        <TextField
          label="Password"
          type="password"
          value={form.password}
          onChange={setField('password')}
          error={mismatch}
          autoComplete="new-password"
          required
        />
        <TextField
          label="Confirm password"
          type="password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          error={mismatch}
          helperText={mismatch ? 'Passwords do not match.' : undefined}
          autoComplete="new-password"
          required
        />
        <PasswordRules password={form.password} />
      </Box>
      <Box className={styles.section}>
        <h2 className={styles.sectionTitle}>Additional information</h2>
        <TextField label="Company" value={form.company} onChange={setField('company')} slotProps={{ htmlInput: { maxLength: 255 } }} />
        <TextField label="Job title" value={form.job_title} onChange={setField('job_title')} slotProps={{ htmlInput: { maxLength: 255 } }} />
        <TextField label="Hiring for" value={form.hiring_for} onChange={setField('hiring_for')} slotProps={{ htmlInput: { maxLength: 500 } }} />
        <TextField label="Notes" value={form.notes} onChange={setField('notes')} multiline minRows={2} slotProps={{ htmlInput: { maxLength: 255 } }} />
      </Box>

      {error && <p role="alert" className={styles.error}>{error}</p>}
      <Button type="submit" variant="contained" disabled={loading || mismatch || !isPasswordValid(form.password)} className={styles.submit}>
        {loading ? 'Please wait...' : 'Register'}
      </Button>

      <p>Already have an account? <Link to="/login">Login here</Link></p>
    </Box>
  )
}

export default RegisterScreen
