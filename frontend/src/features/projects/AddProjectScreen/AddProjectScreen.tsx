import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import type { TechStack } from '../state/projectsSlice'
import { useCreateProject } from '../state/projectsHooks'
import { TextField, Button } from '@mui/material'
import CircularProgress from '@mui/material/CircularProgress'
import styles from './AddProjectScreen.module.css'

const techCategories = ['Backend', 'Frontend', 'AI', 'Database', 'Cloud'] as const

const emptyForm = {
  title: '', summary: '', github_url: '', deployed_url: '', sort_order: '0',
  Backend: '', Frontend: '', AI: '', Database: '', Cloud: '',
}

const AddProjectScreen = () => {
  const navigate = useNavigate()
  const createProjectHook = useCreateProject()
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [created, setCreated] = useState(false)

  const setField = (field: keyof typeof emptyForm) => (event: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [field]: event.target.value }))

  const handleSubmit = async (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (loading) return
    setCreated(false)
    if (!form.title.trim()) {
      setError('Title cannot be empty.')
      return
    }

    try {
      setLoading(true)
      setError(null)

      const techStack: TechStack = {}
      for (const category of techCategories) {
        const items = form[category].split(',').map((item) => item.trim()).filter(Boolean)
        if (items.length) techStack[category] = items
      }

      const project = await createProjectHook({
        title: form.title.trim(),
        summary: form.summary.trim() || null,
        github_url: form.github_url.trim() || null,
        deployed_url: form.deployed_url.trim() || null,
        tech_stack: techStack,
        sort_order: Number(form.sort_order),
      }).unwrap()
      setForm(emptyForm)
      setCreated(true)
      navigate(`/admin/add-project-images?projectId=${project.id}`)
    } catch (err) {
      setError(
        err && typeof err === 'object' && 'message' in err && typeof err.message === 'string'
          ? err.message
          : 'Could not create project.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className={styles.container}>
      <h2>Add Project</h2>
      <form onSubmit={handleSubmit}>
        <TextField label="Title" value={form.title} onChange={setField('title')} fullWidth margin="normal" slotProps={{ htmlInput: { maxLength: 255 } }} required />
        <TextField 
          label="Summary" 
          value={form.summary} 
          onChange={setField('summary')} 
          fullWidth margin="normal" 
          multiline
          rows={4}
        />
        <TextField label="GitHub URL" value={form.github_url} onChange={setField('github_url')} fullWidth margin="normal" slotProps={{ htmlInput: { maxLength: 255 } }} />
        <TextField label="Deployed URL" value={form.deployed_url} onChange={setField('deployed_url')} fullWidth margin="normal" slotProps={{ htmlInput: { maxLength: 255 } }} />
        {techCategories.map((category) => (
          <TextField
            key={category}
            label={category}
            value={form[category]}
            onChange={setField(category)}
            helperText="Separate with commas"
            fullWidth
            margin="normal"
          />
        ))}
        <TextField
          label="Display order"
          type="number"
          value={form.sort_order}
          onChange={setField('sort_order')}
          helperText="Lower numbers appear first"
          slotProps={{ htmlInput: { min: 0, step: 1 } }}
          fullWidth
          margin="normal"
          required
        />
        {error && <p className={styles.error} role="alert">{error}</p>}
        {created && <p role="status">Project created successfully.</p>}
        <Button
          type="submit"
          variant="contained"
          disabled={loading}
          startIcon={loading ? <CircularProgress size={18} color="inherit" /> : undefined}
        >
          {loading ? 'Adding...' : 'Add'}
        </Button>
      </form>
    </div>
  )
}

export default AddProjectScreen