import { Link, useLocation } from 'react-router-dom'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'

import { useSelectAuth} from '../../auth/state/authHooks'
import styles from './ProfileScreen.module.css'

const ProfileScreen = () => {

  const user = useSelectAuth()
  const location = useLocation()
  const message: unknown = location.state?.message
  return (
    <Box component="div" className={styles.container}>
      <Box className={styles.header}>
        <h2 className={styles.title}>Profile</h2>
        <Button component={Link} to="/edit-profile" variant="contained" size="small">
          Edit
        </Button>
      </Box>
      {typeof message === 'string' && <p role="status">{message}</p>}
      <Box component="div" className={styles.content}>
        <Box component="div" className={styles.info}>
          <dl>
            <dt>Full name</dt>
            <dd>{user?.full_name || 'Not provided'}</dd>

            <dt>Email</dt>
            <dd>{user?.email || 'Not provided'}</dd>

            <dt>Company</dt>
            <dd>{user?.company || 'Not provided'}</dd>
            <dt>Job Title</dt>
            <dd>{user?.job_title || 'Not provided'}</dd>

            <dt>Hiring For</dt>
            <dd>{user?.hiring_for || 'Not provided'}</dd>
          </dl>
        </Box>
      </Box>
    </Box>
  )
}

export default ProfileScreen