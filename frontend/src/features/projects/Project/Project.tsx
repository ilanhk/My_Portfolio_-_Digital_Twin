import { useState } from 'react'
import ChevronLeftIcon from '@mui/icons-material/ChevronLeft'
import ChevronRightIcon from '@mui/icons-material/ChevronRight'
import type { ProjectImage } from '../state/projectsSlice'
import styles from './Project.module.css'

interface ProjectProps {
  id: number
  title: string | null
  summary: string | null
  github_url: string | null
  deployed_url?: string | null
  images?: ProjectImage[]
}

const Project = ({ title, summary, github_url, deployed_url, images = [] }: ProjectProps) => {
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const selectedIndex = Math.max(0, images.findIndex((image) => image.id === selectedId))
  const selectedImage = images[selectedIndex]
  const projectName = title || 'Project'

  const selectRelative = (offset: number) => {
    const index = (selectedIndex + offset + images.length) % images.length
    setSelectedId(images[index].id)
  }

  return (
    <article className={styles.project}>
      <h3>{title}</h3>
      {selectedImage && (
        <section className={styles.gallery} aria-label={`${projectName} images`} aria-roledescription="carousel">
          <div className={styles.imageFrame}>
            <img
              className={styles.mainImage}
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
            <span className={styles.counter} aria-live="polite">
              {selectedIndex + 1} / {images.length}
            </span>
          </div>
          {images.length > 1 && (
            <div className={styles.thumbnails} aria-label="Select an image">
              {images.map((image, index) => (
                <button
                  type="button"
                  key={image.id}
                  className={`${styles.thumbnail} ${index === selectedIndex ? styles.selected : ''}`}
                  aria-label={`Show image ${index + 1} of ${images.length}`}
                  aria-pressed={index === selectedIndex}
                  onClick={() => setSelectedId(image.id)}
                >
                  <img src={image.image_url} alt="" loading="lazy" />
                </button>
              ))}
            </div>
          )}
        </section>
      )}
      <p>{summary}</p>
      {github_url && (
        <p>
          <a href={github_url} target="_blank" rel="noopener noreferrer">GitHub</a>
        </p>
      )}
      {deployed_url && (
        <p>
          Try it live{' '}
          <a href={deployed_url} target="_blank" rel="noopener noreferrer">here</a>
        </p>
      )}
    </article>
  )
}

export default Project