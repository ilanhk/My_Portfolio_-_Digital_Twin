import { useState} from 'react'
import type { SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import TextField from '@mui/material/TextField'
import styles from './EditProfileScreen.module.css'
import { useSelectAuth } from '../../auth/state/authHooks'
import type { User } from '../../auth/state/authSlice'
import { useUpdateUser } from '../state/usersHooks'


const EditProfileScreen = () => {
  const user = useSelectAuth()
  if (!user) return <p role="status">Loading your profile...</p>
  return <EditProfileForm key={user.id} user={user} />
}

const EditProfileForm = ({ user }: { user: User }) => {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: user.full_name,
    email: user.email,
    company: user.company || '',
    job_title: user.job_title || '',
    hiring_for: user.hiring_for || '',
  })

  const updateProfileHook = useUpdateUser()

  const setField = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm(prev => ({ ...prev, [field]: e.target.value }))
  }
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')
  const emailChanged = form.email.trim().toLowerCase() !== user.email.toLowerCase()

  const handleSubmit = async (e: SubmitEvent<HTMLFormElement>) => {
    e.preventDefault()

    if (loading) return
    if (!form.full_name.trim()) {
      setError('Full name cannot be empty.')
      return
    }

    try {
      setError(null)
      setLoading(true)
      await updateProfileHook(user.id, {
        full_name: form.full_name.trim(),
        ...(emailChanged ? { email: form.email.trim(), current_password: currentPassword } : {}),
        company: form.company,
        job_title: form.job_title,
        hiring_for: form.hiring_for,
      }).unwrap()
      navigate('/profile', {
        state: { message: emailChanged
          ? 'Profile updated. Check your new email for a verification link; your current email remains active until verified.'
          : 'Profile updated successfully.' },
      })
    } catch (err) {
      setError(
        err && typeof err === 'object' && 'message' in err && typeof err.message === 'string'
          ? err.message
          : 'Could not update profile.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <Box component="form" onSubmit={handleSubmit} className={styles.form}>
      <h2 className={styles.title}>Edit Profile</h2>
      <TextField label="Full name" value={form.full_name} onChange={setField('full_name')} autoComplete="name" slotProps={{ htmlInput: { maxLength: 255 } }} required />
      <TextField label="Email" type="email" value={form.email} onChange={setField('email')} autoComplete="email" helperText="A new email must be verified before it takes effect." required />
      {emailChanged && <TextField label="Current password" type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} autoComplete="current-password" required />}
      <TextField label="Company" value={form.company} onChange={setField('company')} />
      <TextField label="Job title" value={form.job_title} onChange={setField('job_title')} />
      <TextField label="Hiring For" value={form.hiring_for} onChange={setField('hiring_for')} />
      {error && <p className={styles.error} role="alert">{error}</p>}
      <Button
        type="submit"
        variant="contained"
        disabled={loading}
        startIcon={loading ? <CircularProgress size={18} color="inherit" /> : undefined}
      >
        {loading ? 'Updating...' : 'Update'}
      </Button>
    </Box>
  )
}

export default EditProfileScreen;