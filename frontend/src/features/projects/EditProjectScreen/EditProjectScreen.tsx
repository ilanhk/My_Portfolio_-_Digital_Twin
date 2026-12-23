import { useEffect, useState } from 'react'
import type { SubmitEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button, TextField } from '@mui/material'
import CircularProgress from '@mui/material/CircularProgress'
import { useGetProject, useRemoveProjectImage, useUpdateProject, useUploadProjectImage } from '../state/projectsHooks'
import { uploadProjectImages } from '../state/uploadProjectImages'
import type { Project, TechStack } from '../state/projectsSlice'
import styles from './EditProjectScreen.module.css'

function errorMessage(error: unknown, fallback: string) {
  return error && typeof error === 'object' && 'message' in error && typeof error.message === 'string'
    ? error.message
    : fallback
}

const techCategories = ['Backend', 'Frontend', 'AI', 'Database', 'Cloud'] as const

export default function EditProjectScreen() {
  const { projectId } = useParams()
  const id = Number(projectId)
  if (!projectId || !/^\d+$/.test(projectId) || !Number.isSafeInteger(id) || id < 1) {
    return <p role="alert">Invalid project ID. <Link to="/admin/project-management">Back to projects</Link></p>
  }
  return <ProjectLoader key={id} id={id} />
}

function ProjectLoader({ id }: { id: number }) {
  const getProject = useGetProject()
  const [project, setProject] = useState<Project | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    getProject(id).unwrap().then((result) => {
      if (active) setProject(result)
    }).catch((reason: unknown) => {
      if (active) setError(errorMessage(reason, 'Could not load project.'))
    })
    return () => { active = false }
  }, [getProject, id])

  if (error) return <p role="alert">{error} <Link to="/admin/project-management">Back to projects</Link></p>
  if (!project) return <p role="status">Loading project...</p>
  return <ProjectForm project={project} />
}

function ProjectForm({ project }: { project: Project }) {
  const updateProject = useUpdateProject()
  const [form, setForm] = useState({
  title: project.title ?? '',
  summary: project.summary ?? '',
  github_url: project.github_url ?? '',
  deployed_url: project.deployed_url ?? '',
  sort_order: String(project.sort_order ?? 0),
  Backend: project.tech_stack?.Backend?.join(', ') ?? '',
  Frontend: project.tech_stack?.Frontend?.join(', ') ?? '',
  AI: project.tech_stack?.AI?.join(', ') ?? '',
  Database: project.tech_stack?.Database?.join(', ') ?? '',
  Cloud: project.tech_stack?.Cloud?.join(', ') ?? '',
  })
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [updated, setUpdated] = useState(false)

  const setField = (field: keyof typeof form) => (event: { target: { value: string } }) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    setUpdated(false)
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading) return
    setUpdated(false)
    if (!form.title.trim()) {
      setError('Title cannot be empty.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const optionalValue = (value: string, original: string | null) =>
        value === (original ?? '') ? original : value.trim() || null

      const techStack: TechStack = { ...project.tech_stack }
      for (const category of techCategories) {
        const items = form[category].split(',').map((item) => item.trim()).filter(Boolean)
        if (items.length) techStack[category] = items
        else delete techStack[category]
      }
      await updateProject(project.id, {
        title: form.title.trim(),
        summary: optionalValue(form.summary, project.summary),
        github_url: optionalValue(form.github_url, project.github_url),
        deployed_url: optionalValue(form.deployed_url, project.deployed_url),
        tech_stack: techStack,
        sort_order: Number(form.sort_order),
      }).unwrap()
      setUpdated(true)
    } catch (reason) {
      setError(errorMessage(reason, 'Could not update project.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className={styles.container}>
      <h2>Edit Project</h2>
      <form onSubmit={handleSubmit}>
        <TextField label="Title" value={form.title} onChange={setField('title')} fullWidth margin="normal" slotProps={{ htmlInput: { maxLength: 255 } }} disabled={loading} required />
        <TextField label="Summary" value={form.summary} onChange={setField('summary')} fullWidth margin="normal" multiline rows={4} disabled={loading} />
        <TextField label="GitHub URL" value={form.github_url} onChange={setField('github_url')} fullWidth margin="normal" disabled={loading} slotProps={{ htmlInput: { maxLength: 255 } }} />
        <TextField label="Deployed URL" value={form.deployed_url} onChange={setField('deployed_url')} fullWidth margin="normal" disabled={loading} slotProps={{ htmlInput: { maxLength: 255 } }} />
        {techCategories.map((category) => (
          <TextField key={category} label={category} value={form[category]} onChange={setField(category)} helperText="Separate with commas" fullWidth margin="normal" disabled={loading} />
        ))}
        <TextField label="Sort Order" type="number" value={form.sort_order} onChange={setField('sort_order')} helperText="Lower numbers appear first" slotProps={{ htmlInput: { min: 0, step: 1 } }} required fullWidth margin="normal" disabled={loading} />
        {error && <p className={styles.error} role="alert">{error}</p>}
        {updated && <p role="status">Project updated successfully.</p>}
        <Button type="submit" variant="contained" disabled={loading}
          startIcon={loading ? <CircularProgress size={18} color="inherit" /> : undefined}>
          {loading ? 'Updating...' : 'Update'}
        </Button>
        <Button component={Link} to="/admin/project-management">Back to projects</Button>
      </form>
      <ProjectImages project={project} />
    </div>
  )
}

function ProjectImages({ project }: { project: Project }) {
  const getProject = useGetProject()
  const uploadImage = useUploadProjectImage()
  const removeImage = useRemoveProjectImage()
  const [images, setImages] = useState(project.images)
  const [files, setFiles] = useState<File[]>([])
  const [errors, setErrors] = useState<string[]>([])
  const [uploadFailed, setUploadFailed] = useState(false)
  const [refreshError, setRefreshError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function refreshImages() {
    try {
      const updatedProject = await getProject(project.id).unwrap()
      setImages(updatedProject.images)
      setRefreshError(null)
    } catch (reason) {
      setRefreshError(errorMessage(reason, 'Could not refresh images.'))
    }
  }

  async function handleUpload(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !files.length) return
    setBusy(true)
    setErrors([])
    const { failed, errors: uploadErrors } = await uploadProjectImages(project.id, files, uploadImage)
    setFiles(failed)
    setErrors(uploadErrors)
    setUploadFailed(failed.length > 0)
    if (failed.length < files.length) await refreshImages()
    setBusy(false)
  }

  async function handleRemove(imageId: number) {
    if (busy || !window.confirm('Remove this image from the project? The uploaded file remains in storage.')) return
    setBusy(true)
    setErrors([])
    setUploadFailed(false)
    try {
      await removeImage(project.id, imageId).unwrap()
      setImages((current) => current.filter((image) => image.id !== imageId))
    } catch (reason) {
      setErrors([errorMessage(reason, 'Could not remove image.')])
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className={styles.images} aria-labelledby="project-images-heading">
      <h3 id="project-images-heading">Project Images</h3>
      {images.length === 0 ? <p>No images added yet.</p> : (
        <ul className={styles.imageList}>
          {images.map((image, index) => (
            <li className={styles.imageItem} key={image.id}>
              <img src={image.image_url} alt={image.alt_text ?? `Project image ${index + 1}`} />
              <Button type="button" color="error" disabled={busy} onClick={() => handleRemove(image.id)}
                aria-label={`Remove project image ${index + 1}`}>Remove</Button>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={handleUpload}>
        <label htmlFor="edit-project-images">Choose images (JPEG, PNG or WebP; up to 10 MB each)</label>
        <input id="edit-project-images" type="file" accept="image/jpeg,image/png,image/webp" multiple disabled={busy}
          onChange={(event) => {
            setFiles(Array.from(event.target.files ?? []))
            setErrors([])
            setUploadFailed(false)
            event.target.value = ''
          }} />
        {files.length > 0 && <ul>{files.map((file, index) => <li key={`${file.name}-${index}`}>{file.name}</li>)}</ul>}
        <Button type="submit" variant="contained" disabled={busy || !files.length}>
          {busy ? 'Please wait...' : 'Add images'}
        </Button>
      </form>
      {errors.length > 0 && <div role="alert">
        {uploadFailed && <p>Check the project before retrying an interrupted upload. Only failed files remain selected.</p>}
        {errors.map((error, index) => <p key={index}>{error}</p>)}
      </div>}
      {refreshError && <div role="alert">
        <p>Images may be out of date: {refreshError}</p>
        <Button type="button" disabled={busy} onClick={async () => {
          setBusy(true)
          await refreshImages()
          setBusy(false)
        }}>Refresh images</Button>
      </div>}
    </section>
  )
}
