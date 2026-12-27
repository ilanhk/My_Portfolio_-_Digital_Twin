import { AppBar, Container, Typography, Link, Stack } from '@mui/material'
import GitHubIcon from '@mui/icons-material/GitHub'
import LinkedInIcon from '@mui/icons-material/LinkedIn'
import { Link as RouterLink } from 'react-router-dom'
import { site } from '../../site'
import styles from './Footer.module.css'

export default function Footer() {
  return (
    <AppBar component="footer" position="static" className={styles.footer}>
      <Container>
        <Stack className={styles.links}>
          <Link component={RouterLink} to="/privacy" color="inherit">Privacy</Link>
          {site.email && (
            <Link href={`mailto:${site.email}`} color="inherit">Contact</Link>
          )}
        </Stack>
        <nav className={styles.social} aria-label="Social media">
          <Link href={site.githubUrl} target="_blank" rel="noopener noreferrer" color="inherit" aria-label="GitHub">
            <GitHubIcon />
          </Link>
          <Link href={site.linkedinUrl} target="_blank" rel="noopener noreferrer" color="inherit" aria-label="LinkedIn">
            <LinkedInIcon />
          </Link>
        </nav>
        <Typography variant="body2" className={styles.copyright}>
          © {new Date().getFullYear()} Ilan Lieberman Portfolio
        </Typography>
      </Container>
    </AppBar>
  )
}