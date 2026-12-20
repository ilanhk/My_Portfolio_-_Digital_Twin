import { useEffect } from 'react'
import Project from '../Project/Project'
import { useGetProjects, useSelectProjects, useSelectProjectsError, useSelectProjectsStatus } from '../state/projectsHooks'
import styles from './ProjectScreen.module.css'

const ProjectScreen = () => {
  const projects = useSelectProjects()
  const status = useSelectProjectsStatus()
  const error = useSelectProjectsError()
  const getProjects = useGetProjects()

  useEffect(() => {
    void getProjects()
  }, [getProjects])

  return (
    <section id="projects" className={styles.projects}>
      <h2>Ilan's Top Projects</h2>
      {status === 'loading' && <p>Loading projects...</p>}
      {error && <p role="alert">{error}</p>}
      {status === 'succeeded' && projects.length === 0 && <p>No projects available yet.</p>}
      {projects.map((project) => (<Project key={project.id} {...project} />))}
    </section>
  )
}

export default ProjectScreen