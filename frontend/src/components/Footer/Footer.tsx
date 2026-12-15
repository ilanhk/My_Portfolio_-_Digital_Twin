import { AppBar, Container, Typography, Link, Stack } from '@mui/material'
import GitHubIcon from '@mui/icons-material/GitHub'
import LinkedInIcon from '@mui/icons-material/LinkedIn'
import styles from './Footer.module.css'

export default function Footer() {
  return (
    <AppBar component="footer" position="static" className={styles.footer}>
      <Container>
        <Stack className={styles.links}>
          <Link href="#" color="inherit">Privacy</Link>
          <Link href="#" color="inherit">Contact</Link>
        </Stack>
        <nav className={styles.social} aria-label="Social media">
          <Link href="https://github.com/ilanhk" target="_blank" rel="noopener noreferrer" color="inherit" aria-label="GitHub">
            <GitHubIcon />
          </Link>
          <Link href="https://www.linkedin.com/in/ilan-lieberman-9a1043132/" target="_blank" rel="noopener noreferrer" color="inherit" aria-label="LinkedIn">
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