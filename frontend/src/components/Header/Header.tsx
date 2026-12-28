import { useEffect, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import { Link } from 'react-router-dom'
import AppBar from '@mui/material/AppBar'
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import Menu from '@mui/material/Menu'
import MenuItem from '@mui/material/MenuItem'
import Toolbar from '@mui/material/Toolbar'
import AccountCircle from '@mui/icons-material/AccountCircle'
import { useGetCurrentUser, useLogout, useSelectAuth, useSelectIsAuthenticated } from '../../features/auth/state/authHooks'
import { getCurrentUser, logout as logoutAction } from '../../features/auth/state/authSlice'
import styles from './Header.module.css'

export default function Header() {
  const user = useSelectAuth()
  const isAuthenticated = useSelectIsAuthenticated()
  const getUser = useGetCurrentUser()
  const logout = useLogout()
  const checkedSession = useRef(false)
  const [anchorEl, setAnchorEl] = useState<HTMLElement | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loggingOut, setLoggingOut] = useState(false)

  useEffect(() => {
    if (user || (checkedSession.current && !isAuthenticated)) return
    checkedSession.current = true
    getUser().then((action) => {
      if (getCurrentUser.rejected.match(action) && action.payload !== 'unauthenticated') {
        setError(action.error.message ?? 'Unable to load your account.')
      }
    })
  }, [getUser, isAuthenticated, user])

  const initials = user?.full_name.trim().split(/\s+/).filter(Boolean)
    .map((part) => Array.from(part)[0]).slice(0, 2).join('').toLocaleUpperCase()
  const menuOpen = Boolean(anchorEl)

  const handleMenu = (event: MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget)
  }

  const handleLogout = async () => {
    setLoggingOut(true)
    setError(null)
    const action = await logout()
    setLoggingOut(false)
    setAnchorEl(null)
    if (logoutAction.rejected.match(action)) {
      setError(action.error.message ?? 'Unable to log out.')
    }
  }

  return (
    <Box className={styles.header}>
      <AppBar position="static">
        <Toolbar className={styles.toolbar}>
          <Box className={styles.headerTitle}>
            <Button color="inherit" component={Link} to="/">Ilan Lieberman Portfolio</Button>
          </Box>

          <Box component="nav" aria-label="Primary navigation" className={styles.navigation}>
            <Button color="inherit" href="/#chat">Chat</Button>
            <Button color="inherit" href="/#projects">Projects</Button>
          </Box>

          <Box className={styles.account}>
            {isAuthenticated ? (
              <>
                <IconButton
                  aria-label={user ? `Account menu for ${user.full_name}` : 'Account menu'}
                  aria-controls={menuOpen ? 'account-menu' : undefined}
                  aria-expanded={menuOpen}
                  aria-haspopup="menu"
                  color="inherit"
                  onClick={handleMenu}
                >
                  {initials ? <Avatar className={styles.avatar}>{initials}</Avatar> : <AccountCircle />}
                </IconButton>
                <Menu
                  id="account-menu"
                  anchorEl={anchorEl}
                  anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
                  transformOrigin={{ vertical: 'top', horizontal: 'right' }}
                  open={menuOpen}
                  onClose={() => setAnchorEl(null)}
                >
                  <MenuItem component={Link} to="/profile" onClick={() => setAnchorEl(null)}>Profile</MenuItem>
                  {user?.role === 'owner' && (
                    <MenuItem component={Link} to="/admin" onClick={() => setAnchorEl(null)}>Admin</MenuItem>
                  )}
                  <MenuItem disabled={loggingOut} onClick={handleLogout}>Logout</MenuItem>
                </Menu>
              </>
            ) : (
              <Button color="inherit" component={Link} to="/login">Login</Button>
            )}
          </Box>
        </Toolbar>
      </AppBar>
      {error && <div className={styles.error} role="alert">{error}</div>}
    </Box>
  )
}
