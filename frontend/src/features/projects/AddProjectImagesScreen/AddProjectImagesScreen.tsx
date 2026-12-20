import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Button, CircularProgress } from '@mui/material'
import { useUploadProjectImage } from '../state/projectsHooks'
import { uploadProjectImages } from '../state/uploadProjectImages'
import styles from './AddProjectImagesScreen.module.css'

export default function AddProjectImagesScreen() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const value = params.get('projectId') ?? ''
  const projectId = Number(value)
  const validProject = /^\d+$/.test(value) && Number.isSafeInteger(projectId) && projectId > 0
  const uploadImage = useUploadProjectImage()
  const [files, setFiles] = useState<File[]>([])
  const [errors, setErrors] = useState<string[]>([])
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading || !validProject || !files.length) return
    setLoading(true)
    setErrors([])
    const { failed, errors: messages } = await uploadProjectImages(projectId, files, uploadImage)
    setFiles(failed)
    setErrors(messages)
    setLoading(false)
    if (!failed.length) navigate('/admin/project-management')
  }

  return (
    <div className={styles.container}>
      <h2>Add Project Images</h2>
      {!validProject && <p role="alert">Missing or invalid project ID. Return to project management.</p>}
      <form onSubmit={handleSubmit}>
        <label htmlFor="project-images">Choose images (JPEG, PNG or WebP; up to 10 MB each)</label>
        <input
          id="project-images"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          disabled={loading || !validProject}
          onChange={(event) => {
            setFiles(Array.from(event.target.files ?? []))
            setErrors([])
            event.target.value = ''
          }}
        />
        {files.length > 0 && <ul>{files.map((file, index) => <li key={`${file.name}-${index}`}>{file.name}</li>)}</ul>}
        {errors.length > 0 && <div role="alert"><p>Some images failed. Only failed files remain for retry; check the project before retrying an interrupted upload.</p>{errors.map((error, index) => <p key={index}>{error}</p>)}</div>}
        <Button type="submit" variant="contained" disabled={loading || !validProject || !files.length}
          startIcon={loading ? <CircularProgress size={18} color="inherit" /> : undefined}>
          {loading ? 'Adding...' : 'Add'}
        </Button>
        <Button type="button" disabled={loading} onClick={() => navigate('/admin/project-management')}>Skip</Button>
      </form>
    </div>
  )
}
