import { useId, useState } from 'react'
import Dialog from '@mui/material/Dialog'
import DialogTitle from '@mui/material/DialogTitle'
import ChevronLeftIcon from '@mui/icons-material/ChevronLeft'
import ChevronRightIcon from '@mui/icons-material/ChevronRight'
import CloseIcon from '@mui/icons-material/Close'
import type { ProjectImage, TechStack } from '../state/projectsSlice'
import styles from './Project.module.css'

const categoryOrder = ['Backend', 'Frontend', 'AI', 'Database', 'Cloud']

interface ProjectProps {
  id: number
  title: string | null
  summary: string | null
  github_url: string | null
  deployed_url?: string | null
  tech_stack?: TechStack
  images?: ProjectImage[]
}

const Project = ({ title, summary, github_url, deployed_url, tech_stack = {}, images = [] }: ProjectProps) => {
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [open, setOpen] = useState(false)
  const dialogTitleId = useId()
  const selectedIndex = Math.max(0, images.findIndex((image) => image.id === selectedId))
  const selectedImage = images[selectedIndex]
  const projectName = title || 'Project'

  const rank = (category: string) => {
    const index = categoryOrder.indexOf(category)
    return index === -1 ? categoryOrder.length : index
  }

  const stackEntries = Object.entries(tech_stack)
    .filter(([, items]) => items.length > 0)
    .sort(([a], [b]) => rank(a) - rank(b))

  const selectRelative = (offset: number) => {
    const index = (selectedIndex + offset + images.length) % images.length
    setSelectedId(images[index].id)
  }

  return (
    <article className={styles.project}>
      {selectedImage && (
        <section className={styles.gallery} aria-label={`${projectName} images`} aria-roledescription="carousel">
          <div className={styles.imageFrame}>
            <button type="button" className={styles.imageButton} onClick={() => setOpen(true)} aria-label={`Enlarge ${projectName} image`}>
              <img
                className={styles.mainImage}
                src={selectedImage.image_url}
                alt={selectedImage.alt_text ?? `${projectName} screenshot ${selectedIndex + 1}`}
              />
            </button>
            {images.length > 1 && (
              <>
                <button type="button" className={`${styles.arrow} ${styles.previous}`} aria-label="Previous image" onClick={() => selectRelative(-1)}>
                  <ChevronLeftIcon aria-hidden="true" />
                </button>
                <button type="button" className={`${styles.arrow} ${styles.next}`} aria-label="Next image" onClick={() => selectRelative(1)}>
                  <ChevronRightIcon aria-hidden="true" />
                </button>
              </>
            )}
            <span className={styles.counter} aria-live="polite">
              {selectedIndex + 1} / {images.length}
            </span>
          </div>
          <Dialog open={open} onClose={() => setOpen(false)} maxWidth="lg" fullWidth aria-labelledby={dialogTitleId}>
            <div className={styles.lightboxHeader}>
              <DialogTitle id={dialogTitleId}>{projectName} images</DialogTitle>
              <button type="button" className={styles.closeButton} aria-label="Close enlarged images" onClick={() => setOpen(false)}>
                <CloseIcon aria-hidden="true" />
              </button>
            </div>
            <div className={styles.lightbox}>
              <div className={styles.lightboxFrame}>
                <img
                  className={styles.lightboxImage}
                  src={selectedImage.image_url}
                  alt={selectedImage.alt_text ?? `${projectName} screenshot ${selectedIndex + 1}`}
                />
                {images.length > 1 && (
                  <>
                    <button type="button" className={`${styles.arrow} ${styles.previous}`} aria-label="Previous image" onClick={() => selectRelative(-1)}>
                      <ChevronLeftIcon aria-hidden="true" />
                    </button>
                    <button type="button" className={`${styles.arrow} ${styles.next}`} aria-label="Next image" onClick={() => selectRelative(1)}>
                      <ChevronRightIcon aria-hidden="true" />
                    </button>
                  </>
                )}
                <span className={styles.counter} aria-live="polite">{selectedIndex + 1} / {images.length}</span>
              </div>
            </div>
          </Dialog>
        </section>
      )}
      <div className={styles.projectContent}>
        <div className={styles.titleAndLinks}>
          <h3>{title}</h3>
          {(github_url || deployed_url) && (
            <p className={styles.links}>
              {github_url && <a href={github_url} target="_blank" rel="noopener noreferrer">GitHub</a>}
              {deployed_url && <a href={deployed_url} target="_blank" rel="noopener noreferrer">Live</a>}
            </p>
          )}
        </div>
        {stackEntries.length > 0 && (
          <dl className={styles.techStack}>
            {stackEntries.map(([category, items]) => (
              <div key={category}>
                <dt>{category}:</dt>
                <dd>{items.join(', ')}</dd>
              </div>
            ))}
          </dl>
        )}
        <p>{summary}</p>
      </div>
    </article>
  )
}

export default Project