import { useState } from 'react'
import type { MouseEvent } from 'react'
import Button from '@mui/material/Button'
import Menu from '@mui/material/Menu'
import MenuItem from '@mui/material/MenuItem'
import ExpandMore from '@mui/icons-material/ExpandMore'
import { site } from '../../site'
import styles from './Hero.module.css'

export default function Hero() {
  const [cvAnchor, setCvAnchor] = useState<HTMLElement | null>(null)
  const cvMenuOpen = Boolean(cvAnchor)

  function openCvMenu(event: MouseEvent<HTMLElement>) {
    setCvAnchor(event.currentTarget)
  }

  return (
    <section className={styles.hero} aria-labelledby="hero-heading">
      <p className={styles.kicker}>Open to work · {site.location}</p>
      <h1 id="hero-heading" className={styles.title}>{site.name}</h1>
      <p className={styles.role}>Software Engineer (Full Stack / Backend) | AI Engineer</p>
      <p className={styles.lede}>
        I build LLM applications with RAG and AI agents, and full-stack web apps in Python (FastAPI, Django) and TypeScript (Nodejs, React). This site is my digital twin: ask it about my work, then open a CV or LinkedIn if you want to talk.
      </p>
      <div className={styles.actions}>
        {site.cvs.length > 0 && (
          <>
            <Button
              id="cv-menu-button"
              variant="contained"
              endIcon={<ExpandMore />}
              aria-haspopup="menu"
              aria-expanded={cvMenuOpen}
              aria-controls={cvMenuOpen ? 'cv-menu' : undefined}
              onClick={openCvMenu}
            >
              CVs
            </Button>
            <Menu
              id="cv-menu"
              anchorEl={cvAnchor}
              open={cvMenuOpen}
              onClose={() => setCvAnchor(null)}
              anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
              transformOrigin={{ vertical: 'top', horizontal: 'left' }}
              slotProps={{
                list: { 'aria-labelledby': 'cv-menu-button' },
                paper: { sx: { mt: 0.5 } },
              }}
            >
              {site.cvs.map((cv) => (
                <MenuItem
                  key={cv.label}
                  component="a"
                  href={cv.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => setCvAnchor(null)}
                >
                  {cv.label}
                </MenuItem>
              ))}
            </Menu>
          </>
        )}
        <Button
          variant="outlined"
          href={site.linkedinUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          LinkedIn
        </Button>
        <Button
          variant="outlined"
          href={site.githubUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          GitHub
        </Button>
        {site.email && (
          <Button variant="outlined" href={`mailto:${site.email}`}>
            Email
          </Button>
        )}
      </div>
    </section>
  )
}
