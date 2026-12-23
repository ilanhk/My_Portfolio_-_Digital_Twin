import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { request, upload, write } from '../../../app/api'
import { pageQuery } from '../../../app/pagination'
import type { Page } from '../../../app/pagination'
import type { RootState } from '../../../app/store'

export type ProjectImage = {
  id: number
  image_url: string
  alt_text: string | null
  sort_order: number
}

export type TechStack = Record<string, string[]>

export type Project = {
  id: number
  title: string | null
  summary: string | null
  github_url: string | null
  deployed_url: string | null
  tech_stack: TechStack
  sort_order: number
  created_at: string
  updated_at: string
  images: ProjectImage[]
}

export type ProjectCreate = {
  title: string
  summary?: string | null
  github_url?: string | null
  deployed_url?: string | null
  tech_stack?: TechStack
  sort_order?: number
}


export type ProjectUpdate = Partial<
  Pick<Project, 'summary' | 'github_url' | 'deployed_url' | 'sort_order' | 'tech_stack'>
  & { title: string }
>
type MessageResponse = { message: string }

export type ProjectPage = Page

export const getProjects = createAsyncThunk('projects/list', (page: ProjectPage = {}) =>
  request<Project[]>(`/projects/${pageQuery(page)}`),
)
export const getProject = createAsyncThunk('projects/get', (id: number) => request<Project>(`/projects/${id}`))
export const createProject = createAsyncThunk('projects/create', (body: ProjectCreate) =>
  write<Omit<Project, 'images'>>('/projects/', 'POST', body),
)
export const updateProject = createAsyncThunk(
  'projects/update',
  ({ id, body }: { id: number; body: ProjectUpdate }) =>
    write<MessageResponse>(`/projects/${id}`, 'PATCH', body),
)
export const deleteProject = createAsyncThunk('projects/delete', async (id: number) => {
  await write<MessageResponse>(`/projects/${id}`, 'DELETE')
  return id
})
export const addProjectImage = createAsyncThunk(
  'projects/addImage',
  ({ projectId, imageUrl, altText }: { projectId: number; imageUrl: string; altText?: string }) => {
    const query = new URLSearchParams({ image_url: imageUrl })
    if (altText !== undefined) query.set('alt_text', altText)
    return write<MessageResponse>(`/projects/${projectId}/images?${query}`, 'POST')
  },
)
export const uploadProjectImage = createAsyncThunk(
  'projects/uploadImage',
  ({ projectId, file }: { projectId: number; file: File }) => {
    const body = new FormData()
    body.append('file', file)
    return upload<MessageResponse>(`/projects/${projectId}/images/upload`, body)
  },
)
export const removeProjectImage = createAsyncThunk(
  'projects/removeImage',
  ({ projectId, imageId }: { projectId: number; imageId: number }) =>
    write<MessageResponse>(`/projects/${projectId}/images/${imageId}`, 'DELETE'),
)

type ProjectsState = {
  items: Project[]
  selected: Project | null
  needsRefresh: boolean
  status: 'idle' | 'loading' | 'succeeded' | 'failed'
  error: string | null
  revision: number
  listRequest: { id: string; revision: number } | null
}

const initialState: ProjectsState = {
  items: [], selected: null, needsRefresh: false, status: 'idle', error: null, revision: 0, listRequest: null,
}

const projectsSlice = createSlice({
  name: 'projects',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(getProjects.pending, (state, action) => {
        state.listRequest = { id: action.meta.requestId, revision: state.revision }
      })
      .addCase(getProjects.fulfilled, (state, action) => {
        if (state.listRequest?.id !== action.meta.requestId || state.listRequest.revision !== state.revision) return
        state.items = action.payload
        state.needsRefresh = false
      })
      .addCase(getProject.fulfilled, (state, action) => { state.selected = action.payload })
      .addCase(createProject.fulfilled, (state) => { state.needsRefresh = true; state.revision++ })
      .addCase(updateProject.fulfilled, (state, action) => {
        if (state.selected?.id === action.meta.arg.id) state.selected = null
        state.needsRefresh = true
        state.revision++
      })
      .addCase(deleteProject.fulfilled, (state, action) => {
        state.items = state.items.filter((project) => project.id !== action.payload)
        if (state.selected?.id === action.payload) state.selected = null
        state.needsRefresh = true
        state.revision++
      })
      .addCase(addProjectImage.fulfilled, (state) => { state.needsRefresh = true; state.revision++ })
      .addCase(uploadProjectImage.fulfilled, (state) => { state.needsRefresh = true; state.revision++ })
      .addCase(removeProjectImage.fulfilled, (state) => { state.needsRefresh = true; state.revision++ })
      .addMatcher(isAnyOf(getProjects.pending, getProject.pending, createProject.pending, updateProject.pending, deleteProject.pending, addProjectImage.pending, uploadProjectImage.pending, removeProjectImage.pending), (state) => {
        state.status = 'loading'
        state.error = null
      })
      .addMatcher(isAnyOf(getProjects.fulfilled, getProject.fulfilled, createProject.fulfilled, updateProject.fulfilled, deleteProject.fulfilled, addProjectImage.fulfilled, uploadProjectImage.fulfilled, removeProjectImage.fulfilled), (state) => {
        state.status = 'succeeded'
      })
      .addMatcher(isAnyOf(getProjects.rejected, getProject.rejected, createProject.rejected, updateProject.rejected, deleteProject.rejected, addProjectImage.rejected, uploadProjectImage.rejected, removeProjectImage.rejected), (state, action) => {
        state.status = 'failed'
        state.error = action.error.message ?? 'Request failed'
      })
  },
})

export const projectsState = (state: RootState) => state.projectsReducer
export default projectsSlice.reducer
